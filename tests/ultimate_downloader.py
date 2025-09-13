#!/usr/bin/env python3
"""
Ultimate YouTube downloader with multiple fallback strategies.
"""

import sys
import os
import json
import subprocess
import time
import random
from pathlib import Path
from pytubefix import YouTube

def try_ytdlp_download(url, output_dir):
    """Try downloading with yt-dlp as fallback."""
    try:
        print("🔄 Trying yt-dlp as fallback...")
        
        # Create a unique filename
        timestamp = int(time.time())
        output_template = str(output_dir / f"%(title)s_{timestamp}.%(ext)s")
        
        # Try different yt-dlp strategies
        strategies = [
            # Strategy 1: Basic download
            [
                'yt-dlp',
                '--restrict-filenames',
                '--no-playlist',
                '-o', output_template,
                url
            ],
            # Strategy 2: With user agent
            [
                'yt-dlp',
                '--restrict-filenames',
                '--no-playlist',
                '--user-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                '-o', output_template,
                url
            ],
            # Strategy 3: With cookies and referer
            [
                'yt-dlp',
                '--restrict-filenames',
                '--no-playlist',
                '--user-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                '--referer', 'https://www.youtube.com/',
                '-o', output_template,
                url
            ]
        ]
        
        for i, strategy in enumerate(strategies, 1):
            print(f"  Trying yt-dlp strategy {i}...")
            try:
                result = subprocess.run(strategy, capture_output=True, text=True, timeout=120)
                
                if result.returncode == 0:
                    print("  ✅ yt-dlp download successful!")
                    # Find the downloaded file
                    for file in output_dir.glob("*"):
                        if str(timestamp) in file.name:
                            print(f"  📁 Downloaded: {file}")
                            return True
                else:
                    print(f"  ❌ yt-dlp strategy {i} failed: {result.stderr[:100]}...")
                    
            except subprocess.TimeoutExpired:
                print(f"  ⏰ yt-dlp strategy {i} timed out")
            except Exception as e:
                print(f"  ❌ yt-dlp strategy {i} error: {e}")
        
        return False
        
    except Exception as e:
        print(f"❌ yt-dlp fallback failed: {e}")
        return False

def try_pytubefix_download(url, output_dir):
    """Try downloading with pytubefix using multiple strategies."""
    
    # Token cache
    token_cache = {'visitor_data': None, 'po_token': None, 'expires_at': 0}
    
    def get_tokens():
        current_time = time.time()
        if (token_cache['visitor_data'] and token_cache['po_token'] and 
            current_time < token_cache['expires_at']):
            return token_cache['visitor_data'], token_cache['po_token']
        
        print("  Generating fresh tokens...")
        try:
            result = subprocess.run(['youtube-po-token-generator'], 
                                  capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                token_data = json.loads(result.stdout.strip())
                token_cache.update({
                    'visitor_data': token_data['visitorData'],
                    'po_token': token_data['poToken'],
                    'expires_at': current_time + 1800  # 30 minutes
                })
                return token_cache['visitor_data'], token_cache['po_token']
        except Exception as e:
            print(f"  Token generation failed: {e}")
        return None, None
    
    strategies = [
        {"name": "WEB with PoToken", "client": "WEB", "use_po_token": True},
        {"name": "WEB without PoToken", "client": "WEB", "use_po_token": False},
        {"name": "ANDROID", "client": "ANDROID", "use_po_token": False},
        {"name": "IOS", "client": "IOS", "use_po_token": False},
    ]
    
    for strategy in strategies:
        print(f"🎯 Trying pytubefix: {strategy['name']}")
        
        try:
            if strategy['use_po_token']:
                visitor_data, po_token = get_tokens()
                if not visitor_data or not po_token:
                    print("  ❌ Could not get tokens")
                    continue
                
                def po_token_verifier():
                    return visitor_data, po_token
                
                yt = YouTube(url, strategy['client'], use_po_token=True, 
                            po_token_verifier=po_token_verifier)
            else:
                yt = YouTube(url, strategy['client'])
            
            print(f"  ✅ Success! Title: {yt.title}")
            
            # Ask what to download
            print("\nWhat would you like to download?")
            print("1. Video only")
            print("2. Audio only") 
            print("3. Both video and audio")
            
            while True:
                choice = input("Enter your choice (1-3): ").strip()
                if choice in ['1', '2', '3']:
                    break
                print("Please enter 1, 2, or 3")
            
            success = False
            
            # Download video
            if choice in ['1', '3']:
                print("\n📹 Downloading video...")
                video_stream = yt.streams.filter(progressive=True, file_extension='mp4').order_by('resolution').desc().first()
                if video_stream:
                    video_path = output_dir / f"{yt.title}.mp4"
                    video_stream.download(output_path=str(output_dir), filename=f"{yt.title}.mp4")
                    print(f"✅ Video downloaded: {video_path}")
                    success = True
                else:
                    print("❌ No video stream available")
            
            # Download audio
            if choice in ['2', '3']:
                print("\n🎵 Downloading audio...")
                audio_stream = yt.streams.filter(only_audio=True).first()
                if audio_stream:
                    audio_path = output_dir / f"{yt.title}.m4a"
                    audio_stream.download(output_path=str(output_dir), filename=f"{yt.title}.m4a")
                    print(f"✅ Audio downloaded: {audio_path}")
                    success = True
                else:
                    print("❌ No audio stream available")
            
            if success:
                return True
                
        except Exception as e:
            print(f"  ❌ Failed: {str(e)[:100]}...")
            continue
    
    return False

def main():
    """Main function."""
    print("🎬 Ultimate YouTube Downloader")
    print("=" * 50)
    print("Tries multiple strategies to download YouTube videos.")
    print("Type 'quit' to exit.")
    print("=" * 50)
    
    # Create output directory
    output_dir = Path("downloads")
    output_dir.mkdir(exist_ok=True)
    print(f"📁 Downloads will be saved to: {output_dir.absolute()}")
    
    while True:
        print("\n" + "="*50)
        url = input("Enter YouTube URL (or 'quit' to exit): ").strip()
        
        if url.lower() in ['quit', 'exit', 'q', '']:
            print("👋 Goodbye!")
            break
        
        if not url.startswith(('https://www.youtube.com/', 'https://youtube.com/', 'https://youtu.be/')):
            print("❌ Please enter a valid YouTube URL")
            continue
        
        print(f"\n🎬 Processing: {url}")
        print("-" * 50)
        
        # Try pytubefix first
        success = try_pytubefix_download(url, output_dir)
        
        if not success:
            print("\n🔄 pytubefix failed, trying yt-dlp...")
            success = try_ytdlp_download(url, output_dir)
        
        if success:
            print("🎉 Download completed successfully!")
        else:
            print("❌ All strategies failed.")
            print("💡 This URL might be heavily protected or unavailable.")
        
        print(f"📁 Files saved to: {output_dir.absolute()}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
