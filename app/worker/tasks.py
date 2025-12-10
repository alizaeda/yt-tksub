"""
Background worker tasks using Redis Queue (RQ).
"""

import logging
import json
from datetime import datetime
from typing import Optional

from redis import Redis
from rq import get_current_job

from app.config import get_settings
from app.services.pipeline import run_pipeline
from app.models import JobStatus

logger = logging.getLogger(__name__)


def get_redis_connection() -> Redis:
    """Get Redis connection for job storage."""
    settings = get_settings()
    return Redis.from_url(settings.redis_url)


def update_job_status(
    job_id: str,
    status: str,
    progress: int = 0,
    message: str = "",
    video_title: Optional[str] = None,
    error: Optional[str] = None,
    completed_at: Optional[datetime] = None
):
    """
    Update job status in Redis.
    
    Args:
        job_id: Job identifier
        status: Current status
        progress: Progress percentage (0-100)
        message: Status message
        video_title: Video title if known
        error: Error message if failed
        completed_at: Completion timestamp
    """
    redis = get_redis_connection()
    
    job_data = redis.get(f"job:{job_id}")
    if job_data:
        data = json.loads(job_data)
    else:
        data = {}
    
    data.update({
        'status': status,
        'progress': {
            'stage': status,
            'percentage': progress,
            'message': message,
        },
    })
    
    if video_title:
        data['video_title'] = video_title
    
    if error:
        data['error'] = error
    
    if completed_at:
        data['completed_at'] = completed_at.isoformat()
    
    redis.set(f"job:{job_id}", json.dumps(data))


def process_video_task(job_id: str, youtube_url: str, target_language: str = "ar", translation_provider: str = "google"):
    """
    RQ task to process a YouTube video.
    
    This task:
    1. Downloads the video
    2. Transcribes Turkish audio
    3. Creates Turkish subtitles
    4. Translates to target language
    5. Burns translated subtitles into video
    
    Args:
        job_id: Unique job identifier
        youtube_url: YouTube URL to process
        target_language: Target language code (default: Arabic)
        translation_provider: 'google' or 'gpt4' (default: google)
    """
    logger.info(f"Starting video processing task: {job_id} (target: {target_language}, provider: {translation_provider})")
    
    # Map pipeline stages to job statuses
    stage_mapping = {
        'downloading': JobStatus.DOWNLOADING.value,
        'transcribing': JobStatus.TRANSCRIBING.value,
        'translating': JobStatus.TRANSLATING.value,
        'burning_subtitles': JobStatus.BURNING_SUBTITLES.value,
        'completed': JobStatus.COMPLETED.value,
    }
    
    video_title = None
    
    def progress_callback(stage: str, percent: int, message: str):
        """Update job status based on pipeline progress."""
        nonlocal video_title
        
        status = stage_mapping.get(stage, stage)
        
        update_job_status(
            job_id=job_id,
            status=status,
            progress=percent,
            message=message,
            video_title=video_title
        )
    
    try:
        # Run the complete pipeline
        result = run_pipeline(
            job_id=job_id,
            youtube_url=youtube_url,
            target_language=target_language,
            translation_provider=translation_provider,
            progress_callback=progress_callback
        )
        
        video_title = result.video_title
        
        # Mark as completed
        update_job_status(
            job_id=job_id,
            status=JobStatus.COMPLETED.value,
            progress=100,
            message="Processing complete! Your video is ready.",
            video_title=video_title,
            completed_at=datetime.utcnow()
        )
        
        logger.info(f"Video processing complete: {job_id}")
        
        return result.to_dict()
        
    except Exception as e:
        logger.error(f"Video processing failed: {job_id} - {str(e)}")
        
        # Mark as failed
        update_job_status(
            job_id=job_id,
            status=JobStatus.FAILED.value,
            progress=0,
            message="Processing failed",
            error=str(e)
        )
        
        raise
