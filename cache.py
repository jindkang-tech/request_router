import redis.asyncio as redis
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Global Redis connection pool
redis_pool = None

async def init_redis():
    global redis_pool
    redis_pool = redis.from_url(REDIS_URL, decode_responses=True)
    # Pre-populate some dummy routing rules for testing / demonstration purposes
    await redis_pool.set("route:client_a", "https://api.internal.com/v1/client_a")
    await redis_pool.set("route:client_b", "https://api.internal.com/v1/client_b")

async def get_route(client_id: str) -> str:
    if redis_pool is None:
        raise RuntimeError("Redis not initialized")
    destination = await redis_pool.get(f"route:{client_id}")
    # Return a default fallback route if none exists in cache
    return destination or "https://api.internal.com/v1/default"

async def close_redis():
    if redis_pool:
        await redis_pool.close()
