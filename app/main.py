"""Main FastAPI application for the media downloader service."""

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .models import (
    DownloadRequest, JobResponse, JobStatusResponse, ErrorResponse, HealthResponse
)
from .downloader import download_manager
from .cleaner import file_cleaner
from .utils import get_available_disk_space

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Track service start time
service_start_time = time.time()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events."""
    # Startup
    logger.info("Starting media downloader service...")
    
    # Start the file cleaner
    await file_cleaner.start()
    
    logger.info(f"Service started on {settings.app_host}:{settings.app_port}")
    logger.info(f"Download directory: {settings.download_dir}")
    logger.info(f"Max concurrent downloads: {settings.max_concurrent_downloads}")
    logger.info(f"File retention: {settings.file_retention_hours} hours")
    
    yield
    
    # Shutdown
    logger.info("Shutting down media downloader service...")
    await file_cleaner.stop()
    logger.info("Service shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Media Downloader Service",
    description="A safe service for downloading YouTube and Instagram media with automatic cleanup",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    try:
        # Get disk usage
        download_dir = Path(settings.download_dir)
        if download_dir.exists():
            import shutil
            total, used, free = shutil.disk_usage(download_dir)
            disk_usage = {
                "total_bytes": total,
                "free_bytes": free,
                "used_bytes": used
            }
        else:
            disk_usage = {"total_bytes": 0, "free_bytes": 0, "used_bytes": 0}
        
        # Count active jobs
        active_jobs = sum(
            1 for job in download_manager.jobs.values()
            if job.status.value in ["pending", "downloading"]
        )
        
        return HealthResponse(
            status="healthy",
            version="1.0.0",
            uptime=time.time() - service_start_time,
            active_jobs=active_jobs,
            disk_usage=disk_usage
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Health check failed: {e}"
        )


@app.post("/download", response_model=JobResponse)
async def create_download_job(request: DownloadRequest):
    """Create a new download job."""
    try:
        logger.info(f"Creating download job for URL: {request.url}")
        
        job_id, error = await download_manager.create_job(request)
        
        if error:
            logger.warning(f"Failed to create job: {error}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error
            )
        
        job = await download_manager.get_job_status(job_id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create job"
            )
        
        logger.info(f"Created download job: {job_id}")
        return JobResponse(**job.to_dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error creating download job: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {e}"
        )


@app.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get the status of a download job."""
    try:
        job = await download_manager.get_job_status(job_id)
        
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job {job_id} not found"
            )
        
        return JobStatusResponse(**job.to_dict())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job status for {job_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {e}"
        )


@app.get("/download/{job_id}")
async def download_file(job_id: str):
    """Download the completed file."""
    try:
        job = await download_manager.get_job_status(job_id)
        
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job {job_id} not found"
            )
        
        if job.status.value != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Job {job_id} is not completed (status: {job.status.value})"
            )
        
        if not job.file_path or not Path(job.file_path).exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Downloaded file not found"
            )
        
        # Determine media type for proper headers
        file_path = Path(job.file_path)
        media_type = "video/mp4" if file_path.suffix.lower() == ".mp4" else "audio/mpeg"
        
        return FileResponse(
            path=str(file_path),
            media_type=media_type,
            filename=file_path.name,
            headers={
                "Content-Disposition": f"attachment; filename={file_path.name}",
                "X-File-Size": str(job.file_size) if job.file_size else "0",
                "X-Duration": str(job.duration) if job.duration else "0"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading file for job {job_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {e}"
        )


@app.delete("/job/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a running download job."""
    try:
        success = await download_manager.cancel_job(job_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job {job_id} not found or cannot be cancelled"
            )
        
        return {"message": f"Job {job_id} cancelled successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling job {job_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {e}"
        )


@app.get("/cleanup/stats")
async def get_cleanup_stats():
    """Get file cleaner statistics."""
    try:
        return file_cleaner.get_stats()
    except Exception as e:
        logger.error(f"Error getting cleanup stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {e}"
        )


@app.post("/cleanup/now")
async def trigger_cleanup():
    """Manually trigger file cleanup."""
    try:
        result = await file_cleaner.cleanup_now()
        return result
    except Exception as e:
        logger.error(f"Error triggering cleanup: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {e}"
        )


@app.get("/files")
async def list_files():
    """List all files in the download directory."""
    try:
        stats = await file_cleaner.get_download_dir_stats()
        return stats
    except Exception as e:
        logger.error(f"Error listing files: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {e}"
        )


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=False,
        log_level=settings.log_level.lower()
    )
