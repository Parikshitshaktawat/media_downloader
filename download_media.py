#!/usr/bin/env python3
"""
Media Downloader Client Script

This script downloads audio and video from the provided URLs using the media downloader service.
It supports YouTube videos, YouTube Shorts, and Instagram Reels.

Usage:
    python download_media.py

The script will download both audio (MP3) and video (MP4) for each URL.
"""

import asyncio
import json
import time
import requests
from pathlib import Path
from typing import List, Dict, Optional
import argparse
import sys


class MediaDownloaderClient:
    """Client for interacting with the media downloader service."""
    
    def __init__(self, base_url: str = "https://download.ideaorbit.biz"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'MediaDownloaderClient/1.0'
        })
    
    def create_download_job(self, url: str, format_type: str = "mp4", 
                          audio_only: bool = False, max_quality: str = "720p") -> Optional[str]:
        """Create a download job and return the job ID."""
        payload = {
            "url": url,
            "format": format_type,
            "audio_only": audio_only,
            "max_quality": max_quality
        }
        
        try:
            response = self.session.post(f"{self.base_url}/download", json=payload)
            
            # Handle different response codes
            if response.status_code == 200:
                result = response.json()
                if "job_id" in result:
                    return result["job_id"]
                else:
                    print(f"❌ Failed to create job for {url}: {result.get('detail', 'Unknown error')}")
                    return None
            elif response.status_code == 400:
                result = response.json()
                error_msg = result.get('detail', 'Bad request')
                if "Could not retrieve media information" in error_msg:
                    print(f"⚠️ Platform restriction for {url}: {error_msg}")
                    print(f"   This is expected for some URLs due to platform bot detection")
                else:
                    print(f"❌ Bad request for {url}: {error_msg}")
                return None
            else:
                response.raise_for_status()
                
        except requests.exceptions.HTTPError as e:
            print(f"❌ HTTP error for {url}: {e}")
            return None
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Network error for {url}: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"❌ Invalid response for {url}: {e}")
            return None
    
    def get_job_status(self, job_id: str) -> Optional[Dict]:
        """Get the status of a download job."""
        try:
            response = self.session.get(f"{self.base_url}/status/{job_id}")
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ Error getting status for job {job_id}: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"❌ Invalid response for job {job_id}: {e}")
            return None
    
    def download_file(self, job_id: str, output_path: Path) -> bool:
        """Download the completed file."""
        try:
            response = self.session.get(f"{self.base_url}/download/{job_id}")
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(response.content)
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Error downloading file for job {job_id}: {e}")
            return False
        except IOError as e:
            print(f"❌ Error writing file {output_path}: {e}")
            return False
    
    def wait_for_completion(self, job_id: str, timeout: int = 300) -> Optional[Dict]:
        """Wait for a job to complete and return the final status."""
        print(f"⏳ Waiting for job {job_id} to complete...")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            status = self.get_job_status(job_id)
            if not status:
                return None
            
            job_status = status.get("status", "unknown")
            progress = status.get("progress", 0.0)
            message = status.get("message", "")
            
            print(f"📊 Job {job_id}: {job_status} ({progress:.1%}) - {message}")
            
            if job_status == "completed":
                return status
            elif job_status == "failed":
                print(f"❌ Job {job_id} failed: {message}")
                return status
            elif job_status == "cancelled":
                print(f"⚠️ Job {job_id} was cancelled")
                return status
            
            time.sleep(2)
        
        print(f"⏰ Timeout waiting for job {job_id}")
        return None


def get_platform_name(url: str) -> str:
    """Extract platform name from URL."""
    if "youtube.com/shorts" in url:
        return "YouTube Shorts"
    elif "youtube.com" in url:
        return "YouTube"
    elif "instagram.com/reel" in url:
        return "Instagram Reel"
    else:
        return "Unknown"


