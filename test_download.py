#!/usr/bin/env python3
"""
Test script to demonstrate the media downloader client functionality.

This script tests the download functionality with a simple example.
"""

import asyncio
import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from download_media import MediaDownloaderClient


async def test_service_connection():
    """Test basic service connectivity and functionality."""
    
    print("🧪 Testing Media Downloader Service Connection")
    print("=" * 50)
    
    # Initialize client
    client = MediaDownloaderClient("https://download.ideaorbit.biz")
    
    # Test 1: Health check
    print("1️⃣ Testing service health...")
    try:
        response = client.session.get(f"{client.base_url}/health")
        if response.status_code == 200:
            print("   ✅ Service is healthy")
        else:
            print(f"   ❌ Service health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Cannot connect to service: {e}")
        return False
    
    # Test 2: Create a download job
    print("\n2️⃣ Testing job creation...")
    test_url = "https://www.youtube.com/watch?v=zBjJUV-lzHo"
    
    job_id = client.create_download_job(
        url=test_url,
        format_type="mp4",
        audio_only=False,
        max_quality="720p"
    )
    
    if job_id:
        print(f"   ✅ Job created successfully: {job_id}")
        
        # Test 3: Check job status
        print("\n3️⃣ Testing job status...")
        status = client.get_job_status(job_id)
        if status:
            print(f"   ✅ Job status retrieved: {status.get('status', 'unknown')}")
            print(f"   📊 Progress: {status.get('progress', 0.0):.1%}")
            print(f"   💬 Message: {status.get('message', 'No message')}")
        else:
            print("   ❌ Failed to get job status")
            return False
    else:
        print("   ❌ Failed to create job")
        return False
    
    print("\n🎉 All tests passed! The service is working correctly.")
    print("\n💡 You can now run the full download script:")
    print("   python3 download_media.py")
    
    return True


if __name__ == "__main__":
    success = asyncio.run(test_service_connection())
    sys.exit(0 if success else 1)
