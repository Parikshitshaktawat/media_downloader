"""Tests for the FastAPI application."""

import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import DownloadRequest, JobStatus


class TestAPI:
    """Test the FastAPI application endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    def test_health_check(self, client):
        """Test the health check endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "uptime" in data
        assert "active_jobs" in data
        assert "disk_usage" in data
    
    @patch('app.main.download_manager.create_job')
    def test_create_download_job_success(self, mock_create_job, client):
        """Test successful download job creation."""
        # Mock the download manager
        mock_create_job.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: ("test_job_id", None))()
        )
        
        request_data = {
            "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "format": "mp4",
            "audio_only": False,
            "max_quality": "720p"
        }
        
        response = client.post("/download", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "pending"
    
    @patch('app.main.download_manager.create_job')
    def test_create_download_job_failure(self, mock_create_job, client):
        """Test download job creation failure."""
        # Mock the download manager to return an error
        mock_create_job.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: (None, "Invalid URL"))()
        )
        
        request_data = {
            "url": "https://example.com/video",
            "format": "mp4"
        }
        
        response = client.post("/download", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "Invalid URL" in data["detail"]
    
    def test_create_download_job_invalid_data(self, client):
        """Test download job creation with invalid data."""
        request_data = {
            "url": "not-a-url",
            "format": "invalid_format"
        }
        
        response = client.post("/download", json=request_data)
        
        assert response.status_code == 422  # Validation error
    
    @patch('app.main.download_manager.get_job_status')
    def test_get_job_status_success(self, mock_get_status, client):
        """Test getting job status successfully."""
        # Mock job data
        mock_job = MagicMock()
        mock_job.to_dict.return_value = {
            "job_id": "test_job_id",
            "status": "completed",
            "progress": 1.0,
            "message": "Download completed",
            "created_at": "2024-01-01T12:00:00Z",
            "updated_at": "2024-01-01T12:05:00Z",
            "file_path": "/tmp/test.mp4",
            "file_size": 1000000,
            "duration": 120.5,
            "error": None
        }
        
        mock_get_status.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: mock_job)()
        )
        
        response = client.get("/status/test_job_id")
        
        assert response.status_code == 200
        data = response.json()
        assert data["job_id"] == "test_job_id"
        assert data["status"] == "completed"
    
    @patch('app.main.download_manager.get_job_status')
    def test_get_job_status_not_found(self, mock_get_status, client):
        """Test getting status for non-existent job."""
        mock_get_status.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: None)()
        )
        
        response = client.get("/status/nonexistent_job")
        
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"]
    
    @patch('app.main.download_manager.get_job_status')
    @patch('pathlib.Path.exists')
    def test_download_file_success(self, mock_exists, mock_get_status, client, temp_dir):
        """Test downloading a completed file."""
        # Mock job data
        mock_job = MagicMock()
        mock_job.status.value = "completed"
        mock_job.file_path = str(temp_dir / "test.mp4")
        mock_job.file_size = 1000000
        mock_job.duration = 120.5
        
        mock_get_status.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: mock_job)()
        )
        mock_exists.return_value = True
        
        # Create a test file
        test_file = temp_dir / "test.mp4"
        test_file.write_bytes(b"test video content")
        
        response = client.get("/download/test_job_id")
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "video/mp4"
        assert "attachment" in response.headers["content-disposition"]
    
    @patch('app.main.download_manager.get_job_status')
    def test_download_file_not_completed(self, mock_get_status, client):
        """Test downloading a file that's not completed."""
        # Mock job data
        mock_job = MagicMock()
        mock_job.status.value = "downloading"
        
        mock_get_status.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: mock_job)()
        )
        
        response = client.get("/download/test_job_id")
        
        assert response.status_code == 400
        data = response.json()
        assert "not completed" in data["detail"]
    
    @patch('app.main.download_manager.cancel_job')
    def test_cancel_job_success(self, mock_cancel, client):
        """Test cancelling a job successfully."""
        mock_cancel.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: True)()
        )
        
        response = client.delete("/job/test_job_id")
        
        assert response.status_code == 200
        data = response.json()
        assert "cancelled successfully" in data["message"]
    
    @patch('app.main.download_manager.cancel_job')
    def test_cancel_job_not_found(self, mock_cancel, client):
        """Test cancelling a non-existent job."""
        mock_cancel.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: False)()
        )
        
        response = client.delete("/job/nonexistent_job")
        
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"]
    
    @patch('app.main.file_cleaner.get_stats')
    def test_get_cleanup_stats(self, mock_get_stats, client):
        """Test getting cleanup statistics."""
        mock_stats = {
            "is_running": True,
            "total_files_deleted": 10,
            "total_bytes_freed": 1000000,
            "retention_hours": 24,
            "cleanup_interval_hours": 1
        }
        mock_get_stats.return_value = mock_stats
        
        response = client.get("/cleanup/stats")
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_running"] is True
        assert data["total_files_deleted"] == 10
    
    @patch('app.main.file_cleaner.cleanup_now')
    def test_trigger_cleanup(self, mock_cleanup, client):
        """Test manually triggering cleanup."""
        mock_result = {
            "files_deleted_this_run": 5,
            "bytes_freed_this_run": 500000,
            "cleanup_time": "2024-01-01T12:00:00Z"
        }
        mock_cleanup.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: mock_result)()
        )
        
        response = client.post("/cleanup/now")
        
        assert response.status_code == 200
        data = response.json()
        assert data["files_deleted_this_run"] == 5
    
    @patch('app.main.file_cleaner.get_download_dir_stats')
    def test_list_files(self, mock_get_stats, client):
        """Test listing files in download directory."""
        mock_stats = {
            "exists": True,
            "total_files": 2,
            "total_size_bytes": 2000000,
            "files": [
                {"name": "file1.mp4", "size": 1000000, "modified": "2024-01-01T12:00:00Z"},
                {"name": "file2.mp3", "size": 1000000, "modified": "2024-01-01T11:00:00Z"}
            ]
        }
        mock_get_stats.return_value = asyncio.create_task(
            asyncio.coroutine(lambda: mock_stats)()
        )
        
        response = client.get("/files")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_files"] == 2
        assert len(data["files"]) == 2


class TestAPIIntegration:
    """Integration tests for the API."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    def test_cors_headers(self, client):
        """Test that CORS headers are properly set."""
        response = client.options("/health")
        
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers
    
    def test_api_documentation(self, client):
        """Test that API documentation is accessible."""
        response = client.get("/docs")
        assert response.status_code == 200
        
        response = client.get("/openapi.json")
        assert response.status_code == 200
