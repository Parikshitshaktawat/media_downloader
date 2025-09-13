"""Tests for utility functions."""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.utils import (
    validate_url, get_available_disk_space, check_disk_space_available,
    get_file_size, get_media_duration, atomic_file_write, cleanup_temp_file,
    generate_job_id, sanitize_filename, is_youtube_url, is_instagram_url,
    get_media_info, check_media_limits
)


class TestURLValidation:
    """Test URL validation functions."""
    
    def test_validate_url_youtube(self):
        """Test YouTube URL validation."""
        youtube_urls = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "https://m.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://music.youtube.com/watch?v=dQw4w9WgXcQ"
        ]
        
        for url in youtube_urls:
            assert validate_url(url) is True
            assert is_youtube_url(url) is True
            assert is_instagram_url(url) is False
    
    def test_validate_url_instagram(self):
        """Test Instagram URL validation."""
        instagram_urls = [
            "https://www.instagram.com/p/ABC123/",
            "https://instagram.com/reel/ABC123/",
            "https://m.instagram.com/p/ABC123/"
        ]
        
        for url in instagram_urls:
            assert validate_url(url) is True
            assert is_instagram_url(url) is True
            assert is_youtube_url(url) is False
    
    def test_validate_url_invalid(self):
        """Test invalid URL validation."""
        invalid_urls = [
            "https://example.com/video",
            "https://vimeo.com/123456",
            "not-a-url",
            "ftp://example.com/file.mp4"
        ]
        
        for url in invalid_urls:
            assert validate_url(url) is False
            assert is_youtube_url(url) is False
            assert is_instagram_url(url) is False
    
    def test_validate_url_malformed(self):
        """Test malformed URL handling."""
        malformed_urls = [
            "",
            None,
            "just text",
            "://invalid"
        ]
        
        for url in malformed_urls:
            if url is None:
                continue  # Skip None as it will cause a different error
            assert validate_url(url) is False


class TestFileOperations:
    """Test file operation utilities."""
    
    def test_get_file_size(self):
        """Test getting file size."""
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp.write(b"test content")
            tmp_path = Path(tmp.name)
        
        try:
            size = get_file_size(tmp_path)
            assert size == 12  # "test content" is 12 bytes
        finally:
            tmp_path.unlink()
    
    def test_get_file_size_nonexistent(self):
        """Test getting size of non-existent file."""
        nonexistent = Path("/nonexistent/file")
        size = get_file_size(nonexistent)
        assert size == 0
    
    def test_atomic_file_write(self):
        """Test atomic file write operation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_path = Path(tmpdir) / "temp_file"
            final_path = Path(tmpdir) / "final_file"
            
            # Create temp file
            temp_path.write_text("test content")
            
            # Move atomically
            success = atomic_file_write(temp_path, final_path)
            
            assert success is True
            assert not temp_path.exists()
            assert final_path.exists()
            assert final_path.read_text() == "test content"
    
    def test_atomic_file_write_failure(self):
        """Test atomic file write failure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_path = Path(tmpdir) / "temp_file"
            final_path = Path("/nonexistent/directory/final_file")
            
            # Create temp file
            temp_path.write_text("test content")
            
            # Try to move to non-existent directory
            success = atomic_file_write(temp_path, final_path)
            
            assert success is False
            assert temp_path.exists()  # Original file should still exist
    
    def test_cleanup_temp_file(self):
        """Test temporary file cleanup."""
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp.write(b"test content")
            tmp_path = Path(tmp.name)
        
        assert tmp_path.exists()
        cleanup_temp_file(tmp_path)
        assert not tmp_path.exists()
    
    def test_cleanup_temp_file_nonexistent(self):
        """Test cleanup of non-existent file."""
        nonexistent = Path("/nonexistent/file")
        # Should not raise an exception
        cleanup_temp_file(nonexistent)


class TestDiskSpace:
    """Test disk space utilities."""
    
    def test_get_available_disk_space(self):
        """Test getting available disk space."""
        with tempfile.TemporaryDirectory() as tmpdir:
            space = get_available_disk_space(Path(tmpdir))
            assert space > 0
    
    def test_get_available_disk_space_nonexistent(self):
        """Test getting disk space for non-existent path."""
        nonexistent = Path("/nonexistent/directory")
        space = get_available_disk_space(nonexistent)
        assert space == 0
    
    @patch('app.utils.get_available_disk_space')
    @patch('app.config.settings.min_disk_space_bytes', 1000)
    def test_check_disk_space_available(self, mock_get_space):
        """Test disk space availability check."""
        # Test sufficient space
        mock_get_space.return_value = 5000
        assert check_disk_space_available(2000) is True
        
        # Test insufficient space
        mock_get_space.return_value = 500
        assert check_disk_space_available(2000) is False


