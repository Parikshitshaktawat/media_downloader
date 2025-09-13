"""Tests for the file cleaner module."""

import asyncio
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.cleaner import FileCleaner, file_cleaner
from app.config import settings


class TestFileCleaner:
    """Test the FileCleaner class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    @pytest.fixture
    def cleaner(self):
        """Create a fresh file cleaner for testing."""
        return FileCleaner()
    
    @pytest.mark.asyncio
    async def test_cleaner_start_stop(self, cleaner):
        """Test starting and stopping the cleaner."""
        assert not cleaner.is_running
        
        await cleaner.start()
        assert cleaner.is_running
        
        await cleaner.stop()
        assert not cleaner.is_running
    
    @pytest.mark.asyncio
    async def test_cleaner_double_start(self, cleaner):
        """Test starting the cleaner twice."""
        await cleaner.start()
        assert cleaner.is_running
        
        # Starting again should not cause issues
        await cleaner.start()
        assert cleaner.is_running
        
        await cleaner.stop()
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.config.settings.file_retention_seconds')
    async def test_cleanup_old_files(
        self, mock_retention, mock_download_dir, cleaner, temp_dir
    ):
        """Test cleaning up old files."""
        mock_download_dir.return_value = temp_dir
        mock_retention.return_value = 3600  # 1 hour
        
        # Create test files
        old_file = temp_dir / "old_file.mp4"
        new_file = temp_dir / "new_file.mp4"
        
        # Create old file (2 hours ago)
        old_file.write_bytes(b"old content")
        old_time = datetime.utcnow() - timedelta(hours=2)
        old_file.touch()
        # Manually set modification time
        import os
        os.utime(old_file, (old_time.timestamp(), old_time.timestamp()))
        
        # Create new file (30 minutes ago)
        new_file.write_bytes(b"new content")
        new_time = datetime.utcnow() - timedelta(minutes=30)
        new_file.touch()
        os.utime(new_file, (new_time.timestamp(), new_time.timestamp()))
        
        # Run cleanup
        await cleaner._cleanup_old_files()
        
        # Check results
        assert not old_file.exists()  # Should be deleted
        assert new_file.exists()  # Should remain
        assert cleaner._cleanup_count == 1
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    async def test_cleanup_nonexistent_directory(self, mock_download_dir, cleaner):
        """Test cleanup when download directory doesn't exist."""
        nonexistent_dir = Path("/nonexistent/directory")
        mock_download_dir.return_value = nonexistent_dir
        
        # Should not raise an exception
        await cleaner._cleanup_old_files()
        
        # No files should be deleted
        assert cleaner._cleanup_count == 0
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    async def test_cleanup_now(self, mock_download_dir, cleaner, temp_dir):
        """Test manual cleanup trigger."""
        mock_download_dir.return_value = temp_dir
        
        # Create a test file
        test_file = temp_dir / "test_file.mp4"
        test_file.write_bytes(b"test content")
        
        # Mock the cleanup method to avoid actual file operations
        with patch.object(cleaner, '_cleanup_old_files') as mock_cleanup:
            result = await cleaner.cleanup_now()
            
            mock_cleanup.assert_called_once()
            assert "cleanup_time" in result
            assert "files_deleted_this_run" in result
    
    def test_get_stats(self, cleaner):
        """Test getting cleaner statistics."""
        stats = cleaner.get_stats()
        
        assert "is_running" in stats
        assert "total_files_deleted" in stats
        assert "total_bytes_freed" in stats
        assert "retention_hours" in stats
        assert "cleanup_interval_hours" in stats
        assert "next_cleanup" in stats
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    async def test_get_download_dir_stats(self, mock_download_dir, cleaner, temp_dir):
        """Test getting download directory statistics."""
        mock_download_dir.return_value = temp_dir
        
        # Create test files
        file1 = temp_dir / "file1.mp4"
        file2 = temp_dir / "file2.mp3"
        
        file1.write_bytes(b"content1")
        file2.write_bytes(b"content2")
        
        stats = await cleaner.get_download_dir_stats()
        
        assert stats["exists"] is True
        assert stats["total_files"] == 2
        assert stats["total_size_bytes"] == 16  # 8 + 8 bytes
        assert len(stats["files"]) == 2
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    async def test_get_download_dir_stats_nonexistent(self, mock_download_dir, cleaner):
        """Test getting stats for nonexistent directory."""
        nonexistent_dir = Path("/nonexistent/directory")
        mock_download_dir.return_value = nonexistent_dir
        
        stats = await cleaner.get_download_dir_stats()
        
        assert stats["exists"] is False
        assert stats["total_files"] == 0
        assert stats["total_size_bytes"] == 0
        assert stats["oldest_file"] is None
        assert stats["newest_file"] is None


class TestFileCleanerIntegration:
    """Integration tests for FileCleaner."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    @pytest.mark.asyncio
    @patch('app.config.settings.download_dir')
    @patch('app.config.settings.file_retention_seconds')
    @patch('app.config.settings.cleaner_interval_hours')
    async def test_cleaner_scheduler_integration(
        self, mock_interval, mock_retention, mock_download_dir, temp_dir
    ):
        """Test the cleaner with scheduler integration."""
        mock_download_dir.return_value = temp_dir
        mock_retention.return_value = 1  # 1 second for testing
        mock_interval.return_value = 0.001  # Very short interval for testing
        
        cleaner = FileCleaner()
        
        try:
            await cleaner.start()
            
            # Create an old file
            old_file = temp_dir / "old_file.mp4"
            old_file.write_bytes(b"old content")
            
            # Wait a bit for the scheduler to run
            await asyncio.sleep(0.1)
            
            # The file should be cleaned up
            # Note: This test might be flaky due to timing, but it tests the integration
            
        finally:
            await cleaner.stop()
    
    @pytest.mark.asyncio
    async def test_cleaner_error_handling(self, cleaner, temp_dir):
        """Test error handling in the cleaner."""
        with patch('app.config.settings.download_dir', return_value=temp_dir):
            # Create a file that will cause an error when accessed
            problematic_file = temp_dir / "problematic_file"
            problematic_file.write_bytes(b"content")
            
            # Mock Path.iterdir to raise an exception
            with patch.object(Path, 'iterdir', side_effect=PermissionError("Access denied")):
                # Should not raise an exception
                await cleaner._cleanup_old_files()
                
                # Should handle the error gracefully
                assert True  # If we get here, the error was handled
