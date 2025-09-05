"""
Project Sentinel - Backend API Tests
"""

import pytest
import asyncio
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient

# Import API
import sys
sys.path.append('services/api')
from api.index import app

class TestSentinelAPI:
    """Test suite for Sentinel Backend API"""
    
    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "Project Sentinel API Orchestrator"
        assert data["version"] == "1.0.0"
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        with patch('httpx.AsyncClient.get') as mock_get:
            # Mock successful inference service health check
            mock_response = Mock()
            mock_response.status_code = 200
            mock_get.return_value.__aenter__.return_value = mock_response
            
            response = client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
    
    def test_analyze_video_endpoint(self, client):
        """Test video analysis submission"""
        with patch('httpx.AsyncClient.post') as mock_post:
            # Mock successful inference service call
            mock_response = Mock()
            mock_response.status_code = 200
            mock_post.return_value.__aenter__.return_value = mock_response
            
            test_payload = {
                "video_url": "https://example.com/test.mp4",
                "num_frames": 15
            }
            
            response = client.post("/api/analyze", json=test_payload)
            assert response.status_code == 200
            data = response.json()
            assert "job_id" in data
            assert data["status"] == "processing"
    
    def test_analyze_video_invalid_url(self, client):
        """Test analysis with invalid URL"""
        test_payload = {
            "video_url": "not-a-valid-url",
            "num_frames": 15
        }
        
        response = client.post("/api/analyze", json=test_payload)
        assert response.status_code == 422  # Validation error
    
    def test_job_status_not_found(self, client):
        """Test status check for non-existent job"""
        response = client.get("/api/status/non-existent-job-id")
        assert response.status_code == 404
        data = response.json()
        assert data["detail"] == "Job not found"
    
    def test_job_status_found(self, client):
        """Test status check for existing job"""
        # First submit a job
        with patch('httpx.AsyncClient.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_post.return_value.__aenter__.return_value = mock_response
            
            test_payload = {
                "video_url": "https://example.com/test.mp4",
                "num_frames": 15
            }
            
            response = client.post("/api/analyze", json=test_payload)
            job_id = response.json()["job_id"]
            
            # Check status
            status_response = client.get(f"/api/status/{job_id}")
            assert status_response.status_code == 200
            status_data = status_response.json()
            assert status_data["job_id"] == job_id
            assert status_data["status"] in ["processing", "submitted"]
    
    def test_webhook_handler(self, client):
        """Test webhook result processing"""
        # First create a job
        with patch('httpx.AsyncClient.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_post.return_value.__aenter__.return_value = mock_response
            
            test_payload = {
                "video_url": "https://example.com/test.mp4",
                "num_frames": 15
            }
            
            response = client.post("/api/analyze", json=test_payload)
            job_id = response.json()["job_id"]
            
            # Send webhook with results
            webhook_payload = {
                "job_id": job_id,
                "status": "completed",
                "result": {
                    "deepfake_probability": 0.85,
                    "confidence_score": 0.92,
                    "processing_time": 23.5,
                    "frames_analyzed": 15,
                    "device_used": "cuda:0"
                },
                "timestamp": 1704067223.5
            }
            
            webhook_response = client.post("/api/webhook", json=webhook_payload)
            assert webhook_response.status_code == 200
            
            # Check that job status was updated
            status_response = client.get(f"/api/status/{job_id}")
            status_data = status_response.json()
            assert status_data["status"] == "completed"
            assert status_data["deepfake_probability"] == 0.85

class TestJobManagement:
    """Test job storage and retrieval"""
    
    @pytest.mark.asyncio
    async def test_store_and_retrieve_job(self):
        """Test job storage and retrieval"""
        from api.index import store_job, get_job
        
        job_id = "test-job-123"
        job_data = {
            "job_id": job_id,
            "video_url": "https://example.com/test.mp4",
            "status": "processing",
            "created_at": 1704067200.0
        }
        
        # Store job
        await store_job(job_id, job_data)
        
        # Retrieve job
        retrieved_data = await get_job(job_id)
        assert retrieved_data is not None
        assert retrieved_data["job_id"] == job_id
        assert retrieved_data["status"] == "processing"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
