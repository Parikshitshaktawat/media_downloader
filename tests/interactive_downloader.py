#!/usr/bin/env python3
"""
Interactive YouTube downloader with token caching.
Continuously asks for URLs and downloads them.
"""

import sys
import os
import json
import subprocess
import time
from pathlib import Path
from pytubefix import YouTube

# Global token cache
_token_cache = {
    'visitor_data': None,
    'po_token': None,
    'expires_at': 0,
    'created_at': 0
}

# Token cache duration (in seconds) - YouTube tokens typically last 1-2 hours
TOKEN_CACHE_DURATION = 3600  # 1 hour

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

def download_with_token_retry(url, output_dir, max_retries=2):
    """Download with automatic token retry on expiration."""
    for attempt in range(max_retries):
        try:
            print(f"Creating YouTube object (attempt {attempt + 1})...")
            yt = YouTube(url, 'WEB', use_po_token=True, 
                        po_token_verifier=create_po_token_verifier())
            
            print(f"Title: {yt.title}")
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
                # Non-token related error, don't retry
                break
    
    return False  # Failed after all retries

def main():
    """Main interactive loop."""
    print("🎬 Interactive YouTube Downloader with Token Caching")
    print("=" * 60)
    print("This tool will continuously ask for YouTube URLs and download them.")
    print("Tokens are cached for 1 hour to improve efficiency.")
    print("Type 'quit', 'exit', or 'q' to stop.")
    print("=" * 60)
    
    # Create output directory
    output_dir = Path("downloads")
    output_dir.mkdir(exist_ok=True)
    print(f"📁 Downloads will be saved to: {output_dir.absolute()}")
    
    while True:
        print("\n" + "="*60)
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
        
        success = download_with_token_retry(url, output_dir)
        
        if success:
            print("🎉 Download completed successfully!")
        else:
            print("❌ Download failed after all retries")
        
        print(f"📁 Files saved to: {output_dir.absolute()}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
