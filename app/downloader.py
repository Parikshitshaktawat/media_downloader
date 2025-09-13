"""Download worker for handling media downloads with yt-dlp."""

import asyncio
import logging
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

from .config import settings
from .models import DownloadRequest, JobStatus
from .utils import (
    atomic_file_write, cleanup_temp_file, generate_job_id,
    get_media_duration, get_file_size, check_disk_space_available,
    check_media_limits, validate_url
)
from .instagram_downloader import InstagramDownloader

logger = logging.getLogger(__name__)


class DownloadJob:
    """Represents a download job with its state and metadata."""
    
    def __init__(self, job_id: str, request: DownloadRequest):
        self.job_id = job_id
        self.request = request
        self.status = JobStatus.PENDING
        self.progress = 0.0
        self.message = "Job created"
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        self.file_path: Optional[Path] = None
        self.file_size: Optional[int] = None
        self.duration: Optional[float] = None
        self.error: Optional[str] = None
        self._process: Optional[subprocess.Popen] = None
    
    def to_dict(self) -> dict:
        """Convert job to dictionary for API response."""
        return {
            "job_id": self.job_id,
            "status": self.status.value,
            "progress": self.progress,
            "message": self.message,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "file_path": str(self.file_path) if self.file_path else None,
            "file_size": self.file_size,
            "duration": self.duration,
            "error": self.error
        }
    
    def update_status(self, status: JobStatus, message: str, progress: float = None):
        """Update job status and metadata."""
        self.status = status
        self.message = message
        self.updated_at = datetime.utcnow()
        if progress is not None:
            self.progress = progress
        logger.info(f"Job {self.job_id}: {status.value} - {message}")


