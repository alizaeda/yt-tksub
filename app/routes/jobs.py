"""
Job management API routes.
"""

import json
import uuid
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from redis import Redis
from rq import Queue

from app.config import get_settings
from app.models import (
    JobCreate,
    JobResponse,
    JobProgress,
    JobStatus,
    JobFiles,
    JobFile
)
from app.utils.validators import validate_youtube_url
from app.worker.tasks import process_video_task
from app.services.pipeline import get_pipeline_result
from app.services.subtitle_burner import get_file_size

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def get_redis() -> Redis:
    """Get Redis connection."""
    settings = get_settings()
    return Redis.from_url(settings.redis_url)


def get_queue() -> Queue:
    """Get RQ queue."""
    settings = get_settings()
    redis = get_redis()
    return Queue(connection=redis, default_timeout=settings.job_timeout)


@router.post("", response_model=JobResponse)
async def create_job(job_data: JobCreate):
    """
    Create a new video processing job.
    
    Submits a YouTube URL for processing. The system will:
    1. Download the video
    2. Transcribe Turkish audio
    3. Translate to Arabic subtitles
    4. Burn subtitles into the video
    
    Returns a job ID to track progress.
    """
    # Validate URL
    is_valid, error = validate_youtube_url(job_data.url)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)
    
    # Generate job ID
    job_id = str(uuid.uuid4())[:8]
    
    # Create initial job state
    job_state = {
        'id': job_id,
        'url': job_data.url,
        'target_language': job_data.target_language,
        'translation_provider': job_data.translation_provider,
        'status': JobStatus.PENDING.value,
        'progress': {
            'stage': JobStatus.PENDING.value,
            'percentage': 0,
            'message': 'Job queued, waiting to start...'
        },
        'video_title': None,
        'created_at': datetime.utcnow().isoformat(),
        'completed_at': None,
        'error': None,
    }
    
    # Store in Redis
    redis = get_redis()
    redis.set(f"job:{job_id}", json.dumps(job_state))
    
    # Queue the processing task
    queue = get_queue()
    queue.enqueue(
        process_video_task,
        args=(job_id, job_data.url, job_data.target_language, job_data.translation_provider),
        job_id=f"job-{job_id}"  # RQ's job_id for tracking
    )
    
    logger.info(f"Created job {job_id} for URL: {job_data.url}")
    
    return JobResponse(
        id=job_id,
        url=job_data.url,
        target_language=job_data.target_language,
        status=JobStatus.PENDING,
        progress=JobProgress(
            stage=JobStatus.PENDING,
            percentage=0,
            message="Job queued, waiting to start..."
        ),
        video_title=None,
        created_at=datetime.utcnow(),
        completed_at=None,
        error=None
    )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: str):
    """
    Get the status of a processing job.
    
    Returns current progress, stage, and any errors.
    """
    redis = get_redis()
    job_data = redis.get(f"job:{job_id}")
    
    if not job_data:
        raise HTTPException(status_code=404, detail="Job not found")
    
    data = json.loads(job_data)
    
    # Parse dates
    created_at = datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.utcnow()
    completed_at = datetime.fromisoformat(data['completed_at']) if data.get('completed_at') else None
    
    return JobResponse(
        id=data['id'],
        url=data['url'],
        target_language=data.get('target_language', 'ar'),  # Default to Arabic for old jobs
        status=JobStatus(data['status']),
        progress=JobProgress(
            stage=JobStatus(data['progress']['stage']),
            percentage=data['progress']['percentage'],
            message=data['progress']['message']
        ),
        video_title=data.get('video_title'),
        created_at=created_at,
        completed_at=completed_at,
        error=data.get('error')
    )


