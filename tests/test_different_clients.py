#!/usr/bin/env python3
"""
Test different pytubefix clients to see which ones work.
"""

import sys
from pytubefix import YouTube

def test_different_clients(url):
    """Test different clients with the same URL."""
    
    clients = [
        {"name": "WEB", "client": "WEB", "use_po_token": False},
        {"name": "WEB with PoToken", "client": "WEB", "use_po_token": True},
        {"name": "ANDROID", "client": "ANDROID", "use_po_token": False},
        {"name": "IOS", "client": "IOS", "use_po_token": False},
        {"name": "WEB_EMBEDDED", "client": "WEB_EMBEDDED", "use_po_token": False},
    ]
    
    print(f"🧪 Testing different clients with URL: {url}")
    print("=" * 60)
    
    for client_info in clients:
        print(f"\n🎯 Testing {client_info['name']}...")
        
        try:
            if client_info['use_po_token']:
                # For PoToken, we need to generate tokens
                import subprocess
                import json
                
                print("  Generating tokens...")
                result = subprocess.run(['youtube-po-token-generator'], 
                                      capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    token_data = json.loads(result.stdout.strip())
                    visitor_data = token_data['visitorData']
                    po_token = token_data['poToken']
                    
                    def po_token_verifier():
                        return visitor_data, po_token
                    
                    yt = YouTube(url, client_info['client'], use_po_token=True, 
                                po_token_verifier=po_token_verifier)
                else:
                    print(f"  ❌ Token generation failed: {result.stderr}")
                    continue
            else:
                yt = YouTube(url, client_info['client'])
            
            print(f"  ✅ Success! Title: {yt.title}")
            print(f"  Duration: {yt.length} seconds")
            
            # Test if we can get streams
            streams = yt.streams.filter(progressive=True)
            if streams:
                print(f"  📹 Available video streams: {len(streams)}")
            else:
                print("  ⚠️ No progressive streams available")
            
            audio_streams = yt.streams.filter(only_audio=True)
            if audio_streams:
                print(f"  🎵 Available audio streams: {len(audio_streams)}")
            else:
                print("  ⚠️ No audio streams available")
                
            return client_info['name']  # Return the working client
            
        except Exception as e:
            print(f"  ❌ Failed: {str(e)[:100]}...")
            continue
    
    return None

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 test_different_clients.py <youtube_url>")
        sys.exit(1)
    
    url = sys.argv[1]
    working_client = test_different_clients(url)
    
    if working_client:
        print(f"\n🎉 Found working client: {working_client}")
    else:
        print(f"\n❌ No working client found for this URL")
