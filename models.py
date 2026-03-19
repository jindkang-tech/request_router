from pydantic import BaseModel, HttpUrl
from typing import Dict, Any, Optional

class ForwardRequest(BaseModel):
    client_id: str
    payload: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = None

class RouteResponse(BaseModel):
    status: str
    destination: HttpUrl
    latency_ms: float
