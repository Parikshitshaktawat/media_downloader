# Media Downloader Service

A safe, local-only media download service that accepts YouTube and Instagram URLs and returns audio/video files with automatic cleanup after 24 hours.

## Features

- **YouTube Priority**: Full support for YouTube videos and audio
- **Instagram Reels**: Best-effort support for Instagram Reels
- **Local Storage Only**: Files stored locally in configurable directory
- **Automatic Cleanup**: Files automatically deleted after 24 hours
- **Resource Limits**: Configurable duration and file size limits
- **Concurrency Control**: Limits concurrent downloads to prevent resource exhaustion
- **Atomic Operations**: Safe file operations with atomic writes
- **Health Monitoring**: Built-in health checks and monitoring endpoints
- **Docker Ready**: Complete containerization with docker-compose

## Quick Start

### Using Docker Compose (Recommended)

1. **Clone and start the service:**
   ```bash
   git clone <repository-url>
   cd media-downloader
   docker-compose up -d
   ```

2. **The service will be available at:**
   - API: http://localhost:8080
   - Documentation: http://localhost:8080/docs

### Manual Installation

1. **Install system dependencies:**
   ```bash
   # Ubuntu/Debian
   sudo apt-get update
   sudo apt-get install python3 python3-pip ffmpeg

   # Install yt-dlp
   pip install yt-dlp
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment:**
   ```bash
   cp env.example .env
   # Edit .env with your preferred settings
   ```

4. **Run the service:**
   ```bash
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8080
   ```

## Usage Examples

### 1. Download a YouTube Video

```bash
# Create download job
curl -X POST "http://localhost:8080/download" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "format": "mp4",
    "max_quality": "720p"
  }'

# Response:
{
  "job_id": "job_1704067200000_1234",
  "status": "pending",
  "message": "Download job created successfully",
  "created_at": "2024-01-01T12:00:00Z"
}
```

### 2. Check Job Status

```bash
curl "http://localhost:8080/status/job_1704067200000_1234"

# Response:
{
  "job_id": "job_1704067200000_1234",
  "status": "completed",
  "progress": 1.0,
  "message": "Download completed successfully",
  "created_at": "2024-01-01T12:00:00Z",
  "updated_at": "2024-01-01T12:05:00Z",
  "file_path": "/tmp/ydl/job_1704067200000_1234.mp4",
  "file_size": 15728640,
  "duration": 212.5,
  "error": null
}
```

### 3. Download the File

```bash
curl -O "http://localhost:8080/download/job_1704067200000_1234"
```

### 4. Extract Audio Only

```bash
curl -X POST "http://localhost:8080/download" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "audio_only": true
  }'
```

### 5. Download Instagram Reel

```bash
curl -X POST "http://localhost:8080/download" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.instagram.com/reel/ABC123/",
    "format": "mp4"
  }'
```

## API Endpoints

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/download` | Create a new download job |
| `GET` | `/status/{job_id}` | Get job status |
| `GET` | `/download/{job_id}` | Download completed file |
| `DELETE` | `/job/{job_id}` | Cancel a running job |

### Management Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/cleanup/stats` | Get cleanup statistics |
| `POST` | `/cleanup/now` | Trigger manual cleanup |
| `GET` | `/files` | List all files in download directory |

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_HOST` | `0.0.0.0` | Host to bind the service |
| `APP_PORT` | `8000` | Port to bind the service |
| `DOWNLOAD_DIR` | `/tmp/ydl` | Directory for downloaded files |
| `MAX_DURATION_MINUTES` | `30` | Maximum media duration in minutes |
| `MAX_FILE_SIZE_BYTES` | `524288000` | Maximum file size (500MB) |
| `SYNC_TIMEOUT_SECONDS` | `30` | Timeout for sync operations |
| `JOB_TIMEOUT_SECONDS` | `900` | Timeout for download jobs (15 min) |
| `MAX_CONCURRENT_DOWNLOADS` | `3` | Maximum concurrent downloads |
| `MIN_DISK_SPACE_BYTES` | `1073741824` | Minimum free disk space (1GB) |
| `CLEANER_INTERVAL_HOURS` | `1` | Cleanup interval in hours |
| `FILE_RETENTION_HOURS` | `24` | File retention period in hours |
| `LOG_LEVEL` | `INFO` | Logging level |

### Request Parameters

#### Download Request
```json
{
  "url": "string (required)",
  "format": "mp3|mp4|auto (default: auto)",
  "audio_only": "boolean (default: false)",
  "max_quality": "string (default: 720p)"
}
```

## File Storage

- **Location**: Files are stored in the configured `DOWNLOAD_DIR`
- **Naming**: Files use job IDs for unique naming
- **Atomic Writes**: Downloads use temporary files and atomic moves
- **Automatic Cleanup**: Files are automatically deleted after 24 hours
- **Manual Cleanup**: Use `/cleanup/now` endpoint for immediate cleanup

## Security Features

- **Local Storage Only**: No external object storage
- **Input Validation**: URL validation and sanitization
- **Resource Limits**: Duration and file size limits
- **Concurrency Control**: Prevents resource exhaustion
- **Safe Subprocess**: External commands run with timeouts
- **Non-root Container**: Docker container runs as non-root user

## Monitoring

### Health Check
```bash
curl http://localhost:8080/health
```

### Cleanup Statistics
```bash
curl http://localhost:8080/cleanup/stats
```

### File Listing
```bash
curl http://localhost:8080/files
```

## Development

### Running Tests
```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-mock

# Run tests
pytest tests/

# Run with coverage
pytest --cov=app tests/
```

### Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run in development mode
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

## Production Deployment

### Using Docker Compose with Nginx
```bash
# Start with nginx reverse proxy
docker-compose --profile production up -d
```

### Setting up Custom Domain (download.ideaorbit.biz)

1. **Start the media downloader service:**
   ```bash
   docker-compose up -d
   ```

2. **Set up nginx configuration:**
   ```bash
   sudo ./setup-nginx.sh
   ```

3. **Set up SSL certificate:**
   ```bash
   sudo certbot --nginx -d download.ideaorbit.biz
   ```

4. **Test the service:**
   ```bash
   curl https://download.ideaorbit.biz/health
   ```

### Environment Configuration
1. Copy `env.example` to `.env`
2. Update configuration for production:
   - Set appropriate `DOWNLOAD_DIR`
   - Configure `MAX_CONCURRENT_DOWNLOADS`
   - Set `LOG_LEVEL` to `WARNING` or `ERROR`
   - Configure proper `APP_HOST` and `APP_PORT`

### Security Considerations
- Configure firewall rules
- Use HTTPS in production
- Set up proper logging and monitoring
- Regular security updates
- Monitor disk usage and cleanup

## Troubleshooting

### Common Issues

1. **Download Fails**
   - Check if URL is supported (YouTube/Instagram)
   - Verify media duration and size limits
   - Check available disk space

2. **Service Won't Start**
   - Ensure `ffmpeg` and `yt-dlp` are installed
   - Check port availability
   - Verify download directory permissions

3. **Files Not Cleaning Up**
   - Check cleaner service status: `/cleanup/stats`
   - Manually trigger cleanup: `POST /cleanup/now`
   - Verify file retention settings

### Logs
```bash
# Docker logs
docker-compose logs -f media-downloader

# Manual installation logs
# Logs are written to stdout/stderr
```

## License

This project is licensed under the MIT License.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the API documentation at `/docs`
3. Check the health endpoint for service status
4. Open an issue on the repository
