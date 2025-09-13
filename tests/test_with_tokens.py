#!/usr/bin/env python3
"""
Test script with automatic token input for pytubefix.
"""

import sys
import os
from pathlib import Path
from pytubefix import YouTube
import subprocess
from io import StringIO

def test_download_with_tokens():
    """Test download with pre-configured tokens."""
    
    # Pre-configured visitorData and PoToken
    visitor_data = "CgtmQ3libVlKb0Y1OCjQ9pfGBjIKCgJBVRIEGgAgZg%3D%3D"
    po_token = "Mngj2qbZztw9uSPmE8D-z5UF-AUt9seQAFeq3t8Wm7gV0qbOQOBkmAHxg7Yiy9zTpYCWvNMQE5ZWfJx0_9kIHMPmmxsd7dBdfwHnGKu3VSrj8LKTFCV8XDaKwPRI-af5-XI4cNTq9t7p0CxKkSSs_Wk9By3yJEEexes="
    
    # Test URLs
    urls = [
        "https://www.youtube.com/watch?v=zBjJUV-lzHo",
        "https://youtube.com/shorts/A9La8KB-8MY?si=mDXLyisrTKHAjgmC"
    ]
    
    output_dir = Path("test_downloads")
    output_dir.mkdir(exist_ok=True)
    
    for i, url in enumerate(urls, 1):
        print(f"\n🎬 Testing URL {i}: {url}")
        print("=" * 50)
        
        try:
            # Create YouTube object
            print("Creating YouTube object...")
            yt = YouTube(url, 'WEB', use_po_token=True)
            
            print(f"Title: {yt.title}")
            print(f"Duration: {yt.length} seconds")
            
            # Test video download
            print("\n📹 Downloading video...")
            stream = yt.streams.filter(progressive=True, file_extension='mp4').order_by('resolution').desc().first()
            if stream:
                output_file = stream.download(output_path=str(output_dir))
                print(f"✅ Video downloaded: {output_file}")
            else:
                print("❌ No video stream available")
            
            # Test audio download
            print("\n🎵 Downloading audio...")
            audio_stream = yt.streams.filter(only_audio=True).first()
            if audio_stream:
                audio_file = audio_stream.download(output_path=str(output_dir))
                print(f"✅ Audio downloaded: {audio_file}")
            else:
                print("❌ No audio stream available")
                
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print(f"\n📁 Files downloaded to: {output_dir.absolute()}")

if __name__ == "__main__":
    # Pre-configured visitorData and PoToken
    visitor_data = "CgtmQ3libVlKb0Y1OCjQ9pfGBjIKCgJBVRIEGgAgZg%3D%3D"
    po_token = "Mngj2qbZztw9uSPmE8D-z5UF-AUt9seQAFeq3t8Wm7gV0qbOQOBkmAHxg7Yiy9zTpYCWvNMQE5ZWfJx0_9kIHMPmmxsd7dBdfwHnGKu3VSrj8LKTFCV8XDaKwPRI-af5-XI4cNTq9t7p0CxKkSSs_Wk9By3yJEEexes="
    
    # Create input string with the tokens
    input_data = f"{visitor_data}\n{po_token}\n"
    
    # Redirect stdin to provide the tokens automatically
    original_stdin = sys.stdin
    sys.stdin = StringIO(input_data)
    
    try:
        test_download_with_tokens()
    finally:
        sys.stdin = original_stdin
