# Media Downloader Service - Architecture Plan

## Overview
A safe, local-only media download service that accepts YouTube/Instagram URLs and returns audio/video files with automatic cleanup after 24 hours.

## Architecture Components

### 1. Core Service (FastAPI)
- **File**: `app/main.py`
- **Purpose**: HTTP API endpoints for download requests
- **Endpoints**:
  - `POST /download` - Submit download job
  - `GET /status/{job_id}` - Check job status
  - `GET /download/{job_id}` - Download completed file
  - `GET /health` - Health check

### 2. Download Worker
- **File**: `app/downloader.py`
- **Purpose**: Handle yt-dlp downloads with atomic writes
- **Features**:
  - Atomic file operations (temp → final)
  - Duration/size validation
  - Resource checks (disk space)
  - Timeout handling
  - Error recovery

### 3. Background Cleaner
- **File**: `app/cleaner.py`
- **Purpose**: Remove files older than 24 hours
- **Implementation**: Periodic task (every hour) using APScheduler

### 4. Configuration Management
- **File**: `app/config.py`
- **Purpose**: Centralized config with environment variables
- **Settings**: Download dir, limits, timeouts, concurrency

### 5. Models & Validation
- **File**: `app/models.py`
- **Purpose**: Pydantic models for requests/responses
- **Types**: DownloadRequest, JobStatus, ErrorResponse

### 6. Utilities
- **File**: `app/utils.py`
- **Purpose**: Helper functions for validation, file operations
- **Functions**: URL validation, disk space checks, file operations

## Project Structure
```
media-downloader/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app
│   ├── config.py        # Configuration
│   ├── models.py        # Pydantic models
│   ├── downloader.py    # Download worker
│   ├── cleaner.py       # Background cleaner
│   └── utils.py         # Utilities
├── tests/
│   ├── __init__.py
│   ├── test_downloader.py
│   ├── test_cleaner.py
│   └── test_api.py
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Implementation Tasks

### Phase 1: Core Infrastructure
1. Set up project structure and dependencies
2. Implement configuration management
3. Create Pydantic models for API
4. Build basic FastAPI app structure

### Phase 2: Download Engine
1. Implement yt-dlp integration with atomic writes
2. Add duration/size validation
3. Implement resource safeguards (disk space, concurrency)
4. Add timeout handling and error recovery

### Phase 3: Background Services
1. Implement file cleaner with APScheduler
2. Add periodic cleanup task
3. Ensure proper cleanup on service shutdown

### Phase 4: Testing & Validation
1. Unit tests for downloader logic
2. Integration tests for API endpoints
3. Tests for cleaner functionality
4. Resource limit enforcement tests

### Phase 5: Containerization & Documentation
1. Create Dockerfile with proper dependencies
2. Set up docker-compose for easy local development
3. Write comprehensive README with usage examples
4. Add health checks and monitoring

## Security & Safety Features
- No external object storage (local only)
- Atomic file operations prevent corruption
- Resource limits prevent runaway downloads
- Automatic cleanup prevents disk exhaustion
- Input validation and sanitization
- Safe subprocess execution with timeouts

## Operational Considerations
- Configurable download directory
- Structured logging for monitoring
- Health check endpoints
- Graceful shutdown handling
- Error recovery and cleanup
- Resource monitoring and limits
