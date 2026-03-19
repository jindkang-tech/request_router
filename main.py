from fastapi import FastAPI, HTTPException
from prometheus_client import make_asgi_app, Counter, Histogram
import time
import logging
import asyncio

from models import ForwardRequest, RouteResponse
from cache import init_redis, close_redis, get_route
from database import init_db, close_db, log_request

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter('router_requests_total', 'Total routed requests', ['client_id', 'status'])
REQUEST_LATENCY = Histogram('router_request_latency_seconds', 'Request routing latency in seconds')

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up Request Router...")
    await init_redis()
    await init_db()
    yield
    logger.info("Shutting down Request Router...")
    await close_redis()
    await close_db()

app = FastAPI(title="High-Throughput Request Router", lifespan=lifespan)

# Add Prometheus ASGI middleware for /metrics
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

@app.post("/route", response_model=RouteResponse)
async def route_request(req: ForwardRequest):
    start_time = time.time()
    
    try:
        # 1. High speed cache lookup
        destination = await get_route(req.client_id)
        
        # 2. Fire and forget database log to prevent blocking request loop
        asyncio.create_task(log_request(req.client_id, destination, req.payload))
        
        # 3. Calculate latency and generate success metrics
        latency_sec = time.time() - start_time
        latency_ms = latency_sec * 1000
        
        REQUEST_COUNT.labels(client_id=req.client_id, status="success").inc()
        REQUEST_LATENCY.observe(latency_sec)
        
        return RouteResponse(
            status="routed",
            destination=destination,
            latency_ms=latency_ms
        )
        
    except Exception as e:
        REQUEST_COUNT.labels(client_id=req.client_id, status="error").inc()
        logger.error(f"Routing failed for {req.client_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