class DownloadManager:
    """Manages download jobs and concurrency limits."""
    
    def __init__(self):
        self.jobs: Dict[str, DownloadJob] = {}
        self.active_downloads = 0
        self._lock = asyncio.Lock()
        self.instagram_downloader = InstagramDownloader()
    
    async def create_job(self, request: DownloadRequest) -> Tuple[str, Optional[str]]:
        """Create a new download job."""
        # Validate URL
        if not validate_url(str(request.url)):
            return None, "Unsupported URL. Only YouTube and Instagram URLs are supported."
        
        # Check media limits before starting
        is_valid, error_msg = check_media_limits(str(request.url))
        if not is_valid:
            return None, error_msg
        
        # Check disk space
        if not check_disk_space_available(settings.max_file_size_bytes):
            return None, "Insufficient disk space available"
        
        # Check concurrency limit
        async with self._lock:
            if self.active_downloads >= settings.max_concurrent_downloads:
                return None, f"Maximum concurrent downloads ({settings.max_concurrent_downloads}) reached"
        
        # Create job
        job_id = generate_job_id()
        job = DownloadJob(job_id, request)
        self.jobs[job_id] = job
        
        # Start download asynchronously
        asyncio.create_task(self._process_job(job))
        
        return job_id, None
    
    async def get_job_status(self, job_id: str) -> Optional[DownloadJob]:
        """Get job status by ID."""
        return self.jobs.get(job_id)
    
    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a running job."""
        job = self.jobs.get(job_id)
        if not job:
            return False
        
        if job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
            return False
        
        # Kill the process if running
        if job._process and job._process.poll() is None:
            try:
                job._process.terminate()
                job._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                job._process.kill()
            except Exception as e:
                logger.error(f"Error cancelling job {job_id}: {e}")
        
        job.update_status(JobStatus.CANCELLED, "Job cancelled by user")
        return True
    
    async def _process_job(self, job: DownloadJob):
        """Process a download job."""
        async with self._lock:
            self.active_downloads += 1
        
        try:
            await self._download_media(job)
        except Exception as e:
            logger.error(f"Unexpected error in job {job.job_id}: {e}")
            job.update_status(JobStatus.FAILED, f"Unexpected error: {e}")
        finally:
            async with self._lock:
                self.active_downloads -= 1
    
    async def _download_media(self, job: DownloadJob):
        """Download media using yt-dlp."""
        job.update_status(JobStatus.DOWNLOADING, "Starting download", 0.0)
        
        # Determine output format and quality
        output_format = self._get_output_format(job.request)
        output_template = self._get_output_template(job.job_id, output_format)
        
        # For Instagram, use dedicated Instagram downloader
        if 'instagram.com' in str(job.request.url):
            await self.instagram_downloader.download_reel(job.request, job)
            return
        
        # For YouTube Shorts with authentication issues, try different approaches
        if 'youtube.com/shorts' in str(job.request.url):
            await self._download_youtube_shorts_with_retry(job, output_template)
            return
        
        # Build yt-dlp command
        cmd = self._build_ytdlp_command(job.request, output_template)
        
        logger.info(f"Starting download for job {job.job_id}: {' '.join(cmd)}")
        
        try:
            # Start the download process
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=str(settings.download_dir)
            )
            
            job._process = process
            
            # Wait for completion with timeout
            try:
                stdout, stderr = process.communicate(timeout=settings.job_timeout_seconds)
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                raise Exception("Download timeout exceeded")
            
            if process.returncode != 0:
                error_msg = stderr.strip() or "Unknown download error"
                raise Exception(f"yt-dlp failed: {error_msg}")
            
            # Find the downloaded file
            downloaded_file = self._find_downloaded_file(job.job_id, output_format)
            if not downloaded_file or not downloaded_file.exists():
                raise Exception("Downloaded file not found")
            
            # Validate file size
            file_size = get_file_size(downloaded_file)
            if file_size > settings.max_file_size_bytes:
                cleanup_temp_file(downloaded_file)
                raise Exception(f"Downloaded file size ({file_size} bytes) exceeds limit")
            
            # Get media duration
            duration = get_media_duration(downloaded_file)
            if duration and duration > settings.max_duration_seconds:
                cleanup_temp_file(downloaded_file)
                raise Exception(f"Media duration ({duration}s) exceeds limit")
            
            # Set final file path
            job.file_path = downloaded_file
            job.file_size = file_size
            job.duration = duration
            
            job.update_status(JobStatus.COMPLETED, "Download completed successfully", 1.0)
            logger.info(f"Download completed for job {job.job_id}: {downloaded_file}")
            
        except Exception as e:
            error_msg = str(e)
            job.update_status(JobStatus.FAILED, f"Download failed: {error_msg}")
            job.error = error_msg
            
            # Clean up any partial files
            if job.file_path and job.file_path.exists():
                cleanup_temp_file(job.file_path)
            
            logger.error(f"Download failed for job {job.job_id}: {error_msg}")
    
    def _get_output_format(self, request: DownloadRequest) -> str:
        """Determine the output format based on request."""
        if request.audio_only:
            return "mp3"
        elif request.format.value != "auto":
            return request.format.value
        else:
            return "mp4"  # Default to mp4 for video
    
    def _get_output_template(self, job_id: str, format: str) -> str:
        """Get the output template for yt-dlp."""
        return f"{job_id}.%(ext)s"
    
    def _build_ytdlp_command(self, request: DownloadRequest, output_template: str) -> list:
        """Build the yt-dlp command based on the request."""
        cmd = [
            'yt-dlp',
            '--restrict-filenames',
            '--no-playlist',
            '--no-cache-dir',
            '--user-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            '--output', output_template,
        ]
        
        if request.audio_only:
            # Audio extraction
            cmd.extend([
                '--extract-audio',
                '--audio-format', 'mp3',
                '--audio-quality', '0',  # Best quality
            ])
        else:
            # Video download with quality limits
            if request.max_quality:
                quality_map = {
                    '720p': 'bestvideo[height<=720]+bestaudio/best[height<=720]',
                    '480p': 'bestvideo[height<=480]+bestaudio/best[height<=480]',
                    '360p': 'bestvideo[height<=360]+bestaudio/best[height<=360]',
                }
                quality = quality_map.get(request.max_quality, 'bestvideo[height<=720]+bestaudio/best[height<=720]')
                cmd.extend(['--format', quality])
            
            cmd.extend(['--merge-output-format', 'mp4'])
        
        # Add Instagram-specific options
        if 'instagram.com' in str(request.url):
            cmd.extend([
                '--extractor-args', 'instagram:api_mode=web',
                '--sleep-interval', '1',
                '--max-sleep-interval', '3'
            ])
        
        # Add the URL
        cmd.append(str(request.url))
        
        return cmd
    
    async def _download_instagram_with_retry(self, job: DownloadJob, output_template: str):
        """Download Instagram content with multiple retry strategies."""
        strategies = [
            # Strategy 1: Standard approach with user agent
            {
                'name': 'Standard with User Agent',
                'extra_args': ['--user-agent', 'Mozilla/5.0 (iPhone; CPU iPhone OS 14_7_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.2 Mobile/15E148 Safari/604.1']
            },
            # Strategy 2: Mobile user agent
            {
                'name': 'Mobile User Agent',
                'extra_args': ['--user-agent', 'Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.120 Mobile Safari/537.36']
            },
            # Strategy 3: Desktop Chrome
            {
                'name': 'Desktop Chrome',
                'extra_args': ['--user-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36']
            }
        ]
        
        for i, strategy in enumerate(strategies):
            try:
                logger.info(f"Trying Instagram download strategy {i+1}: {strategy['name']}")
                job.update_status(JobStatus.DOWNLOADING, f"Trying {strategy['name']}", 0.1 + (i * 0.2))
                
                # Build command with strategy-specific args
                cmd = self._build_ytdlp_command(job.request, output_template)
                # Insert extra args before the URL
                cmd = cmd[:-1] + strategy['extra_args'] + [cmd[-1]]
                
                logger.info(f"Instagram download command: {' '.join(cmd)}")
                
                # Run the command
                result = await asyncio.get_event_loop().run_in_executor(
                    None, self._run_download_command, cmd, job
                )
                
                if result:
                    logger.info(f"Instagram download successful with strategy: {strategy['name']}")
                    return
                    
            except Exception as e:
                logger.warning(f"Instagram strategy {strategy['name']} failed: {e}")
                if i < len(strategies) - 1:
                    await asyncio.sleep(2)  # Wait before trying next strategy
                    continue
        
        # All strategies failed
        job.update_status(JobStatus.FAILED, "All Instagram download strategies failed")
    
    async def _download_youtube_shorts_with_retry(self, job: DownloadJob, output_template: str):
        """Download YouTube Shorts with multiple retry strategies."""
        strategies = [
            # Strategy 1: Standard approach
            {
                'name': 'Standard YouTube Shorts',
                'extra_args': []
            },
            # Strategy 2: With different user agent
            {
                'name': 'Mobile User Agent',
                'extra_args': ['--user-agent', 'Mozilla/5.0 (iPhone; CPU iPhone OS 14_7_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.2 Mobile/15E148 Safari/604.1']
            },
            # Strategy 3: With referer
            {
                'name': 'With Referer',
                'extra_args': ['--referer', 'https://www.youtube.com/']
            }
        ]
        
        for i, strategy in enumerate(strategies):
            try:
                logger.info(f"Trying YouTube Shorts strategy {i+1}: {strategy['name']}")
                job.update_status(JobStatus.DOWNLOADING, f"Trying {strategy['name']}", 0.1 + (i * 0.2))
                
                # Build command with strategy-specific args
                cmd = self._build_ytdlp_command(job.request, output_template)
                # Insert extra args before the URL
                cmd = cmd[:-1] + strategy['extra_args'] + [cmd[-1]]
                
                logger.info(f"YouTube Shorts download command: {' '.join(cmd)}")
                
                # Run the command
                result = await asyncio.get_event_loop().run_in_executor(
                    None, self._run_download_command, cmd, job
                )
                
                if result:
                    logger.info(f"YouTube Shorts download successful with strategy: {strategy['name']}")
                    return
                    
            except Exception as e:
                logger.warning(f"YouTube Shorts strategy {strategy['name']} failed: {e}")
                if i < len(strategies) - 1:
                    await asyncio.sleep(2)  # Wait before trying next strategy
                    continue
        
        # All strategies failed
        job.update_status(JobStatus.FAILED, "All YouTube Shorts download strategies failed")
    
    def _run_download_command(self, cmd: list, job: DownloadJob) -> bool:
        """Run the download command and return success status."""
        try:
            # Change to download directory
            download_dir = Path(settings.download_dir)
            download_dir.mkdir(parents=True, exist_ok=True)
            
            # Run the command
            process = subprocess.run(
                cmd,
                cwd=str(download_dir),
                capture_output=True,
                text=True,
                timeout=settings.job_timeout_seconds
            )
            
            if process.returncode == 0:
                # Find the downloaded file
                downloaded_file = self._find_downloaded_file(job.job_id, job.request.format)
                if downloaded_file and downloaded_file.exists():
                    # Update job with file info
                    file_size = downloaded_file.stat().st_size
                    job.update_status(
                        JobStatus.COMPLETED,
                        "Download completed successfully",
                        1.0,
                        file_path=str(downloaded_file),
                        file_size=file_size
                    )
                    return True
                else:
                    job.update_status(JobStatus.FAILED, "Download completed but file not found")
                    return False
            else:
                error_msg = f"yt-dlp failed: {process.stderr}"
                job.update_status(JobStatus.FAILED, error_msg)
                return False
                
        except subprocess.TimeoutExpired:
            job.update_status(JobStatus.FAILED, "Download timeout")
            return False
        except Exception as e:
            job.update_status(JobStatus.FAILED, f"Download error: {e}")
            return False
    
    def _find_downloaded_file(self, job_id: str, expected_format: str) -> Optional[Path]:
        """Find the downloaded file in the download directory."""
        download_dir = Path(settings.download_dir)
        
        # Look for files starting with the job_id
        for file_path in download_dir.glob(f"{job_id}.*"):
            if file_path.is_file():
                return file_path
        
        return None


# Global download manager instance
download_manager = DownloadManager()
