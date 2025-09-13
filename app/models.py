"""Pydantic models for API requests and responses."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, HttpUrl, Field


class JobStatus(str, Enum):
    """Status of a download job."""
    PENDING = "pending"
    DOWNLOADING = "downloading"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DownloadFormat(str, Enum):
    """Supported download formats."""
    MP3 = "mp3"
    MP4 = "mp4"
    AUTO = "auto"  # Let yt-dlp choose the best format


class DownloadRequest(BaseModel):
    """Request model for downloading media."""
    url: HttpUrl = Field(..., description="URL of the media to download")
    format: DownloadFormat = Field(default=DownloadFormat.AUTO, description="Output format")
    audio_only: bool = Field(default=False, description="Extract audio only")
    max_quality: Optional[str] = Field(default="720p", description="Maximum video quality (e.g., '720p', '480p')")
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "format": "mp4",
                "audio_only": False,
                "max_quality": "720p"
            }
        }


class JobResponse(BaseModel):
    """Response model for job creation."""
    job_id: str = Field(..., description="Unique job identifier")
    status: JobStatus = Field(..., description="Current job status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="Job creation timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "abc123def456",
                "status": "pending",
                "message": "Download job created successfully",
                "created_at": "2024-01-01T12:00:00Z"
            }
        }


class JobStatusResponse(BaseModel):
    """Response model for job status check."""
    job_id: str = Field(..., description="Unique job identifier")
    status: JobStatus = Field(..., description="Current job status")
    progress: Optional[float] = Field(None, description="Download progress (0.0 to 1.0)")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="Job creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    file_path: Optional[str] = Field(None, description="Path to downloaded file (when completed)")
    file_size: Optional[int] = Field(None, description="Size of downloaded file in bytes")
    duration: Optional[float] = Field(None, description="Media duration in seconds")
    error: Optional[str] = Field(None, description="Error message (if failed)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "abc123def456",
                "status": "completed",
                "progress": 1.0,
                "message": "Download completed successfully",
                "created_at": "2024-01-01T12:00:00Z",
                "updated_at": "2024-01-01T12:05:00Z",
                "file_path": "/tmp/ydl/abc123def456.mp4",
                "file_size": 15728640,
                "duration": 212.5,
                "error": None
            }
        }


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    job_id: Optional[str] = Field(None, description="Job ID if applicable")
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "Invalid URL",
                "detail": "The provided URL is not supported",
                "job_id": None
            }
        }


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="Service version")
    uptime: float = Field(..., description="Service uptime in seconds")
    active_jobs: int = Field(..., description="Number of active download jobs")
    disk_usage: dict = Field(..., description="Disk usage information")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "uptime": 3600.5,
                "active_jobs": 2,
                "disk_usage": {
                    "total_bytes": 1073741824,
                    "free_bytes": 536870912,
                    "used_bytes": 536870912
                }
            }
        }
