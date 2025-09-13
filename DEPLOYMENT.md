# Media Downloader Service - Deployment Guide

## Quick Start

### Option 1: Automated Deployment (Recommended)
```bash
./deploy.sh
```

### Option 2: Manual Docker Compose
```bash
# Create downloads directory
mkdir -p downloads

# Copy environment configuration
cp env.example .env

# Start the service
docker-compose up -d

# Check status
curl http://localhost:8080/health
```

### Option 3: Manual Installation
```bash
# Install system dependencies
sudo apt-get update
sudo apt-get install python3 python3-pip ffmpeg
pip install yt-dlp

# Install Python dependencies
pip install -r requirements.txt

# Run the service
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8080
```

## Service Endpoints

- **API**: http://localhost:8080
- **Documentation**: http://localhost:8080/docs
- **Health Check**: http://localhost:8080/health

## Example Usage

### Download a YouTube Video
```bash
# Create download job
curl -X POST "http://localhost:8080/download" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "format": "mp4",
    "max_quality": "720p"
  }'

# Check status (replace with actual job_id)
curl "http://localhost:8080/status/job_1704067200000_1234"

# Download the file
curl -O "http://localhost:8080/download/job_1704067200000_1234"
```

### Extract Audio Only
```bash
curl -X POST "http://localhost:8080/download" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "audio_only": true
  }'
```

## Configuration

Edit `.env` file to customize:
- Download directory location
- File size and duration limits
- Concurrent download limits
- Cleanup intervals
- Logging levels

## Monitoring

### Health Check
```bash
curl http://localhost:8080/health
```

### Cleanup Statistics
```bash
curl http://localhost:8080/cleanup/stats
```

### List Files
```bash
curl http://localhost:8080/files
```

## Troubleshooting

### Service Won't Start
```bash
# Check logs
docker-compose logs

# Check if port is in use
netstat -tlnp | grep :8080
```

### Download Fails
- Verify URL is YouTube or Instagram
- Check media duration/size limits
- Ensure sufficient disk space

### Files Not Cleaning Up
```bash
# Check cleaner status
curl http://localhost:8080/cleanup/stats

# Trigger manual cleanup
curl -X POST http://localhost:8080/cleanup/now
```

## Production Deployment

### With Nginx Reverse Proxy
```bash
docker-compose --profile production up -d
```

### Security Considerations
- Configure firewall rules
- Use HTTPS in production
- Set up monitoring and alerting
- Regular security updates

## File Locations

- **Downloads**: `./downloads/` (or configured DOWNLOAD_DIR)
- **Logs**: Docker logs via `docker-compose logs`
- **Configuration**: `.env` file

## Support

- Check the main README.md for detailed documentation
- Review API documentation at `/docs`
- Check health endpoint for service status
