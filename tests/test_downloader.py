"""Tests for the downloader module."""

import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.downloader import DownloadJob, DownloadManager, download_manager
from app.models import DownloadRequest, JobStatus, DownloadFormat


class TestDownloadJob:
    """Test the DownloadJob class."""
    
    def test_job_creation(self):
        """Test job creation with proper initialization."""
        request = DownloadRequest(url="https://www.youtube.com/watch?v=test")
        job = DownloadJob("test_job_id", request)
        
        assert job.job_id == "test_job_id"
        assert job.request == request
        assert job.status == JobStatus.PENDING
        assert job.progress == 0.0
        assert job.message == "Job created"
        assert job.file_path is None
        assert job.file_size is None
        assert job.duration is None
        assert job.error is None
    
    def test_job_to_dict(self):
        """Test job serialization to dictionary."""
        request = DownloadRequest(url="https://www.youtube.com/watch?v=test")
        job = DownloadJob("test_job_id", request)
        
        job_dict = job.to_dict()
        
        assert job_dict["job_id"] == "test_job_id"
        assert job_dict["status"] == "pending"
        assert job_dict["progress"] == 0.0
        assert job_dict["message"] == "Job created"
        assert "created_at" in job_dict
        assert "updated_at" in job_dict
    
    def test_update_status(self):
        """Test status updates."""
        request = DownloadRequest(url="https://www.youtube.com/watch?v=test")
        job = DownloadJob("test_job_id", request)
        
        job.update_status(JobStatus.DOWNLOADING, "Downloading...", 0.5)
        
        assert job.status == JobStatus.DOWNLOADING
        assert job.message == "Downloading..."
        assert job.progress == 0.5


