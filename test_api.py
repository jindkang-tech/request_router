import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
import main
from main import app

# Create test client
# We need to test the app without actually connecting to redis/postgres
client = TestClient(app)

@pytest.fixture(autouse=True)
def mock_dependencies():
    with patch('main.init_redis', new_callable=AsyncMock), \
         patch('main.init_db', new_callable=AsyncMock), \
         patch('main.close_redis', new_callable=AsyncMock), \
         patch('main.close_db', new_callable=AsyncMock), \
         patch('main.get_route', new_callable=AsyncMock) as mock_get_route, \
         patch('main.log_request', new_callable=AsyncMock) as mock_log_request, \
         patch('main.asyncio.create_task', return_value=None):
        
        mock_get_route.return_value = "https://mock.destination/api"
        yield mock_get_route, mock_log_request

def test_route_request(mock_dependencies):
    mock_get_route, mock_log_request = mock_dependencies
    
    # Test valid request
    with TestClient(app) as test_client:
        response = test_client.post("/route", json={
            "client_id": "test_client",
            "payload": {"data": "test_data"}
        })
    
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "routed"
        assert data["destination"] == "https://mock.destination/api"
        assert "latency_ms" in data
        
        mock_get_route.assert_called_with("test_client")

def test_metrics_endpoint():
    with TestClient(app) as test_client:
        response = test_client.get("/metrics")
        assert response.status_code == 200
        assert "router_requests_total" in response.text
