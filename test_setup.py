#!/usr/bin/env python3
"""Simple test script to verify the setup works."""

import sys
import os
from pathlib import Path

def test_imports():
    """Test that all modules can be imported."""
    try:
        # Add the app directory to the path
        sys.path.insert(0, str(Path(__file__).parent))
        
        # Test imports
        from app.config import settings
        from app.models import DownloadRequest, JobStatus
        from app.utils import validate_url, generate_job_id
        from app.downloader import DownloadManager
        from app.cleaner import FileCleaner
        
        print("✅ All modules imported successfully")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def test_basic_functionality():
    """Test basic functionality without external dependencies."""
    try:
        from app.utils import validate_url, generate_job_id, sanitize_filename
        
        # Test URL validation
        assert validate_url("https://www.youtube.com/watch?v=test") == True
        assert validate_url("https://example.com/video") == False
        
        # Test job ID generation
        job_id = generate_job_id()
        assert job_id.startswith("job_")
        
        # Test filename sanitization
        safe_name = sanitize_filename('file<>:"/\\|?*.mp4')
        assert '<' not in safe_name
        
        print("✅ Basic functionality tests passed")
        return True
    except Exception as e:
        print(f"❌ Functionality test error: {e}")
        return False

def test_config():
    """Test configuration loading."""
    try:
        from app.config import settings
        
        # Test that settings have expected attributes
        assert hasattr(settings, 'download_dir')
        assert hasattr(settings, 'max_duration_minutes')
        assert hasattr(settings, 'max_file_size_bytes')
        
        print("✅ Configuration loaded successfully")
        return True
    except Exception as e:
        print(f"❌ Configuration test error: {e}")
        return False

def main():
    """Run all tests."""
    print("Testing Media Downloader Service Setup...")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_basic_functionality,
        test_config
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed! The setup is working correctly.")
        return 0
    else:
        print("❌ Some tests failed. Check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