def sanitize_filename(url: str, format_type: str, audio_only: bool) -> str:
    """Create a safe filename from URL and format."""
    platform = get_platform_name(url).lower().replace(" ", "_")
    
    # Extract video ID or shortcode
    if "youtube.com" in url:
        if "v=" in url:
            video_id = url.split("v=")[1].split("&")[0]
        elif "shorts/" in url:
            video_id = url.split("shorts/")[1].split("?")[0]
        else:
            video_id = "unknown"
        base_name = f"{platform}_{video_id}"
    elif "instagram.com/reel" in url:
        shortcode = url.split("/reel/")[1].split("/")[0]
        base_name = f"{platform}_{shortcode}"
    else:
        base_name = f"{platform}_unknown"
    
    # Add format suffix
    if audio_only:
        return f"{base_name}.mp3"
    else:
        return f"{base_name}.mp4"


async def download_media_for_url(client: MediaDownloaderClient, url: str, 
                                output_dir: Path, download_both: bool = True) -> Dict:
    """Download both audio and video for a given URL."""
    platform = get_platform_name(url)
    print(f"\n🎬 Processing {platform}: {url}")
    
    results = {
        "url": url,
        "platform": platform,
        "audio_job_id": None,
        "video_job_id": None,
        "audio_success": False,
        "video_success": False,
        "audio_file": None,
        "video_file": None
    }
    
    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Download audio
    if download_both:
        print(f"🎵 Creating audio download job...")
        audio_job_id = client.create_download_job(
            url=url, 
            format_type="mp3", 
            audio_only=True
        )
        
        if audio_job_id:
            results["audio_job_id"] = audio_job_id
            print(f"✅ Audio job created: {audio_job_id}")
            
            # Wait for audio completion
            audio_status = client.wait_for_completion(audio_job_id)
            if audio_status and audio_status.get("status") == "completed":
                audio_filename = sanitize_filename(url, "mp3", True)
                audio_path = output_dir / audio_filename
                
                if client.download_file(audio_job_id, audio_path):
                    results["audio_success"] = True
                    results["audio_file"] = str(audio_path)
                    print(f"✅ Audio downloaded: {audio_path}")
                else:
                    print(f"❌ Failed to download audio file")
            else:
                print(f"❌ Audio download failed")
        else:
            print(f"❌ Failed to create audio job")
    
    # Download video
    print(f"🎥 Creating video download job...")
    video_job_id = client.create_download_job(
        url=url, 
        format_type="mp4", 
        audio_only=False,
        max_quality="720p"
    )
    
    if video_job_id:
        results["video_job_id"] = video_job_id
        print(f"✅ Video job created: {video_job_id}")
        
        # Wait for video completion
        video_status = client.wait_for_completion(video_job_id)
        if video_status and video_status.get("status") == "completed":
            video_filename = sanitize_filename(url, "mp4", False)
            video_path = output_dir / video_filename
            
            if client.download_file(video_job_id, video_path):
                results["video_success"] = True
                results["video_file"] = str(video_path)
                print(f"✅ Video downloaded: {video_path}")
            else:
                print(f"❌ Failed to download video file")
        else:
            print(f"❌ Video download failed")
    else:
        print(f"❌ Failed to create video job")
    
    return results


