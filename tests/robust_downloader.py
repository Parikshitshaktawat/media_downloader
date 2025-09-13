#!/usr/bin/env python3
"""
Robust YouTube downloader with multiple strategies to bypass bot detection.
"""

import sys
import os
import json
import subprocess
import time
import random
from pathlib import Path
from pytubefix import YouTube

# Global token cache
_token_cache = {
    'visitor_data': None,
    'po_token': None,
    'expires_at': 0,
    'created_at': 0
}

# Token cache duration (in seconds)
TOKEN_CACHE_DURATION = 1800  # 30 minutes (shorter for more frequent refresh)

# Different user agents to rotate
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0'
]

def generate_fresh_tokens():
    """Generate fresh visitorData and PoToken using youtube-po-token-generator."""
    try:
        print("🔄 Generating fresh tokens...")
        result = subprocess.run(['youtube-po-token-generator'], 
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            token_data = json.loads(result.stdout.strip())
            visitor_data = token_data['visitorData']
            po_token = token_data['poToken']
            
            # Cache the tokens
            current_time = time.time()
            _token_cache.update({
                'visitor_data': visitor_data,
                'po_token': po_token,
                'expires_at': current_time + TOKEN_CACHE_DURATION,
                'created_at': current_time
            })
            
            print("✅ Fresh tokens generated and cached successfully")
            print(f"   Tokens will expire at: {time.ctime(_token_cache['expires_at'])}")
            return visitor_data, po_token
        else:
            print(f"❌ Token generation failed: {result.stderr}")
            return None, None
    except Exception as e:
        print(f"❌ Error generating tokens: {e}")
        return None, None

def get_cached_tokens():
    """Get cached tokens if they're still valid, otherwise generate new ones."""
    current_time = time.time()
    
    # Check if we have valid cached tokens
    if (_token_cache['visitor_data'] and 
        _token_cache['po_token'] and 
        current_time < _token_cache['expires_at']):
        
        remaining_time = _token_cache['expires_at'] - current_time
        print(f"♻️ Using cached tokens (expires in {remaining_time/60:.1f} minutes)")
        return _token_cache['visitor_data'], _token_cache['po_token']
    
    # Tokens expired or don't exist, generate new ones
    print("⏰ Tokens expired or not found, generating new ones...")
    return generate_fresh_tokens()

def create_po_token_verifier():
    """Create a po_token_verifier function that uses cached tokens."""
    def po_token_verifier():
        return get_cached_tokens()
    return po_token_verifier

def try_download_with_strategies(url, output_dir, max_retries=3):
    """Try multiple strategies to download the video."""
    
    strategies = [
        {"name": "WEB client with PoToken", "client": "WEB", "use_po_token": True},
        {"name": "WEB client without PoToken", "client": "WEB", "use_po_token": False},
        {"name": "ANDROID client", "client": "ANDROID", "use_po_token": False},
        {"name": "IOS client", "client": "IOS", "use_po_token": False},
    ]
    
    for strategy in strategies:
        print(f"\n🎯 Trying strategy: {strategy['name']}")
        
        for attempt in range(max_retries):
            try:
                # Add random delay between attempts
                if attempt > 0:
                    delay = random.uniform(2, 5)
                    print(f"⏳ Waiting {delay:.1f} seconds before retry...")
                    time.sleep(delay)
                
                print(f"Creating YouTube object (attempt {attempt + 1})...")
                
                # Create YouTube object with current strategy
                if strategy['use_po_token']:
                    yt = YouTube(url, strategy['client'], use_po_token=True, 
                                po_token_verifier=create_po_token_verifier())
                else:
                    yt = YouTube(url, strategy['client'])
                
                print(f"✅ Success! Title: {yt.title}")
                print(f"Duration: {yt.length} seconds")
                
                # Ask user what to download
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
                else:
                    print("❌ No streams available for download")
                    return False
                
            except Exception as e:
                error_msg = str(e)
                print(f"❌ Error (attempt {attempt + 1}): {error_msg}")
                
                # Check if it's a token expiration error
                if "bot" in error_msg.lower() or "token" in error_msg.lower():
                    if attempt < max_retries - 1:
                        print("🔄 Token might be expired, clearing cache and retrying...")
                        # Clear the cache to force new token generation
                        _token_cache.update({
                            'visitor_data': None,
                            'po_token': None,
                            'expires_at': 0,
                            'created_at': 0
                        })
                        continue
                else:
                    # Non-token related error, try next strategy
                    break
        
        print(f"❌ Strategy '{strategy['name']}' failed")
    
    return False  # All strategies failed

def main():
    """Main interactive loop."""
    print("🎬 Robust YouTube Downloader with Multiple Strategies")
    print("=" * 70)
    print("This tool tries multiple strategies to bypass YouTube's bot detection.")
    print("Tokens are cached for 30 minutes to improve efficiency.")
    print("Type 'quit', 'exit', or 'q' to stop.")
    print("=" * 70)
    
    # Create output directory
    output_dir = Path("downloads")
    output_dir.mkdir(exist_ok=True)
    print(f"📁 Downloads will be saved to: {output_dir.absolute()}")
    
    while True:
        print("\n" + "="*70)
        url = input("Enter YouTube URL (or 'quit' to exit): ").strip()
        
        # Check for exit commands
        if url.lower() in ['quit', 'exit', 'q', '']:
            print("👋 Goodbye!")
            break
        
        # Validate URL
        if not url.startswith(('https://www.youtube.com/', 'https://youtube.com/', 'https://youtu.be/')):
            print("❌ Please enter a valid YouTube URL")
            continue
        
        print(f"\n🎬 Processing: {url}")
        print("-" * 50)
        
        success = try_download_with_strategies(url, output_dir)
        
        if success:
            print("🎉 Download completed successfully!")
        else:
            print("❌ All strategies failed. This URL might be heavily protected.")
            print("💡 Try a different URL or wait a few minutes before retrying.")
        
        print(f"📁 Files saved to: {output_dir.absolute()}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
