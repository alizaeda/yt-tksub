"""
YouTube video download service using yt-dlp.
"""

import logging
import re
from pathlib import Path
from typing import Tuple, Optional
import yt_dlp

from app.config import get_settings

logger = logging.getLogger(__name__)


def validate_youtube_url(url: str) -> bool:
    """
    Validate that the URL is a valid YouTube video URL.
    
    Args:
        url: URL to validate
        
    Returns:
        True if valid YouTube URL, False otherwise
    """
    youtube_patterns = [
        r'^https?://(?:www\.)?youtube\.com/watch\?v=[\w-]+',
        r'^https?://youtu\.be/[\w-]+',
        r'^https?://(?:www\.)?youtube\.com/embed/[\w-]+',
        r'^https?://(?:www\.)?youtube\.com/v/[\w-]+',
    ]
    
    for pattern in youtube_patterns:
        if re.match(pattern, url):
            return True
    return False


def extract_video_id(url: str) -> Optional[str]:
    """
    Extract video ID from YouTube URL.
    
    Args:
        url: YouTube URL
        
    Returns:
        Video ID or None if extraction fails
    """
    patterns = [
        r'(?:v=|/)([a-zA-Z0-9_-]{11})(?:[&?/]|$)',
        r'youtu\.be/([a-zA-Z0-9_-]{11})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def download_video(
    url: str,
    job_id: str,
    progress_callback: Optional[callable] = None
) -> Tuple[Path, dict]:
    """
    Download a YouTube video with the best quality.
    
    Args:
        url: YouTube video URL
        job_id: Unique job identifier for file naming
        progress_callback: Optional callback for progress updates
        
    Returns:
        Tuple of (video_path, metadata_dict)
        
    Raises:
        ValueError: If URL is invalid
        Exception: If download fails
    """
    settings = get_settings()
    
    if not validate_youtube_url(url):
        raise ValueError(f"Invalid YouTube URL: {url}")
    
    # Use video ID for storage to allow reusing downloaded files
    video_id = extract_video_id(url)
    storage_id = video_id if video_id else job_id
    
    output_dir = settings.downloads_dir / storage_id
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Output template - will save as storage_id/video.ext
    output_template = str(output_dir / "video.%(ext)s")
    
    # Progress hook for yt-dlp
    def progress_hook(d):
        if d['status'] == 'downloading' and progress_callback:
            # Calculate percentage
            if 'total_bytes' in d and d['total_bytes'] > 0:
                percent = int(d['downloaded_bytes'] / d['total_bytes'] * 100)
            elif 'total_bytes_estimate' in d and d['total_bytes_estimate'] > 0:
                percent = int(d['downloaded_bytes'] / d['total_bytes_estimate'] * 100)
            else:
                percent = 0
            
            progress_callback(percent, f"Downloading: {percent}%")
        
        elif d['status'] == 'finished' and progress_callback:
            progress_callback(100, "Download complete, processing...")
    
    # yt-dlp options for BEST quality with audio
    ydl_opts = {
        # Best quality: prefer 1080p or higher with best audio
        'format': 'bestvideo[height>=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'outtmpl': output_template,
        'progress_hooks': [progress_hook],
        'merge_output_format': 'mp4',
        # High-quality audio
        'postprocessor_args': {
            'ffmpeg': ['-c:a', 'aac', '-b:a', '192k']  # High-quality AAC audio
        },
        'postprocessors': [{
            'key': 'FFmpegVideoConvertor',
            'preferedformat': 'mp4',
        }],
        # Ensure best quality extraction
        'extract_audio': False,
        'keepvideo': True,
        # Quiet mode for cleaner logs
        'quiet': True,
        'no_warnings': True,
        # Extract metadata
        'writeinfojson': False,
    }
    
    logger.info(f"Starting download for job {job_id}: {url}")
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # First, extract info without downloading
            info = ydl.extract_info(url, download=False)
            
            metadata = {
                'title': info.get('title', 'Unknown'),
                'duration': info.get('duration', 0),
                'uploader': info.get('uploader', 'Unknown'),
                'description': info.get('description', ''),
                'view_count': info.get('view_count', 0),
                'upload_date': info.get('upload_date', ''),
            }
            
            logger.info(f"Video info: {metadata['title']} ({metadata['duration']}s)")
            
            # Now download
            ydl.download([url])
        
        # Find the downloaded file
        # yt-dlp creates intermediate files (video.f140.m4a, video.f399.mp4)
        # and then merges them into video.mp4
        # We want the final merged file
        final_video = output_dir / "video.mp4"
        if final_video.exists():
            video_path = final_video
        else:
            # Fallback: look for any video file
            video_files = list(output_dir.glob("video.mp4")) or list(output_dir.glob("video.mkv")) or list(output_dir.glob("video.webm"))
            if not video_files:
                raise Exception("Download completed but final video file not found")
            video_path = video_files[0]
        
        logger.info(f"Video downloaded successfully: {video_path}")
        
        return video_path, metadata
        
    except Exception as e:
        logger.error(f"Download failed for job {job_id}: {str(e)}")
        raise


def get_video_info(url: str) -> dict:
    """
    Get video information without downloading.
    
    Args:
        url: YouTube video URL
        
    Returns:
        Dictionary with video metadata
    """
    if not validate_youtube_url(url):
        raise ValueError(f"Invalid YouTube URL: {url}")
    
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        
        return {
            'title': info.get('title', 'Unknown'),
            'duration': info.get('duration', 0),
            'uploader': info.get('uploader', 'Unknown'),
            'thumbnail': info.get('thumbnail', ''),
        }
