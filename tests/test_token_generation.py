#!/usr/bin/env python3
"""
Test script to verify token generation is working.
"""

import json
import subprocess
from pytubefix import YouTube

def test_token_generation():
    """Test if token generation is working properly."""
    
    print("🧪 Testing Token Generation")
    print("=" * 40)
    
    # Test 1: Generate tokens
    print("1️⃣ Testing token generation...")
    try:
        result = subprocess.run(['youtube-po-token-generator'], 
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            token_data = json.loads(result.stdout.strip())
            visitor_data = token_data['visitorData']
            po_token = token_data['poToken']
            print(f"✅ Tokens generated successfully")
            print(f"   visitorData: {visitor_data[:50]}...")
            print(f"   poToken: {po_token[:50]}...")
        else:
            print(f"❌ Token generation failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Error generating tokens: {e}")
        return False
    
    # Test 2: Try with a simple YouTube URL
    print("\n2️⃣ Testing with a simple YouTube URL...")
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Roll - should be accessible
    
    try:
        print("Creating YouTube object...")
        yt = YouTube(test_url, 'WEB', use_po_token=True)
        print(f"✅ YouTube object created successfully")
        print(f"   Title: {yt.title}")
        print(f"   Duration: {yt.length} seconds")
        return True
    except Exception as e:
        print(f"❌ YouTube object creation failed: {e}")
        return False

if __name__ == "__main__":
    success = test_token_generation()
    if success:
        print("\n🎉 Token generation is working!")
    else:
        print("\n❌ Token generation has issues")
