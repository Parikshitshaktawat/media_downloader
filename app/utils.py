"""Utility functions for the media downloader service."""

import logging
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse

from .config import settings

logger = logging.getLogger(__name__)


def validate_url(url: str) -> bool:
    """Validate if the URL is supported (YouTube or Instagram)."""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # YouTube domains
        youtube_domains = [
            'youtube.com', 'www.youtube.com', 'm.youtube.com',
            'youtu.be', 'music.youtube.com'
        ]
        
        # Instagram domains
        instagram_domains = [
            'instagram.com', 'www.instagram.com', 'm.instagram.com'
        ]
        
        return domain in youtube_domains or domain in instagram_domains
    except Exception as e:
        logger.warning(f"URL validation failed: {e}")
        return False


def get_available_disk_space(path: Path) -> int:
    """Get available disk space in bytes for the given path."""
    try:
        stat = shutil.disk_usage(path)
        return stat.free
    except Exception as e:
        logger.error(f"Failed to get disk space for {path}: {e}")
        return 0


def check_disk_space_available(required_bytes: int) -> bool:
    """Check if sufficient disk space is available."""
    available = get_available_disk_space(settings.download_dir)
    return available >= required_bytes + settings.min_disk_space_bytes


def get_file_size(path: Path) -> int:
    """Get file size in bytes."""
    try:
        return path.stat().st_size
    except Exception as e:
        logger.error(f"Failed to get file size for {path}: {e}")
        return 0


def get_media_duration(file_path: Path) -> Optional[float]:
    """Get media duration in seconds using ffprobe."""
    try:
        cmd = [
            'ffprobe',
            '-v', 'quiet',
            '-show_entries', 'format=duration',
            '-of', 'csv=p=0',
            str(file_path)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=settings.sync_timeout_seconds
        )
        
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    except Exception as e:
        logger.error(f"Failed to get media duration for {file_path}: {e}")
    
    return None


def atomic_file_write(temp_path: Path, final_path: Path) -> bool:
    """Atomically move a file from temp to final location."""
    try:
        # Ensure the final directory exists
        final_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Move atomically (this is atomic on most filesystems)
        temp_path.rename(final_path)
        return True
    except Exception as e:
        logger.error(f"Failed to atomically move {temp_path} to {final_path}: {e}")
        return False


def cleanup_temp_file(file_path: Path) -> None:
    """Clean up a temporary file."""
    try:
        if file_path.exists():
            file_path.unlink()
            logger.info(f"Cleaned up temp file: {file_path}")
    except Exception as e:
        logger.error(f"Failed to cleanup temp file {file_path}: {e}")


def generate_job_id() -> str:
    """Generate a unique job ID."""
    return f"job_{int(time.time() * 1000)}_{hash(time.time()) % 10000:04d}"


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage."""
    # Remove or replace unsafe characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Remove leading/trailing spaces and dots
    filename = filename.strip(' .')
    # Limit length
    if len(filename) > 200:
        filename = filename[:200]
    return filename


def is_youtube_url(url: str) -> bool:
    """Check if URL is from YouTube."""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        youtube_domains = [
            'youtube.com', 'www.youtube.com', 'm.youtube.com',
            'youtu.be', 'music.youtube.com'
        ]
        return domain in youtube_domains
    except Exception:
        return False


def is_instagram_url(url: str) -> bool:
    """Check if URL is from Instagram."""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        instagram_domains = [
            'instagram.com', 'www.instagram.com', 'm.instagram.com'
        ]
        return domain in instagram_domains
    except Exception:
        return False


def get_media_info(url: str) -> Optional[dict]:
    """Get media information using appropriate method for the platform."""
    # For Instagram, use instaloader
    if 'instagram.com' in url:
        try:
            from .instagram_downloader import InstagramDownloader
            instagram_downloader = InstagramDownloader()
            return instagram_downloader.get_media_info(url)
        except Exception as e:
            logger.warning(f"Instagram media info failed: {e}")
            return None
    
    # For other platforms, use yt-dlp with retry strategies
    strategies = []
    
    if 'youtube.com/shorts' in url:
        strategies = [
            # YouTube Shorts strategies
            ['--user-agent', 'Mozilla/5.0 (iPhone; CPU iPhone OS 14_7_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.2 Mobile/15E148 Safari/604.1'],
            ['--referer', 'https://www.youtube.com/'],
            []  # Default
        ]
    else:
        strategies = [[]]  # Default strategy
    
    for i, extra_args in enumerate(strategies):
        try:
            cmd = [
                'yt-dlp',
                '--dump-json',
                '--no-download',
                '--no-playlist',
                '--no-cache-dir',
                '--user-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            ]
            
            # Add extra args if any
            cmd.extend(extra_args)
            cmd.append(url)
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=settings.sync_timeout_seconds
            )
            
            if result.returncode == 0 and result.stdout.strip():
                import json
                return json.loads(result.stdout.strip())
            else:
                logger.warning(f"yt-dlp info strategy {i+1} failed for {url}: {result.stderr}")
                if i < len(strategies) - 1:
                    import time
                    time.sleep(1)  # Wait before trying next strategy
                    continue
                    
        except Exception as e:
            logger.warning(f"Failed to get media info for {url} (strategy {i+1}): {e}")
            if i < len(strategies) - 1:
                import time
                time.sleep(1)
                continue
    
    logger.warning(f"All strategies failed for media info: {url}")
    return None


def check_media_limits(url: str) -> Tuple[bool, Optional[str]]:
    """Check if media meets duration and size limits."""
    try:
        info = get_media_info(url)
        if not info:
            return False, "Could not retrieve media information"
        
        # Check duration
        duration = info.get('duration')
        if duration and duration > settings.max_duration_seconds:
            return False, f"Media duration ({duration}s) exceeds limit ({settings.max_duration_seconds}s)"
        
        # Check file size (if available)
        filesize = info.get('filesize')
        if filesize and filesize > settings.max_file_size_bytes:
            return False, f"Media size ({filesize} bytes) exceeds limit ({settings.max_file_size_bytes} bytes)"
        
        return True, None
    except Exception as e:
        logger.error(f"Failed to check media limits for {url}: {e}")
        return False, f"Error checking media limits: {e}"
