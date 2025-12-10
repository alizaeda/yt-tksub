"""
Health check API route.
"""

import subprocess
from fastapi import APIRouter
from redis import Redis

from app.config import get_settings
from app.models import HealthResponse
from app.services.transcriber import check_whisper_available
from app.services.subtitle_burner import check_ffmpeg_installed

router = APIRouter(tags=["health"])


def check_redis() -> bool:
    """Check if Redis is available."""
    try:
        settings = get_settings()
        redis = Redis.from_url(settings.redis_url)
        redis.ping()
        return True
    except Exception:
        return False


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Check the health of all system components.
    
    Returns status for:
    - API server
    - Redis connection
    - FFmpeg availability
    - Whisper model
    """
    redis_ok = check_redis()
    ffmpeg_ok = check_ffmpeg_installed()
    whisper_ok = check_whisper_available()
    
    all_ok = redis_ok and ffmpeg_ok and whisper_ok
    
    return HealthResponse(
        status="healthy" if all_ok else "degraded",
        api=True,
        redis=redis_ok,
        ffmpeg=ffmpeg_ok,
        whisper=whisper_ok
    )