class TestMediaInfo:
    """Test media information utilities."""
    
    @patch('subprocess.run')
    def test_get_media_duration_success(self, mock_run):
        """Test getting media duration successfully."""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="120.5\n"
        )
        
        with tempfile.NamedTemporaryFile() as tmp:
            duration = get_media_duration(Path(tmp.name))
            assert duration == 120.5
    
    @patch('subprocess.run')
    def test_get_media_duration_failure(self, mock_run):
        """Test getting media duration failure."""
        mock_run.return_value = MagicMock(
            returncode=1,
            stdout=""
        )
        
        with tempfile.NamedTemporaryFile() as tmp:
            duration = get_media_duration(Path(tmp.name))
            assert duration is None
    
    @patch('subprocess.run')
    def test_get_media_info_success(self, mock_run):
        """Test getting media info successfully."""
        mock_info = {
            "id": "test_id",
            "title": "Test Video",
            "duration": 120,
            "filesize": 1000000
        }
        
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout='{"id": "test_id", "title": "Test Video", "duration": 120, "filesize": 1000000}'
        )
        
        info = get_media_info("https://www.youtube.com/watch?v=test")
        assert info == mock_info
    
    @patch('subprocess.run')
    def test_get_media_info_failure(self, mock_run):
        """Test getting media info failure."""
        mock_run.return_value = MagicMock(
            returncode=1,
            stdout=""
        )
        
        info = get_media_info("https://www.youtube.com/watch?v=test")
        assert info is None
    
    @patch('app.utils.get_media_info')
    @patch('app.config.settings.max_duration_seconds', 300)
    @patch('app.config.settings.max_file_size_bytes', 10000000)
    def test_check_media_limits_success(self, mock_get_info):
        """Test media limits check success."""
        mock_get_info.return_value = {
            "duration": 120,
            "filesize": 5000000
        }
        
        is_valid, error = check_media_limits("https://www.youtube.com/watch?v=test")
        assert is_valid is True
        assert error is None
    
    @patch('app.utils.get_media_info')
    @patch('app.config.settings.max_duration_seconds', 300)
    @patch('app.config.settings.max_file_size_bytes', 10000000)
    def test_check_media_limits_duration_exceeded(self, mock_get_info):
        """Test media limits check with duration exceeded."""
        mock_get_info.return_value = {
            "duration": 400,
            "filesize": 5000000
        }
        
        is_valid, error = check_media_limits("https://www.youtube.com/watch?v=test")
        assert is_valid is False
        assert "duration" in error.lower()
    
    @patch('app.utils.get_media_info')
    @patch('app.config.settings.max_duration_seconds', 300)
    @patch('app.config.settings.max_file_size_bytes', 10000000)
    def test_check_media_limits_size_exceeded(self, mock_get_info):
        """Test media limits check with size exceeded."""
        mock_get_info.return_value = {
            "duration": 120,
            "filesize": 15000000
        }
        
        is_valid, error = check_media_limits("https://www.youtube.com/watch?v=test")
        assert is_valid is False
        assert "size" in error.lower()
    
    @patch('app.utils.get_media_info')
    def test_check_media_limits_no_info(self, mock_get_info):
        """Test media limits check when no info available."""
        mock_get_info.return_value = None
        
        is_valid, error = check_media_limits("https://www.youtube.com/watch?v=test")
        assert is_valid is False
        assert "retrieve" in error.lower()


class TestUtilityFunctions:
    """Test other utility functions."""
    
    def test_generate_job_id(self):
        """Test job ID generation."""
        job_id1 = generate_job_id()
        job_id2 = generate_job_id()
        
        assert job_id1 != job_id2
        assert job_id1.startswith("job_")
        assert len(job_id1) > 10
    
    def test_sanitize_filename(self):
        """Test filename sanitization."""
        # Test unsafe characters
        unsafe = 'file<>:"/\\|?*.mp4'
        safe = sanitize_filename(unsafe)
        assert '<' not in safe
        assert '>' not in safe
        assert ':' not in safe
        assert '"' not in safe
        assert '/' not in safe
        assert '\\' not in safe
        assert '|' not in safe
        assert '?' not in safe
        assert '*' not in safe
        
        # Test length limit
        long_name = 'a' * 300
        short_name = sanitize_filename(long_name)
        assert len(short_name) <= 200
        
        # Test leading/trailing spaces and dots
        spaced = '  .file.  '
        clean = sanitize_filename(spaced)
        assert not clean.startswith(' ')
        assert not clean.endswith(' ')
        assert not clean.startswith('.')
        assert not clean.endswith('.')