async def main():
    """Main function to download media from all provided URLs."""
    parser = argparse.ArgumentParser(description="Download media from various platforms")
    parser.add_argument("--output-dir", "-o", default="./downloads", 
                       help="Output directory for downloaded files")
    parser.add_argument("--audio-only", "-a", action="store_true",
                       help="Download only audio files")
    parser.add_argument("--video-only", "-v", action="store_true", 
                       help="Download only video files")
    parser.add_argument("--base-url", default="https://download.ideaorbit.biz",
                       help="Base URL of the media downloader service")
    
    args = parser.parse_args()
    
    # URLs provided by the user
    urls = [
        "https://www.youtube.com/watch?v=zBjJUV-lzHo",  # YouTube video
        "https://youtube.com/shorts/-hQHjG59-pg?si=YYY9afkZJNFzeeQU",  # YouTube Shorts
        "https://www.instagram.com/reel/DOVL9_lCHfp/?igsh=MW41b3g4dGhyaXlybg=="  # Instagram Reel
    ]
    
    # Determine download mode
    if args.audio_only and args.video_only:
        print("❌ Cannot specify both --audio-only and --video-only")
        sys.exit(1)
    elif args.audio_only:
        download_both = False
        download_audio = True
        download_video = False
    elif args.video_only:
        download_both = False
        download_audio = False
        download_video = True
    else:
        download_both = True
        download_audio = True
        download_video = True
    
    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Initialize client
    client = MediaDownloaderClient(args.base_url)
    
    print(f"🚀 Starting media downloads...")
    print(f"📁 Output directory: {output_dir.absolute()}")
    print(f"🔗 Service URL: {args.base_url}")
    print(f"📊 Download mode: {'Both audio and video' if download_both else 'Audio only' if download_audio else 'Video only'}")
    print(f"📋 URLs to process: {len(urls)}")
    
    # Test service connectivity
    try:
        response = client.session.get(f"{args.base_url}/health")
        if response.status_code == 200:
            print(f"✅ Service is healthy")
        else:
            print(f"⚠️ Service health check failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Cannot connect to service: {e}")
        sys.exit(1)
    
    # Process each URL
    all_results = []
    for i, url in enumerate(urls, 1):
        print(f"\n{'='*60}")
        print(f"📋 Processing URL {i}/{len(urls)}")
        
        try:
            if download_both:
                result = await download_media_for_url(client, url, output_dir, True)
            else:
                # Download only audio or only video
                result = await download_media_for_url(client, url, output_dir, False)
                if download_audio:
                    # Create audio-only job
                    audio_job_id = client.create_download_job(url, "mp3", True)
                    if audio_job_id:
                        result["audio_job_id"] = audio_job_id
                        audio_status = client.wait_for_completion(audio_job_id)
                        if audio_status and audio_status.get("status") == "completed":
                            audio_filename = sanitize_filename(url, "mp3", True)
                            audio_path = output_dir / audio_filename
                            if client.download_file(audio_job_id, audio_path):
                                result["audio_success"] = True
                                result["audio_file"] = str(audio_path)
                elif download_video:
                    # Create video-only job
                    video_job_id = client.create_download_job(url, "mp4", False, "720p")
                    if video_job_id:
                        result["video_job_id"] = video_job_id
                        video_status = client.wait_for_completion(video_job_id)
                        if video_status and video_status.get("status") == "completed":
                            video_filename = sanitize_filename(url, "mp4", False)
                            video_path = output_dir / video_filename
                            if client.download_file(video_job_id, video_path):
                                result["video_success"] = True
                                result["video_file"] = str(video_path)
            
            all_results.append(result)
            
        except Exception as e:
            print(f"❌ Error processing {url}: {e}")
            all_results.append({
                "url": url,
                "platform": get_platform_name(url),
                "error": str(e)
            })
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"📊 DOWNLOAD SUMMARY")
    print(f"{'='*60}")
    
    total_urls = len(urls)
    successful_audio = sum(1 for r in all_results if r.get("audio_success", False))
    successful_video = sum(1 for r in all_results if r.get("video_success", False))
    
    print(f"📋 Total URLs processed: {total_urls}")
    if download_audio or download_both:
        print(f"🎵 Audio downloads successful: {successful_audio}/{total_urls}")
    if download_video or download_both:
        print(f"🎥 Video downloads successful: {successful_video}/{total_urls}")
    
    print(f"\n📁 Files downloaded to: {output_dir.absolute()}")
    
    # List downloaded files
    downloaded_files = []
    for result in all_results:
        if result.get("audio_file"):
            downloaded_files.append(result["audio_file"])
        if result.get("video_file"):
            downloaded_files.append(result["video_file"])
    
    if downloaded_files:
        print(f"\n📄 Downloaded files:")
        for file_path in downloaded_files:
            file_size = Path(file_path).stat().st_size if Path(file_path).exists() else 0
            print(f"  ✅ {Path(file_path).name} ({file_size:,} bytes)")
    else:
        print(f"\n❌ No files were successfully downloaded")
    
    # Save results to JSON
    results_file = output_dir / "download_results.json"
    with open(results_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    print(f"\n💾 Results saved to: {results_file}")


if __name__ == "__main__":
    asyncio.run(main())
