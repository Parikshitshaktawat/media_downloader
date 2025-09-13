#!/usr/bin/env python3
"""
Direct download test using pytubefix for YouTube content.

This script tests downloading YouTube videos and shorts directly using pytubefix
with PoToken support to bypass bot detection.
"""

import sys
import os
from pathlib import Path
from pytubefix import YouTube


def download_with_pytubefix(url, output_path, audio_only=False, quality="720p"):
    """Download content using pytubefix with PoToken support."""
    
    # Pre-configured visitorData and PoToken
    visitor_data = "CgtmQ3libVlKb0Y1OCjQ9pfGBjIKCgJBVRIEGgAgZg%3D%3D"
    po_token = "Mngj2qbZztw9uSPmE8D-z5UF-AUt9seQAFeq3t8Wm7gV0qbOQOBkmAHxg7Yiy9zTpYCWvNMQE5ZWfJx0_9kIHMPmmxsd7dBdfwHnGKu3VSrj8LKTFCV8XDaKwPRI-af5-XI4cNTq9t7p0CxKkSSs_Wk9By3yJEEexes="
    
    try:
        print(f"Creating YouTube object for: {url}")
        # Use WEB client with pre-configured PoToken
        yt = YouTube(url, 'WEB', use_po_token=True)
        
        print(f"Title: {yt.title}")
        print(f"Duration: {yt.length} seconds")
        
        if audio_only:
            # Download audio only
            print("Downloading audio stream...")
            stream = yt.streams.filter(only_audio=True).first()
            if stream:
                output_file = stream.download(output_path=output_path)
                print(f"Audio downloaded to: {output_file}")
                return True, f"Audio downloaded: {output_file}", ""
            else:
                return False, "", "No audio stream available"
        else:
            # Download video
            print(f"Downloading video stream (quality: {quality})...")
            if quality == "720p":
                stream = yt.streams.filter(progressive=True, file_extension='mp4', res='720p').first()
                if not stream:
                    stream = yt.streams.filter(progressive=True, file_extension='mp4').order_by('resolution').desc().first()
            elif quality == "480p":
                stream = yt.streams.filter(progressive=True, file_extension='mp4', res='480p').first()
                if not stream:
                    stream = yt.streams.filter(progressive=True, file_extension='mp4').order_by('resolution').desc().first()
            else:
                stream = yt.streams.filter(progressive=True, file_extension='mp4').order_by('resolution').desc().first()
            
            if stream:
                output_file = stream.download(output_path=output_path)
                print(f"Video downloaded to: {output_file}")
                return True, f"Video downloaded: {output_file}", ""
            else:
                return False, "", "No video stream available"
                
    except Exception as e:
        return False, "", str(e)


def test_youtube_video():
    """Test downloading YouTube video."""
    print("🎬 Testing YouTube Video Download")
    print("=" * 40)
    
    url = "https://www.youtube.com/watch?v=zBjJUV-lzHo"
    output_dir = Path("test_downloads")
    output_dir.mkdir(exist_ok=True)
    
    # Test video download
    print("📹 Downloading video...")
    success, stdout, stderr = download_with_pytubefix(url, str(output_dir), audio_only=False, quality="720p")
    
    if success:
        print("✅ Video download successful")
        print(f"Output: {stdout}")
    else:
        print("❌ Video download failed")
        print(f"Error: {stderr}")
    
    # Test audio download
    print("\n🎵 Downloading audio...")
    success, stdout, stderr = download_with_pytubefix(url, str(output_dir), audio_only=True)
    
    if success:
        print("✅ Audio download successful")
        print(f"Output: {stdout}")
    else:
        print("❌ Audio download failed")
        print(f"Error: {stderr}")
    
    return success


def test_youtube_shorts():
    """Test downloading YouTube Shorts."""
    print("\n🎬 Testing YouTube Shorts Download")
    print("=" * 40)
    
    url = "https://youtube.com/shorts/A9La8KB-8MY?si=mDXLyisrTKHAjgmC"
    output_dir = Path("test_downloads")
    output_dir.mkdir(exist_ok=True)
    
    # Test video download
    print("📹 Downloading shorts video...")
    success, stdout, stderr = download_with_pytubefix(url, str(output_dir), audio_only=False, quality="720p")
    
    if success:
        print("✅ Shorts video download successful")
        print(f"Output: {stdout}")
    else:
        print("❌ Shorts video download failed")
        print(f"Error: {stderr}")
    
    # Test audio download
    print("\n🎵 Downloading shorts audio...")
    success, stdout, stderr = download_with_pytubefix(url, str(output_dir), audio_only=True)
    
    if success:
        print("✅ Shorts audio download successful")
        print(f"Output: {stdout}")
    else:
        print("❌ Shorts audio download failed")
        print(f"Error: {stderr}")
    
    return success


def main():
    """Main test function."""
    print("🧪 Direct YouTube Download Test with PyTubeFix")
    print("=" * 50)
    
    # Check if pytubefix is available
    try:
        import pytubefix
        print(f"✅ pytubefix version: {pytubefix.__version__}")
    except ImportError:
        print("❌ pytubefix is not installed")
        print("Install with: pip install pytubefix")
        return False
    
    # Run tests
    video_success = test_youtube_video()
    shorts_success = test_youtube_shorts()
    
    # Summary
    print("\n📊 Test Summary")
    print("=" * 30)
    print(f"YouTube Video: {'✅ Success' if video_success else '❌ Failed'}")
    print(f"YouTube Shorts: {'✅ Success' if shorts_success else '❌ Failed'}")
    
    if video_success or shorts_success:
        print(f"\n📁 Downloaded files are in: {Path('test_downloads').absolute()}")
    
    return video_success or shorts_success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
