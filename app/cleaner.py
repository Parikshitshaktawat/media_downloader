"""Background file cleaner for removing old downloaded files."""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from .config import settings

logger = logging.getLogger(__name__)


class FileCleaner:
    """Background service for cleaning up old downloaded files."""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.is_running = False
        self._cleanup_count = 0
        self._total_freed_bytes = 0
    
    async def start(self):
        """Start the background cleaner service."""
        if self.is_running:
            logger.warning("File cleaner is already running")
            return
        
        # Schedule the cleanup job
        self.scheduler.add_job(
            self._cleanup_old_files,
            trigger=IntervalTrigger(hours=settings.cleaner_interval_hours),
            id='file_cleanup',
            name='Clean up old downloaded files',
            replace_existing=True
        )
        
        self.scheduler.start()
        self.is_running = True
        
        # Run initial cleanup
        await self._cleanup_old_files()
        
        logger.info(f"File cleaner started - will run every {settings.cleaner_interval_hours} hours")
    
    async def stop(self):
        """Stop the background cleaner service."""
        if not self.is_running:
            return
        
        self.scheduler.shutdown(wait=True)
        self.is_running = False
        logger.info("File cleaner stopped")
    
    async def _cleanup_old_files(self):
        """Clean up files older than the retention period."""
        try:
            logger.info("Starting file cleanup...")
            
            cutoff_time = datetime.utcnow() - timedelta(seconds=settings.file_retention_seconds)
            download_dir = Path(settings.download_dir)
            
            if not download_dir.exists():
                logger.warning(f"Download directory {download_dir} does not exist")
                return
            
            deleted_files = []
            freed_bytes = 0
            
            # Find all files in the download directory
            for file_path in download_dir.iterdir():
                if not file_path.is_file():
                    continue
                
                try:
                    # Check file modification time
                    file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                    
                    if file_mtime < cutoff_time:
                        file_size = file_path.stat().st_size
                        
                        # Delete the file
                        file_path.unlink()
                        
                        deleted_files.append(file_path.name)
                        freed_bytes += file_size
                        
                        logger.debug(f"Deleted old file: {file_path.name} (age: {datetime.utcnow() - file_mtime})")
                
                except Exception as e:
                    logger.error(f"Error processing file {file_path}: {e}")
            
            # Update statistics
            self._cleanup_count += len(deleted_files)
            self._total_freed_bytes += freed_bytes
            
            if deleted_files:
                logger.info(
                    f"Cleanup completed: deleted {len(deleted_files)} files, "
                    f"freed {freed_bytes / (1024*1024):.2f} MB"
                )
            else:
                logger.info("Cleanup completed: no old files found")
                
        except Exception as e:
            logger.error(f"Error during file cleanup: {e}")
    
    async def cleanup_now(self) -> dict:
        """Manually trigger cleanup and return statistics."""
        logger.info("Manual cleanup triggered")
        
        before_count = self._cleanup_count
        before_bytes = self._total_freed_bytes
        
        await self._cleanup_old_files()
        
        return {
            "files_deleted_this_run": self._cleanup_count - before_count,
            "bytes_freed_this_run": self._total_freed_bytes - before_bytes,
            "total_files_deleted": self._cleanup_count,
            "total_bytes_freed": self._total_freed_bytes,
            "cleanup_time": datetime.utcnow().isoformat()
        }
    
    def get_stats(self) -> dict:
        """Get cleaner statistics."""
        return {
            "is_running": self.is_running,
            "total_files_deleted": self._cleanup_count,
            "total_bytes_freed": self._total_freed_bytes,
            "retention_hours": settings.file_retention_hours,
            "cleanup_interval_hours": settings.cleaner_interval_hours,
            "next_cleanup": self._get_next_cleanup_time()
        }
    
    def _get_next_cleanup_time(self) -> str:
        """Get the next scheduled cleanup time."""
        if not self.is_running or not self.scheduler.get_job('file_cleanup'):
            return "Not scheduled"
        
        next_run = self.scheduler.get_job('file_cleanup').next_run_time
        return next_run.isoformat() if next_run else "Not scheduled"
    
    async def get_download_dir_stats(self) -> dict:
        """Get statistics about the download directory."""
        download_dir = Path(settings.download_dir)
        
        if not download_dir.exists():
            return {
                "exists": False,
                "total_files": 0,
                "total_size_bytes": 0,
                "oldest_file": None,
                "newest_file": None
            }
        
        files = []
        total_size = 0
        
        for file_path in download_dir.iterdir():
            if file_path.is_file():
                try:
                    stat = file_path.stat()
                    files.append({
                        "name": file_path.name,
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        "age_hours": (datetime.utcnow() - datetime.fromtimestamp(stat.st_mtime)).total_seconds() / 3600
                    })
                    total_size += stat.st_size
                except Exception as e:
                    logger.error(f"Error getting stats for {file_path}: {e}")
        
        # Sort by modification time
        files.sort(key=lambda x: x["modified"])
        
        return {
            "exists": True,
            "total_files": len(files),
            "total_size_bytes": total_size,
            "oldest_file": files[0] if files else None,
            "newest_file": files[-1] if files else None,
            "files": files
        }


# Global cleaner instance
file_cleaner = FileCleaner()
