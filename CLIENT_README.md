# Media Downloader Client Script

This Python script allows you to download audio and video from YouTube videos, YouTube Shorts, and Instagram Reels using the media downloader service.

## Features

- **Multi-platform support**: YouTube, YouTube Shorts, Instagram Reels
- **Format flexibility**: Download both audio (MP3) and video (MP4)
- **Smart file naming**: Automatically generates descriptive filenames
- **Progress tracking**: Real-time download progress monitoring
- **Error handling**: Comprehensive error reporting and recovery
- **Batch processing**: Download from multiple URLs in sequence

## Installation

1. Install the required dependencies:
```bash
pip install -r requirements-client.txt
```

2. Make sure your media downloader service is running at `https://download.ideaorbit.biz`

## Usage

### Basic Usage

Download both audio and video for all configured URLs:
```bash
python3 download_media.py
```

### Advanced Usage

```bash
# Download only audio files
python3 download_media.py --audio-only

# Download only video files  
python3 download_media.py --video-only

# Specify custom output directory
python3 download_media.py --output-dir /path/to/downloads

# Use different service URL
python3 download_media.py --base-url http://localhost:8080
```

### Command Line Options

- `--output-dir, -o`: Output directory for downloaded files (default: `./downloads`)
- `--audio-only, -a`: Download only audio files (MP3)
- `--video-only, -v`: Download only video files (MP4)
- `--base-url`: Base URL of the media downloader service (default: `https://download.ideaorbit.biz`)

## Configured URLs

The script is pre-configured with the following URLs:

1. **YouTube Video**: `https://www.youtube.com/watch?v=zBjJUV-lzHo`
2. **YouTube Shorts**: `https://youtube.com/shorts/-hQHjG59-pg?si=YYY9afkZJNFzeeQU`
3. **Instagram Reel**: `https://www.instagram.com/reel/DOVL9_lCHfp/?igsh=MW41b3g4dGhyaXlybg==`

## Output

### File Naming Convention

Files are automatically named using the following pattern:
- **YouTube**: `youtube_{video_id}.mp4` / `youtube_{video_id}.mp3`
- **YouTube Shorts**: `youtube_shorts_{video_id}.mp4` / `youtube_shorts_{video_id}.mp3`
- **Instagram Reels**: `instagram_reel_{shortcode}.mp4` / `instagram_reel_{shortcode}.mp3`

### Output Structure

```
downloads/
├── youtube_zBjJUV-lzHo.mp4
├── youtube_zBjJUV-lzHo.mp3
├── youtube_shorts_-hQHjG59-pg.mp4
├── youtube_shorts_-hQHjG59-pg.mp3
├── instagram_reel_DOVL9_lCHfp.mp4
├── instagram_reel_DOVL9_lCHfp.mp3
└── download_results.json
```

### Results File

The script generates a `download_results.json` file containing detailed information about each download attempt:

```json
[
  {
    "url": "https://www.youtube.com/watch?v=zBjJUV-lzHo",
    "platform": "YouTube",
    "audio_job_id": "job_1234567890_1234",
    "video_job_id": "job_1234567890_5678",
    "audio_success": true,
    "video_success": true,
    "audio_file": "/path/to/youtube_zBjJUV-lzHo.mp3",
    "video_file": "/path/to/youtube_zBjJUV-lzHo.mp4"
  }
]
```

## Programmatic Usage

You can also use the script programmatically:

```python
import asyncio
from download_media import MediaDownloaderClient, download_media_for_url
from pathlib import Path

async def download_custom_url():
    client = MediaDownloaderClient("https://download.ideaorbit.biz")
    output_dir = Path("./my_downloads")
    
    result = await download_media_for_url(
        client, 
        "https://www.youtube.com/watch?v=example", 
        output_dir, 
        download_both=True
    )
    
    print(f"Download successful: {result['audio_success'] and result['video_success']}")

asyncio.run(download_custom_url())
```

## Error Handling

The script handles various error scenarios:

- **Network errors**: Connection timeouts, DNS resolution failures
- **Service errors**: API errors, job failures
- **File system errors**: Permission issues, disk space problems
- **Platform restrictions**: Bot detection, rate limiting

## Troubleshooting

### Common Issues

1. **"Could not retrieve media information"**
   - The URL might be private, deleted, or restricted
   - Platform may be blocking automated access
   - Try with a different URL

2. **"Service is not healthy"**
   - Check if the media downloader service is running
   - Verify the service URL is correct
   - Check network connectivity

3. **"Download failed"**
   - Platform may require authentication
   - Rate limiting may be in effect
   - File may be too large or duration too long

### Debug Mode

For detailed logging, you can modify the script to enable debug output by adding:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Limitations

- **Platform restrictions**: Some platforms may block automated downloads
- **Authentication required**: Private or age-restricted content may need login
- **Rate limiting**: Too many requests may trigger rate limits
- **File size limits**: Large files may exceed service limits

## Support

For issues or questions:
1. Check the service logs: `docker compose logs media-downloader`
2. Verify service health: `curl https://download.ideaorbit.biz/health`
3. Test with a simple URL first
4. Check the `download_results.json` for detailed error information
