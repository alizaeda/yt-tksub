"""
SRT subtitle file utilities.
"""

from pathlib import Path
from typing import List, Dict, Any
import re


def format_timestamp(seconds: float) -> str:
    """
    Convert seconds to SRT timestamp format (HH:MM:SS,mmm).
    
    Args:
        seconds: Time in seconds
        
    Returns:
        SRT formatted timestamp string
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def parse_timestamp(timestamp: str) -> float:
    """
    Parse SRT timestamp to seconds.
    
    Args:
        timestamp: SRT timestamp (HH:MM:SS,mmm)
        
    Returns:
        Time in seconds
    """
    pattern = r'(\d{2}):(\d{2}):(\d{2}),(\d{3})'
    match = re.match(pattern, timestamp)
    
    if not match:
        raise ValueError(f"Invalid timestamp format: {timestamp}")
    
    hours, minutes, seconds, millis = map(int, match.groups())
    return hours * 3600 + minutes * 60 + seconds + millis / 1000


def whisper_to_srt_segments(whisper_result: dict) -> List[Dict[str, Any]]:
    """
    Convert Whisper transcription result to SRT-compatible segments.
    
    Args:
        whisper_result: Result from whisper.transcribe()
        
    Returns:
        List of segment dictionaries with index, start, end, text
    """
    segments = []
    
    for i, segment in enumerate(whisper_result.get('segments', []), start=1):
        segments.append({
            'index': i,
            'start': segment['start'],
            'end': segment['end'],
            'text': segment['text'].strip(),
        })
    
    return segments


def segments_to_srt(segments: List[Dict[str, Any]]) -> str:
    """
    Convert segments to SRT file content.
    
    Args:
        segments: List of segment dictionaries
        
    Returns:
        SRT file content as string
    """
    srt_parts = []
    
    for i, segment in enumerate(segments, start=1):
        start_ts = format_timestamp(segment['start'])
        end_ts = format_timestamp(segment['end'])
        text = segment['text']
        
        srt_parts.append(f"{i}\n{start_ts} --> {end_ts}\n{text}\n")
    
    return "\n".join(srt_parts)


def write_srt_file(segments: List[Dict[str, Any]], output_path: Path) -> Path:
    """
    Write segments to an SRT file.
    
    Args:
        segments: List of segment dictionaries
        output_path: Path to write the SRT file
        
    Returns:
        Path to the written file
    """
    srt_content = segments_to_srt(segments)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(srt_content, encoding='utf-8')

    return output_path


def parse_srt_file(srt_path: Path) -> List[Dict[str, Any]]:
    """
    Parse an SRT file into segments.
    
    Args:
        srt_path: Path to the SRT file
        
    Returns:
        List of segment dictionaries
    """
    content = srt_path.read_text(encoding='utf-8')
    segments = []
    
    # Split by double newlines (subtitle blocks)
    blocks = re.split(r'\n\n+', content.strip())
    
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) >= 3:
            try:
                index = int(lines[0])
                
                # Parse timestamps
                timestamp_line = lines[1]
                match = re.match(
                    r'(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})',
                    timestamp_line
                )
                
                if match:
                    start = parse_timestamp(match.group(1))
                    end = parse_timestamp(match.group(2))
                    text = '\n'.join(lines[2:])
                    
                    segments.append({
                        'index': index,
                        'start': start,
                        'end': end,
                        'text': text,
                    })
            except (ValueError, IndexError):
                continue
    
    return segments


def create_srt_from_whisper(whisper_result: dict, output_path: Path) -> Path:
    """
    Create an SRT file directly from Whisper transcription result.
    
    Args:
        whisper_result: Result from whisper.transcribe()
        output_path: Path to write the SRT file
        
    Returns:
        Path to the written SRT file
    """
    segments = whisper_to_srt_segments(whisper_result)
    return write_srt_file(segments, output_path)
