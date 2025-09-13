#!/usr/bin/env python3
"""
Simple example of using the media downloader client script.

This demonstrates how to use the download_media.py script programmatically.
"""

import asyncio
import sys
from pathlib import Path

# Add the current directory to Python path to import our script
sys.path.insert(0, str(Path(__file__).parent))

from download_media import MediaDownloaderClient, download_media_for_url


async def simple_example():
    """Simple example of downloading media from a single URL."""
    
    # Initialize the client
    client = MediaDownloaderClient("https://download.ideaorbit.biz")
    
    # Test URL (you can replace this with any valid URL)
    test_url = "https://www.youtube.com/watch?v=zBjJUV-lzHo"
    
    # Create output directory
    output_dir = Path("./example_downloads")
    output_dir.mkdir(exist_ok=True)
    
    print(f"🎬 Downloading media from: {test_url}")
    print(f"📁 Output directory: {output_dir.absolute()}")
    
    # Download both audio and video
    result = await download_media_for_url(client, test_url, output_dir, download_both=True)
    
    # Print results
    print(f"\n📊 Results:")
    print(f"  URL: {result['url']}")
    print(f"  Platform: {result['platform']}")
    print(f"  Audio success: {result['audio_success']}")
    print(f"  Video success: {result['video_success']}")
    
    if result['audio_file']:
        print(f"  Audio file: {result['audio_file']}")
    if result['video_file']:
        print(f"  Video file: {result['video_file']}")


if __name__ == "__main__":
    asyncio.run(simple_example())
