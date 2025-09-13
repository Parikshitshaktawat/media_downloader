"""
Instagram Reels Downloader using instaloader.
"""
import os
import shutil
import asyncio
import logging
from pathlib import Path
from typing import Optional
import instaloader
from .models import DownloadRequest, JobStatus
from .config import settings

logger = logging.getLogger(__name__)


class InstagramDownloader:
    """Instagram Reels downloader using instaloader."""
    
    def __init__(self):
        self.loader = instaloader.Instaloader()
        # Configure instaloader to be less aggressive
        self.loader.context.request_timeout = 30
        self.loader.context.max_connection_attempts = 3
    
    def extract_shortcode(self, url: str) -> Optional[str]:
        """Extract shortcode from Instagram URL."""
        try:
            # Handle different Instagram URL formats
            if '/reel/' in url:
                return url.split('/reel/')[-1].split('/')[0].split('?')[0]
            elif '/p/' in url:
                return url.split('/p/')[-1].split('/')[0].split('?')[0]
            elif '/tv/' in url:
                return url.split('/tv/')[-1].split('/')[0].split('?')[0]
            else:
                # Try to extract from the end of URL
                parts = url.split('/')
                for part in reversed(parts):
                    if part and not part.startswith('?') and len(part) > 5:
                        return part.split('?')[0]
        except Exception as e:
            logger.error(f"Failed to extract shortcode from {url}: {e}")
        return None
    
    async def download_reel(self, request: DownloadRequest, job) -> bool:
        """Download Instagram reel."""
        try:
            shortcode = self.extract_shortcode(str(request.url))
            if not shortcode:
                job.update_status(JobStatus.FAILED, "Could not extract shortcode from Instagram URL")
                return False
            
            logger.info(f"Downloading Instagram reel with shortcode: {shortcode}")
            job.update_status(JobStatus.DOWNLOADING, f"Downloading Instagram reel: {shortcode}", 0.1)
            
            # Run instaloader in executor to avoid blocking
            result = await asyncio.get_event_loop().run_in_executor(
                None, self._download_with_instaloader, shortcode, job
            )
            
            if result:
                job.update_status(JobStatus.COMPLETED, "Instagram reel downloaded successfully", 1.0)
                return True
            else:
                job.update_status(JobStatus.FAILED, "Failed to download Instagram reel")
                return False
                
        except Exception as e:
            logger.error(f"Error downloading Instagram reel: {e}")
            job.update_status(JobStatus.FAILED, f"Instagram download error: {e}")
            return False
    
    def _download_with_instaloader(self, shortcode: str, job) -> bool:
        """Download using instaloader (runs in executor)."""
        temp_dir = None
        try:
            # Create temporary directory for download
            temp_dir = Path(settings.download_dir) / f"temp_{shortcode}"
            temp_dir.mkdir(exist_ok=True)
            
            # Get post information
            post = instaloader.Post.from_shortcode(self.loader.context, shortcode)
            
            # Check if it's a video
            if not post.is_video:
                logger.error(f"Post {shortcode} is not a video")
                return False
            
            job.update_status(JobStatus.DOWNLOADING, "Downloading video...", 0.3)
            
            # Download the post
            self.loader.download_post(post, target=str(temp_dir))
            
            job.update_status(JobStatus.DOWNLOADING, "Processing downloaded file...", 0.7)
            
            # Find the downloaded video file
            video_file = None
            for file_path in temp_dir.glob("*.mp4"):
                video_file = file_path
                break
            
            if not video_file:
                logger.error(f"No video file found in {temp_dir}")
                return False
            
            # Move to final location
            final_path = Path(settings.download_dir) / f"{job.job_id}.mp4"
            shutil.move(str(video_file), str(final_path))
            
            # Update job with file info
            file_size = final_path.stat().st_size
            job.update_status(
                JobStatus.COMPLETED,
                "Instagram reel downloaded successfully",
                1.0,
                file_path=str(final_path),
                file_size=file_size
            )
            
            logger.info(f"Successfully downloaded Instagram reel: {final_path}")
            return True
            
        except instaloader.exceptions.LoginRequiredException:
            logger.error("Instagram login required - this reel may be private")
            return False
        except instaloader.exceptions.PrivateProfileNotFollowedException:
            logger.error("Cannot access private Instagram profile")
            return False
        except instaloader.exceptions.PostChangedException:
            logger.error("Instagram post has changed or been deleted")
            return False
        except Exception as e:
            logger.error(f"Instaloader error: {e}")
            return False
        finally:
            # Clean up temporary directory
            if temp_dir and temp_dir.exists():
                try:
                    shutil.rmtree(temp_dir)
                except Exception as e:
                    logger.warning(f"Failed to clean up temp directory {temp_dir}: {e}")
    
    def get_media_info(self, url: str) -> Optional[dict]:
        """Get Instagram media information."""
        try:
            shortcode = self.extract_shortcode(url)
            if not shortcode:
                return None
            
            # Get post info without downloading
            post = instaloader.Post.from_shortcode(self.loader.context, shortcode)
            
            return {
                'id': shortcode,
                'title': post.caption[:100] + '...' if post.caption and len(post.caption) > 100 else post.caption or 'Instagram Reel',
                'duration': post.video_duration if post.is_video else None,
                'is_video': post.is_video,
                'view_count': post.video_view_count if post.is_video else None,
                'uploader': post.owner_username,
                'upload_date': post.date_utc.isoformat() if post.date_utc else None,
                'extractor': 'instagram',
                'url': url
            }
            
        except instaloader.exceptions.LoginRequiredException:
            logger.warning("Instagram login required for media info")
            return None
        except Exception as e:
            logger.warning(f"Failed to get Instagram media info: {e}")
            return None
