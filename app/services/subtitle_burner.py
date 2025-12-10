"""
Subtitle burning service using FFmpeg.
Burns subtitles directly into video, creating a new video file.
"""

import logging
import subprocess
import shutil
from pathlib import Path
from typing import Optional, Callable

import ffmpeg

from app.config import get_settings

logger = logging.getLogger(__name__)


def check_ffmpeg_installed() -> bool:
    """
    Check if FFmpeg is installed and available.
    
    Returns:
        True if FFmpeg is available
    """
    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def get_video_duration(video_path: Path) -> float:
    """
    Get the duration of a video file in seconds.
    
    Args:
        video_path: Path to video file
        
    Returns:
        Duration in seconds
    """
    try:
        probe = ffmpeg.probe(str(video_path))
        duration = float(probe['format']['duration'])
        return duration
    except Exception as e:
        logger.warning(f"Could not get video duration: {e}")
        return 0


def burn_subtitles(
    video_path: Path,
    subtitle_path: Path,
    output_path: Path,
    progress_callback: Optional[Callable[[int, str], None]] = None
) -> Path:
    """
    Burn subtitles into a video file using FFmpeg.
    
    Args:
        video_path: Path to input video
        subtitle_path: Path to SRT subtitle file
        output_path: Path for output video
        progress_callback: Optional progress callback (percent, message)
        
    Returns:
        Path to the output video with burned subtitles
    """
    if not check_ffmpeg_installed():
        raise RuntimeError("FFmpeg is not installed or not in PATH")
    
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")
    
    if not subtitle_path.exists():
        raise FileNotFoundError(f"Subtitle file not found: {subtitle_path}")
    
    logger.info(f"Burning subtitles into video: {video_path}")
    
    # Get video duration for progress calculation
    duration = get_video_duration(video_path)
    
    print(f"\n{'='*60}")
    print(f"🔥 BURNING SUBTITLES INTO VIDEO")
    print(f"{'='*60}")
    print(f"Video: {video_path.name}")
    print(f"Subtitles: {subtitle_path.name}")
    print(f"Duration: {duration:.1f}s")
    print(f"{'='*60}\n")
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Prepare subtitle path for FFmpeg (escape special characters)
    # On Windows, we need to handle backslashes and colons
    sub_path_str = str(subtitle_path.absolute())
    # Escape special characters for FFmpeg subtitles filter
    sub_path_escaped = sub_path_str.replace('\\', '/').replace(':', r'\:')
    
    # Build the FFmpeg command with subtitle filter
    # Style the subtitles for better visibility (smaller, cleaner)
    # Using Segoe UI for adequate Arabic glyph support on Windows
    subtitle_filter = (
        f"subtitles='{sub_path_escaped}':"
        f"force_style='FontName=Segoe UI,FontSize=18,"  # Better Arabic support
        f"PrimaryColour=&HFFFFFF,OutlineColour=&H000000,"
        f"BackColour=&H80000000,"  # Semi-transparent background
        f"BorderStyle=3,Outline=2,Shadow=1,"  # Thinner outline
        f"Bold=1,"  # Bold for visibility
        f"Alignment=2,MarginV=25'"  # Bottom center, smaller margin
    )
    
    if progress_callback:
        progress_callback(0, "Starting subtitle burning...")
    
    try:
        # Build FFmpeg command with HIGH QUALITY settings
        cmd = [
            'ffmpeg',
            '-i', str(video_path),
            '-vf', subtitle_filter,
            '-c:a', 'copy',  # Copy audio without re-encoding
            '-c:v', 'libx264',  # Re-encode video with H.264
            '-preset', 'slow',  # Slower = better quality
            '-crf', '18',  # High quality (18 is visually lossless)
            '-profile:v', 'high',  # H.264 high profile
            '-level', '4.1',
            '-pix_fmt', 'yuv420p',  # Compatibility
            '-movflags', '+faststart',  # Web optimization
            '-y',  # Overwrite output
            str(output_path)
        ]
        
        logger.debug(f"FFmpeg command: {' '.join(cmd)}")
        
        # Run FFmpeg with progress monitoring
        process = subprocess.Popen(
            cmd,
            stderr=subprocess.PIPE,
            universal_newlines=True
        )
        
        # Monitor progress by parsing FFmpeg stderr
        current_time = 0
        for line in process.stderr:
            # Parse time from FFmpeg output
            if 'time=' in line:
                try:
                    time_str = line.split('time=')[1].split()[0]
                    parts = time_str.split(':')
                    if len(parts) == 3:
                        h, m, s = parts
                        current_time = int(h) * 3600 + int(m) * 60 + float(s)
                        
                        if duration > 0 and progress_callback:
                            percent = min(int(current_time / duration * 100), 99)
                            progress_callback(percent, f"Burning subtitles: {percent}%")
                except (ValueError, IndexError):
                    pass
        
        # Wait for process to complete
        return_code = process.wait()
        
        if return_code != 0:
            raise RuntimeError(f"FFmpeg failed with return code {return_code}")
        
        if not output_path.exists():
            raise RuntimeError("FFmpeg completed but output file not found")
        
        if progress_callback:
            progress_callback(100, "Subtitle burning complete")
        
        logger.info(f"✅ Subtitles burned successfully: {output_path}")
        print(f"\n{'='*60}")
        print(f"✅ SUBTITLE BURNING COMPLETE!")
        print(f"{'='*60}")
        print(f"Output: {output_path.name}")
        print(f"Size: {get_file_size(output_path) / 1024 / 1024:.1f} MB")
        print(f"{'='*60}\n")
        
        return output_path
        
    except Exception as e:
        logger.error(f"Failed to burn subtitles: {str(e)}")
        raise


def get_file_size(path: Path) -> int:
    """
    Get file size in bytes.
    
    Args:
        path: Path to file
        
    Returns:
        File size in bytes
    """
    if path.exists():
        return path.stat().st_size
    return 0