@router.get("/{job_id}/files", response_model=JobFiles)
async def get_job_files(job_id: str):
    """
    Get downloadable files for a completed job.
    
    Returns links to:
    - Final video with Arabic subtitles
    - Arabic SRT file
    - Turkish SRT file (optional)
    """
    redis = get_redis()
    job_data = redis.get(f"job:{job_id}")
    
    if not job_data:
        raise HTTPException(status_code=404, detail="Job not found")
    
    data = json.loads(job_data)
    
    if data['status'] != JobStatus.COMPLETED.value:
        raise HTTPException(
            status_code=400,
            detail=f"Job is not complete. Current status: {data['status']}"
        )
    
    # Get pipeline result for file paths
    result = get_pipeline_result(job_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Job results not found")
    
    files = []
    
    # Final video
    if result.final_video_path and result.final_video_path.exists():
        files.append(JobFile(
            name=result.final_video_path.name,
            type="video",
            language="ar",
            url=f"/api/jobs/{job_id}/download/video",
            size_bytes=get_file_size(result.final_video_path)
        ))
    
    # Arabic SRT
    if result.arabic_srt_path and result.arabic_srt_path.exists():
        files.append(JobFile(
            name=result.arabic_srt_path.name,
            type="subtitle",
            language="ar",
            url=f"/api/jobs/{job_id}/download/srt_ar",
            size_bytes=get_file_size(result.arabic_srt_path)
        ))
    
    # Turkish SRT
    if result.turkish_srt_path and result.turkish_srt_path.exists():
        files.append(JobFile(
            name=result.turkish_srt_path.name,
            type="subtitle",
            language="tr",
            url=f"/api/jobs/{job_id}/download/srt_tr",
            size_bytes=get_file_size(result.turkish_srt_path)
        ))
    
    return JobFiles(job_id=job_id, files=files)


@router.get("/{job_id}/download/{file_type}")
async def download_file(job_id: str, file_type: str):
    """
    Download a file from a completed job.
    
    File types:
    - video: Final video with Arabic subtitles
    - srt_ar: Arabic subtitle file
    - srt_tr: Turkish subtitle file
    """
    result = get_pipeline_result(job_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if file_type == "video":
        if not result.final_video_path or not result.final_video_path.exists():
            raise HTTPException(status_code=404, detail="Video file not found")
        return FileResponse(
            path=result.final_video_path,
            media_type="video/mp4",
            filename=result.final_video_path.name
        )
    
    elif file_type == "srt_ar":
        if not result.arabic_srt_path or not result.arabic_srt_path.exists():
            raise HTTPException(status_code=404, detail="Arabic subtitle file not found")
        return FileResponse(
            path=result.arabic_srt_path,
            media_type="text/plain",
            filename=result.arabic_srt_path.name
        )
    
    elif file_type == "srt_tr":
        if not result.turkish_srt_path or not result.turkish_srt_path.exists():
            raise HTTPException(status_code=404, detail="Turkish subtitle file not found")
        return FileResponse(
            path=result.turkish_srt_path,
            media_type="text/plain",
            filename=result.turkish_srt_path.name
        )
    
    else:
        raise HTTPException(status_code=400, detail=f"Unknown file type: {file_type}")


@router.get("")
async def list_jobs(limit: int = Query(10, ge=1, le=100)):
    """
    List recent jobs.
    
    Returns the most recent jobs, up to the specified limit.
    """
    redis = get_redis()
    
    # Get all job keys
    keys = redis.keys("job:*")
    
    jobs = []
    for key in keys[:limit]:
        data = json.loads(redis.get(key))
        created_at = datetime.fromisoformat(data['created_at']) if data.get('created_at') else datetime.utcnow()
        completed_at = datetime.fromisoformat(data['completed_at']) if data.get('completed_at') else None
        
        jobs.append(JobResponse(
            id=data['id'],
            url=data['url'],
            status=JobStatus(data['status']),
            progress=JobProgress(
                stage=JobStatus(data['progress']['stage']),
                percentage=data['progress']['percentage'],
                message=data['progress']['message']
            ),
            video_title=data.get('video_title'),
            created_at=created_at,
            completed_at=completed_at,
            error=data.get('error')
        ))
    
    # Sort by created_at descending
    jobs.sort(key=lambda j: j.created_at, reverse=True)
    
    return jobs