class TestDownloadManager:
    """Test the DownloadManager class."""
    
    @pytest.fixture
    def manager(self):
        """Create a fresh download manager for testing."""
        return DownloadManager()
    
    @pytest.fixture
    def valid_request(self):
        """Create a valid download request."""
        return DownloadRequest(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    
    @pytest.fixture
    def invalid_request(self):
        """Create an invalid download request."""
        return DownloadRequest(url="https://example.com/video")
    
    @pytest.mark.asyncio
    async def test_create_job_invalid_url(self, manager, invalid_request):
        """Test job creation with invalid URL."""
        job_id, error = await manager.create_job(invalid_request)
        
        assert job_id is None
        assert "Unsupported URL" in error
    
    @pytest.mark.asyncio
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_create_job_media_limits_exceeded(
        self, mock_validate, mock_disk_space, mock_media_limits, manager, valid_request
    ):
        """Test job creation when media limits are exceeded."""
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (False, "Duration exceeds limit")
        
        job_id, error = await manager.create_job(valid_request)
        
        assert job_id is None
        assert "Duration exceeds limit" in error
    
    @pytest.mark.asyncio
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_create_job_insufficient_disk_space(
        self, mock_validate, mock_disk_space, mock_media_limits, manager, valid_request
    ):
        """Test job creation when disk space is insufficient."""
        mock_validate.return_value = True
        mock_disk_space.return_value = False
        mock_media_limits.return_value = (True, None)
        
        job_id, error = await manager.create_job(valid_request)
        
        assert job_id is None
        assert "Insufficient disk space" in error
    
    @pytest.mark.asyncio
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_create_job_success(
        self, mock_validate, mock_disk_space, mock_media_limits, manager, valid_request
    ):
        """Test successful job creation."""
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        
        job_id, error = await manager.create_job(valid_request)
        
        assert job_id is not None
        assert error is None
        assert job_id in manager.jobs
    
    @pytest.mark.asyncio
    async def test_get_job_status(self, manager, valid_request):
        """Test getting job status."""
        # Create a job manually
        job = DownloadJob("test_job", valid_request)
        manager.jobs["test_job"] = job
        
        retrieved_job = await manager.get_job_status("test_job")
        
        assert retrieved_job == job
        
        # Test non-existent job
        non_existent = await manager.get_job_status("non_existent")
        assert non_existent is None
    
    @pytest.mark.asyncio
    async def test_cancel_job(self, manager, valid_request):
        """Test job cancellation."""
        # Create a job manually
        job = DownloadJob("test_job", valid_request)
        job.status = JobStatus.DOWNLOADING
        manager.jobs["test_job"] = job
        
        # Mock the process
        mock_process = MagicMock()
        mock_process.poll.return_value = None
        job._process = mock_process
        
        success = await manager.cancel_job("test_job")
        
        assert success is True
        assert job.status == JobStatus.CANCELLED
        
        # Test cancelling non-existent job
        success = await manager.cancel_job("non_existent")
        assert success is False
    
    @pytest.mark.asyncio
    async def test_cancel_completed_job(self, manager, valid_request):
        """Test cancelling a completed job."""
        job = DownloadJob("test_job", valid_request)
        job.status = JobStatus.COMPLETED
        manager.jobs["test_job"] = job
        
        success = await manager.cancel_job("test_job")
        
        assert success is False  # Cannot cancel completed job


class TestDownloadManagerIntegration:
    """Integration tests for DownloadManager."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    @patch('subprocess.Popen')
    async def test_download_process_mock(
        self, mock_popen, mock_validate, mock_disk_space, mock_media_limits, 
        mock_download_dir, temp_dir, valid_request
    ):
        """Test the download process with mocked subprocess."""
        # Setup mocks
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        mock_download_dir.return_value = temp_dir
        
        # Mock subprocess
        mock_process = MagicMock()
        mock_process.communicate.return_value = ("", "")
        mock_process.returncode = 0
        mock_popen.return_value = mock_process
        
        # Create a test file
        test_file = temp_dir / "test_job.mp4"
        test_file.write_bytes(b"test video content")
        
        # Mock file finding
        with patch.object(DownloadManager, '_find_downloaded_file', return_value=test_file):
            with patch('app.downloader.get_file_size', return_value=100):
                with patch('app.downloader.get_media_duration', return_value=120):
                    manager = DownloadManager()
                    
                    job_id, error = await manager.create_job(valid_request)
                    
                    # Wait for the job to complete
                    await asyncio.sleep(0.1)
                    
                    job = await manager.get_job_status(job_id)
                    assert job is not None
                    # Note: The actual status depends on the mocked subprocess behavior


class TestPlatformSpecificDownloads:
    """Test downloads for specific platforms and formats."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    @pytest.fixture
    def manager(self):
        """Create a fresh download manager for testing."""
        return DownloadManager()
    
    # Test URLs from user
    YOUTUBE_VIDEO_URL = "https://www.youtube.com/watch?v=zBjJUV-lzHo"
    YOUTUBE_SHORTS_URL = "https://youtube.com/shorts/-hQHjG59-pg?si=YYY9afkZJNFzeeQU"
    INSTAGRAM_REEL_URL = "https://www.instagram.com/reel/DOVL9_lCHfp/?igsh=MW41b3g4dGhyaXlybg=="
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_youtube_video_download(
        self, mock_validate, mock_disk_space, mock_media_limits, 
        mock_download_dir, temp_dir, manager
    ):
        """Test YouTube video download."""
        # Setup mocks
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        mock_download_dir.return_value = temp_dir
        
        # Create YouTube video request
        request = DownloadRequest(
            url=self.YOUTUBE_VIDEO_URL,
            format=DownloadFormat.MP4,
            max_quality="720p"
        )
        
        # Mock successful download
        with patch('app.downloader.subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            
            # Create test file
            test_file = temp_dir / f"job_test.mp4"
            test_file.write_bytes(b"test video content")
            
            with patch.object(DownloadManager, '_find_downloaded_file', return_value=test_file):
                with patch('app.downloader.get_file_size', return_value=100):
                    with patch('app.downloader.get_media_duration', return_value=120):
                        job_id, error = await manager.create_job(request)
                        
                        assert job_id is not None
                        assert error is None
                        
                        # Wait for processing
                        await asyncio.sleep(0.1)
                        
                        job = await manager.get_job_status(job_id)
                        assert job is not None
                        assert str(job.request.url) == self.YOUTUBE_VIDEO_URL
                        assert job.request.format == DownloadFormat.MP4
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_youtube_video_audio_extraction(
        self, mock_validate, mock_disk_space, mock_media_limits, 
        mock_download_dir, temp_dir, manager
    ):
        """Test YouTube video audio extraction."""
        # Setup mocks
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        mock_download_dir.return_value = temp_dir
        
        # Create YouTube video audio request
        request = DownloadRequest(
            url=self.YOUTUBE_VIDEO_URL,
            format=DownloadFormat.MP3,
            audio_only=True
        )
        
        # Mock successful download
        with patch('app.downloader.subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            
            # Create test audio file
            test_file = temp_dir / f"job_test.mp3"
            test_file.write_bytes(b"test audio content")
            
            with patch.object(DownloadManager, '_find_downloaded_file', return_value=test_file):
                with patch('app.downloader.get_file_size', return_value=50):
                    with patch('app.downloader.get_media_duration', return_value=120):
                        job_id, error = await manager.create_job(request)
                        
                        assert job_id is not None
                        assert error is None
                        
                        # Wait for processing
                        await asyncio.sleep(0.1)
                        
                        job = await manager.get_job_status(job_id)
                        assert job is not None
                        assert job.request.audio_only is True
                        assert job.request.format == DownloadFormat.MP3
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_youtube_shorts_video_download(
        self, mock_validate, mock_disk_space, mock_media_limits, 
        mock_download_dir, temp_dir, manager
    ):
        """Test YouTube Shorts video download."""
        # Setup mocks
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        mock_download_dir.return_value = temp_dir
        
        # Create YouTube Shorts request
        request = DownloadRequest(
            url=self.YOUTUBE_SHORTS_URL,
            format=DownloadFormat.MP4,
            max_quality="720p"
        )
        
        # Mock successful download with retry strategies
        with patch('app.downloader.subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            
            # Create test file
            test_file = temp_dir / f"job_test.mp4"
            test_file.write_bytes(b"test shorts content")
            
            with patch.object(DownloadManager, '_find_downloaded_file', return_value=test_file):
                with patch('app.downloader.get_file_size', return_value=80):
                    with patch('app.downloader.get_media_duration', return_value=60):
                        job_id, error = await manager.create_job(request)
                        
                        assert job_id is not None
                        assert error is None
                        
                        # Wait for processing
                        await asyncio.sleep(0.1)
                        
                        job = await manager.get_job_status(job_id)
                        assert job is not None
                        assert "youtube.com/shorts" in str(job.request.url)
                        assert job.request.format == DownloadFormat.MP4
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_youtube_shorts_audio_extraction(
        self, mock_validate, mock_disk_space, mock_media_limits, 
        mock_download_dir, temp_dir, manager
    ):
        """Test YouTube Shorts audio extraction."""
        # Setup mocks
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        mock_download_dir.return_value = temp_dir
        
        # Create YouTube Shorts audio request
        request = DownloadRequest(
            url=self.YOUTUBE_SHORTS_URL,
            format=DownloadFormat.MP3,
            audio_only=True
        )
        
        # Mock successful download
        with patch('app.downloader.subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            
            # Create test audio file
            test_file = temp_dir / f"job_test.mp3"
            test_file.write_bytes(b"test shorts audio content")
            
            with patch.object(DownloadManager, '_find_downloaded_file', return_value=test_file):
                with patch('app.downloader.get_file_size', return_value=40):
                    with patch('app.downloader.get_media_duration', return_value=60):
                        job_id, error = await manager.create_job(request)
                        
                        assert job_id is not None
                        assert error is None
                        
                        # Wait for processing
                        await asyncio.sleep(0.1)
                        
                        job = await manager.get_job_status(job_id)
                        assert job is not None
                        assert "youtube.com/shorts" in str(job.request.url)
                        assert job.request.audio_only is True
                        assert job.request.format == DownloadFormat.MP3
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_instagram_reel_video_download(
        self, mock_validate, mock_disk_space, mock_media_limits, 
        mock_download_dir, temp_dir, manager
    ):
        """Test Instagram Reel video download."""
        # Setup mocks
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        mock_download_dir.return_value = temp_dir
        
        # Create Instagram Reel request
        request = DownloadRequest(
            url=self.INSTAGRAM_REEL_URL,
            format=DownloadFormat.MP4,
            max_quality="720p"
        )
        
        # Mock Instagram downloader
        with patch('app.instagram_downloader.InstagramDownloader.download_reel') as mock_instagram:
            mock_instagram.return_value = True
            
            # Create test file
            test_file = temp_dir / f"job_test.mp4"
            test_file.write_bytes(b"test instagram reel content")
            
            with patch.object(DownloadManager, '_find_downloaded_file', return_value=test_file):
                with patch('app.downloader.get_file_size', return_value=60):
                    with patch('app.downloader.get_media_duration', return_value=30):
                        job_id, error = await manager.create_job(request)
                        
                        assert job_id is not None
                        assert error is None
                        
                        # Wait for processing
                        await asyncio.sleep(0.1)
                        
                        job = await manager.get_job_status(job_id)
                        assert job is not None
                        assert "instagram.com/reel" in str(job.request.url)
                        assert job.request.format == DownloadFormat.MP4
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_instagram_reel_audio_extraction(
        self, mock_validate, mock_disk_space, mock_media_limits, 
        mock_download_dir, temp_dir, manager
    ):
        """Test Instagram Reel audio extraction."""
        # Setup mocks
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        mock_download_dir.return_value = temp_dir
        
        # Create Instagram Reel audio request
        request = DownloadRequest(
            url=self.INSTAGRAM_REEL_URL,
            format=DownloadFormat.MP3,
            audio_only=True
        )
        
        # Mock Instagram downloader
        with patch('app.instagram_downloader.InstagramDownloader.download_reel') as mock_instagram:
            mock_instagram.return_value = True
            
            # Create test audio file
            test_file = temp_dir / f"job_test.mp3"
            test_file.write_bytes(b"test instagram reel audio content")
            
            with patch.object(DownloadManager, '_find_downloaded_file', return_value=test_file):
                with patch('app.downloader.get_file_size', return_value=30):
                    with patch('app.downloader.get_media_duration', return_value=30):
                        job_id, error = await manager.create_job(request)
                        
                        assert job_id is not None
                        assert error is None
                        
                        # Wait for processing
                        await asyncio.sleep(0.1)
                        
                        job = await manager.get_job_status(job_id)
                        assert job is not None
                        assert "instagram.com/reel" in str(job.request.url)
                        assert job.request.audio_only is True
                        assert job.request.format == DownloadFormat.MP3


class TestRealWorldScenarios:
    """Test real-world download scenarios."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_concurrent_downloads(
        self, mock_validate, mock_disk_space, mock_media_limits, 
        mock_download_dir, temp_dir
    ):
        """Test concurrent downloads from different platforms."""
        # Setup mocks
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        mock_download_dir.return_value = temp_dir
        
        manager = DownloadManager()
        
        # Create multiple requests
        requests = [
            DownloadRequest(url="https://www.youtube.com/watch?v=zBjJUV-lzHo", format=DownloadFormat.MP4),
            DownloadRequest(url="https://youtube.com/shorts/-hQHjG59-pg?si=YYY9afkZJNFzeeQU", format=DownloadFormat.MP4),
            DownloadRequest(url="https://www.instagram.com/reel/DOVL9_lCHfp/?igsh=MW41b3g4dGhyaXlybg==", format=DownloadFormat.MP4),
        ]
        
        # Mock successful downloads
        with patch('app.downloader.subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            
            with patch('app.instagram_downloader.InstagramDownloader.download_reel') as mock_instagram:
                mock_instagram.return_value = True
                
                # Create test files
                for i, request in enumerate(requests):
                    test_file = temp_dir / f"job_test_{i}.mp4"
                    test_file.write_bytes(f"test content {i}".encode())
                
                with patch.object(DownloadManager, '_find_downloaded_file') as mock_find:
                    mock_find.side_effect = [temp_dir / f"job_test_{i}.mp4" for i in range(len(requests))]
                    
                    with patch('app.downloader.get_file_size', return_value=100):
                        with patch('app.downloader.get_media_duration', return_value=120):
                            # Create jobs concurrently
                            tasks = [manager.create_job(req) for req in requests]
                            results = await asyncio.gather(*tasks)
                            
                            # Verify all jobs were created successfully
                            for job_id, error in results:
                                assert job_id is not None
                                assert error is None
                            
                            # Verify all jobs are in the manager
                            assert len(manager.jobs) == len(requests)
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.downloader.check_media_limits')
    @patch('app.downloader.check_disk_space_available')
    @patch('app.downloader.validate_url')
    async def test_download_failure_handling(
        self, mock_validate, mock_disk_space, mock_media_limits, 
        mock_download_dir, temp_dir
    ):
        """Test handling of download failures."""
        # Setup mocks
        mock_validate.return_value = True
        mock_disk_space.return_value = True
        mock_media_limits.return_value = (True, None)
        mock_download_dir.return_value = temp_dir
        
        manager = DownloadManager()
        
        # Test YouTube download failure
        request = DownloadRequest(url="https://www.youtube.com/watch?v=zBjJUV-lzHo", format=DownloadFormat.MP4)
        
        with patch('app.downloader.subprocess.run') as mock_run:
            mock_run.return_value.returncode = 1
            mock_run.return_value.stderr = "Video unavailable"
            
            # Mock the download directory path properly
            with patch('app.config.settings.download_dir', temp_dir):
                job_id, error = await manager.create_job(request)
                
                assert job_id is not None
                assert error is None
                
                # Wait for processing
                await asyncio.sleep(0.1)
                
                job = await manager.get_job_status(job_id)
                assert job is not None
                assert job.status == JobStatus.FAILED
                assert "Download failed" in job.message
        
        # Test Instagram download failure
        instagram_request = DownloadRequest(url="https://www.instagram.com/reel/DOVL9_lCHfp/?igsh=MW41b3g4dGhyaXlybg==", format=DownloadFormat.MP4)
        
        with patch('app.instagram_downloader.InstagramDownloader.download_reel') as mock_instagram:
            mock_instagram.return_value = False
            
            # Mock the download directory path properly
            with patch('app.config.settings.download_dir', temp_dir):
                job_id, error = await manager.create_job(instagram_request)
                
                assert job_id is not None
                assert error is None
                
                # Wait for processing
                await asyncio.sleep(0.1)
                
                job = await manager.get_job_status(job_id)
                assert job is not None
                assert job.status == JobStatus.FAILED
