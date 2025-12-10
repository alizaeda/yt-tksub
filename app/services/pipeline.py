"""
Pipeline orchestration - coordinates the complete video processing workflow.
"""

import logging
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, Callable, Dict, Any

from app.config import get_settings
from app.services.downloader import download_video
from app.services.transcriber import transcribe_audio
from app.services.translator import translate_segments
from app.services.subtitle_burner import burn_subtitles
from app.utils.srt import whisper_to_srt_segments, write_srt_file

logger = logging.getLogger(__name__)


class PipelineResult:
    """Result of a complete pipeline execution."""
    
    def __init__(self, job_id: str):
        self.job_id = job_id
        self.video_title: Optional[str] = None
        self.video_path: Optional[Path] = None
        self.turkish_srt_path: Optional[Path] = None
        self.arabic_srt_path: Optional[Path] = None
        self.final_video_path: Optional[Path] = None
        self.error: Optional[str] = None
        self.completed_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            'job_id': self.job_id,
            'video_title': self.video_title,
            'video_path': str(self.video_path) if self.video_path else None,
            'turkish_srt_path': str(self.turkish_srt_path) if self.turkish_srt_path else None,
            'arabic_srt_path': str(self.arabic_srt_path) if self.arabic_srt_path else None,
            'final_video_path': str(self.final_video_path) if self.final_video_path else None,
            'error': self.error,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
        }


def run_pipeline(
    job_id: str,
    youtube_url: str,
    target_language: str = "ar",
    translation_provider: str = "google",
    progress_callback: Optional[Callable[[str, int, str], None]] = None
) -> PipelineResult:
    """
    Run the complete video processing pipeline.
    
    Pipeline stages:
    1. Download YouTube video
    2. Transcribe Turkish audio
    3. Create Turkish SRT
    4. Translate to target language
    5. Create translated SRT
    6. Burn subtitles into video
    
    Args:
        job_id: Unique job identifier
        youtube_url: YouTube video URL
        target_language: Target language code (ar, en, fr, etc.)
        translation_provider: 'google' (free) or 'gpt4' (paid, better quality)
        progress_callback: Callback for progress updates (stage, percent, message)
        
    Returns:
        PipelineResult with paths to all generated files
    """
    settings = get_settings()
    result = PipelineResult(job_id)
    
    # Create output directory for this job
    output_dir = settings.outputs_dir / job_id
    output_dir.mkdir(parents=True, exist_ok=True)
    
    def update_progress(stage: str, percent: int, message: str):
        if progress_callback:
            progress_callback(stage, percent, message)
        logger.info(f"[{job_id}] {stage}: {percent}% - {message}")
    
    try:
        # ================================
        # Stage 1: Download Video
        # ================================
        update_progress("downloading", 0, "Starting video download...")
        
        def download_progress(percent, message):
            update_progress("downloading", percent, message)
        
        video_path, metadata = download_video(
            youtube_url,
            job_id,
            progress_callback=download_progress
        )
        
        result.video_path = video_path
        result.video_title = metadata.get('title', 'Unknown')
        
        update_progress("downloading", 100, "Download complete")
        
        # ================================
        # Stage 2: Transcribe Audio
        # ================================
        update_progress("transcribing", 0, "Starting transcription...")
        
        def transcribe_progress(percent, message):
            update_progress("transcribing", percent, message)
        
        whisper_result = transcribe_audio(
            video_path,
            progress_callback=transcribe_progress
        )
        
        update_progress("transcribing", 100, "Transcription complete")
        
        # ================================
        # Stage 3: Create Turkish SRT
        # ================================
        update_progress("transcribing", 100, "Creating Turkish subtitles...")
        
        turkish_segments = whisper_to_srt_segments(whisper_result)
        turkish_srt_path = output_dir / "subtitles_turkish.srt"
        write_srt_file(turkish_segments, turkish_srt_path)
        
        result.turkish_srt_path = turkish_srt_path
        
        # ================================
        # Stage 4: Translate to Target Language
        # ================================
        # Language name mapping for user-friendly messages
        lang_names = {
            'ar': 'Arabic', 'en': 'English', 'fr': 'French', 'es': 'Spanish',
            'de': 'German', 'it': 'Italian', 'pt': 'Portuguese', 'ru': 'Russian',
            'zh': 'Chinese', 'ja': 'Japanese', 'ko': 'Korean', 'hi': 'Hindi'
        }
        target_lang_name = lang_names.get(target_language, target_language.upper())
        
        update_progress("translating", 0, f"Starting translation to {target_lang_name}...")
        
        def translate_progress(percent, message):
            update_progress("translating", percent, message)
        
        translated_segments = translate_segments(
            turkish_segments,
            source="tr",
            target=target_language,
            provider=translation_provider,
            progress_callback=translate_progress
        )
        
        update_progress("translating", 100, "Translation complete")
        
        # ================================
        # Stage 5: Create Translated SRT
        # ================================
        translated_srt_path = output_dir / f"subtitles_{target_language}.srt"
        write_srt_file(translated_segments, translated_srt_path)
        
        result.arabic_srt_path = translated_srt_path  # Keep field name for compatibility
        
        # ================================
        # Stage 6: Burn Subtitles
        # ================================
        update_progress("burning_subtitles", 0, "Starting subtitle burning...")
        
        def burn_progress(percent, message):
            update_progress("burning_subtitles", percent, message)
        
        # Create a safe filename from video title
        safe_title = "".join(c for c in result.video_title if c.isalnum() or c in " -_")[:50]
        final_video_path = output_dir / f"{safe_title}_{target_language}_subs.mp4"
        
        burn_subtitles(
            video_path,
            translated_srt_path,
            final_video_path,
            progress_callback=burn_progress
        )
        
        result.final_video_path = final_video_path
        
        update_progress("burning_subtitles", 100, "Subtitle burning complete")
        
        # ================================
        # Complete
        # ================================
        result.completed_at = datetime.utcnow()
        
        # Save result metadata
        metadata_path = output_dir / "job_result.json"
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(result.to_dict(), f, indent=2, ensure_ascii=False)
        
        update_progress("completed", 100, "Processing complete!")
        
        return result
        
    except Exception as e:
        logger.error(f"Pipeline failed for job {job_id}: {str(e)}")
        result.error = str(e)
        raise


def get_pipeline_result(job_id: str) -> Optional[PipelineResult]:
    """
    Load a previous pipeline result from disk.
    
    Args:
        job_id: Job identifier
        
    Returns:
        PipelineResult if found, None otherwise
    """
    settings = get_settings()
    output_dir = settings.outputs_dir / job_id
    metadata_path = output_dir / "job_result.json"
    
    if not metadata_path.exists():
        return None
    
    try:
        with open(metadata_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        result = PipelineResult(job_id)
        result.video_title = data.get('video_title')
        result.video_path = Path(data['video_path']) if data.get('video_path') else None
        result.turkish_srt_path = Path(data['turkish_srt_path']) if data.get('turkish_srt_path') else None
        result.arabic_srt_path = Path(data['arabic_srt_path']) if data.get('arabic_srt_path') else None
        result.final_video_path = Path(data['final_video_path']) if data.get('final_video_path') else None
        result.error = data.get('error')
        result.completed_at = datetime.fromisoformat(data['completed_at']) if data.get('completed_at') else None
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to load pipeline result for {job_id}: {e}")
        return None
