"""
Pydantic models for API requests and responses.
"""

from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, HttpUrl, Field


class JobStatus(str, Enum):
    """Possible states for a processing job."""
    PENDING = "pending"
    DOWNLOADING = "downloading"
    TRANSCRIBING = "transcribing"
    TRANSLATING = "translating"
    BURNING_SUBTITLES = "burning_subtitles"
    COMPLETED = "completed"
    FAILED = "failed"


class JobCreate(BaseModel):
    """Request model for creating a new processing job."""
    url: str = Field(..., description="YouTube video URL to process")
    target_language: str = Field(
        "ar", 
        description="Target language code (ar=Arabic, en=English, fr=French, es=Spanish, de=German, etc.)"
    )
    translation_provider: str = Field(
        "google",
        description="Translation provider: 'google' (free) or 'gpt4' (requires API key, better quality)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "target_language": "ar",
                "translation_provider": "google"
            }
        }


class JobProgress(BaseModel):
    """Progress information for a job."""
    stage: JobStatus = Field(..., description="Current processing stage")
    percentage: int = Field(0, ge=0, le=100, description="Overall progress percentage")
    message: str = Field("", description="Human-readable status message")


class JobResponse(BaseModel):
    """Response model for job status queries."""
    id: str = Field(..., description="Unique job identifier")
    url: str = Field(..., description="YouTube URL being processed")
    target_language: str = Field(..., description="Target language code")
    status: JobStatus = Field(..., description="Current job status")
    progress: JobProgress = Field(..., description="Detailed progress information")
    video_title: Optional[str] = Field(None, description="Title of the video")
    created_at: datetime = Field(..., description="When the job was created")
    completed_at: Optional[datetime] = Field(None, description="When the job completed")
    error: Optional[str] = Field(None, description="Error message if failed")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "abc123",
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "target_language": "ar",
                "status": "transcribing",
                "progress": {
                    "stage": "transcribing",
                    "percentage": 45,
                    "message": "Transcribing audio to Turkish text..."
                },
                "video_title": "Example Video",
                "created_at": "2024-01-15T10:30:00Z",
                "completed_at": None,
                "error": None
            }
        }


class JobFile(BaseModel):
    """Information about a downloadable file."""
    name: str = Field(..., description="File name")
    type: str = Field(..., description="File type (video, subtitle)")
    language: Optional[str] = Field(None, description="Language code if applicable")
    url: str = Field(..., description="Download URL")
    size_bytes: Optional[int] = Field(None, description="File size in bytes")


class JobFiles(BaseModel):
    """Collection of downloadable files for a completed job."""
    job_id: str = Field(..., description="Job identifier")
    files: List[JobFile] = Field(default_factory=list, description="Available files")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "abc123",
                "files": [
                    {
                        "name": "video_arabic_subtitles.mp4",
                        "type": "video",
                        "language": "ar",
                        "url": "/api/jobs/abc123/download/video",
                        "size_bytes": 524288000
                    },
                    {
                        "name": "subtitles_arabic.srt",
                        "type": "subtitle",
                        "language": "ar",
                        "url": "/api/jobs/abc123/download/srt_ar",
                        "size_bytes": 15000
                    },
                    {
                        "name": "subtitles_turkish.srt",
                        "type": "subtitle",
                        "language": "tr",
                        "url": "/api/jobs/abc123/download/srt_tr",
                        "size_bytes": 12000
                    }
                ]
            }
        }


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Overall health status")
    api: bool = Field(..., description="API server status")
    redis: bool = Field(..., description="Redis connection status")
    ffmpeg: bool = Field(..., description="FFmpeg availability")
    whisper: bool = Field(..., description="Whisper model status")
