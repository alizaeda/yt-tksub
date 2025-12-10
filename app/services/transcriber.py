"""
Turkish speech-to-text transcription service using OpenAI Whisper.
Supports GPU acceleration for 10-20x faster processing.
"""

import logging
from pathlib import Path
from typing import List, Optional, Callable
import whisper
import torch

from app.config import get_settings

logger = logging.getLogger(__name__)

# Global model cache to avoid reloading
_whisper_model = None
_device = None


def get_device():
    """
    Get the best available device (CUDA GPU > CPU).
    
    Returns:
        Device string ('cuda' or 'cpu')
    """
    global _device
    
    if _device is None:
        if torch.cuda.is_available():
            _device = "cuda"
            gpu_name = torch.cuda.get_device_name(0)
            logger.info(f"🚀 GPU detected: {gpu_name}")
            print(f"\n{'='*60}")
            print(f"🚀 GPU ACCELERATION ENABLED")
            print(f"{'='*60}")
            print(f"GPU: {gpu_name}")
            print(f"CUDA Version: {torch.version.cuda}")
            print(f"This will be 10-20x faster than CPU!")
            print(f"{'='*60}\n")
        else:
            _device = "cpu"
            logger.warning("⚠️ No GPU detected, using CPU (will be slow)")
            print(f"\n{'='*60}")
            print(f"⚠️ WARNING: Using CPU (SLOW)")
            print(f"{'='*60}")
            print(f"For 10-20x speedup, install CUDA and PyTorch with GPU support")
            print(f"See: https://pytorch.org/get-started/locally/")
            print(f"{'='*60}\n")
    
    return _device


def get_whisper_model():
    """
    Get or load the Whisper model (cached) with GPU support.
    
    Returns:
        Loaded Whisper model
    """
    global _whisper_model
    
    if _whisper_model is None:
        settings = get_settings()
        model_name = settings.whisper_model
        device = get_device()
        
        logger.info(f"Loading Whisper model: {model_name} on {device.upper()}")
        print(f"📥 Loading Whisper '{model_name}' model on {device.upper()}...")
        
        _whisper_model = whisper.load_model(model_name, device=device)
        
        logger.info(f"✅ Whisper model loaded successfully on {device.upper()}")
        print(f"✅ Model loaded and ready!\n")
    
    return _whisper_model


def transcribe_audio(
    video_path: Path,
    progress_callback: Optional[Callable[[int, str], None]] = None
) -> dict:
    """
    Transcribe audio from a video file to Turkish text.
    
    Args:
        video_path: Path to the video file
        progress_callback: Optional callback for progress updates (percent, message)
        
    Returns:
        Whisper transcription result with segments and text
    """
    logger.info(f"Starting transcription for: {video_path}")
    print(f"\n{'='*60}")
    print(f"🎤 TRANSCRIPTION STARTED")
    print(f"{'='*60}")
    print(f"Video: {video_path.name}")
    print(f"This may take 5-15 minutes depending on video length...")
    print(f"{'='*60}\n")
    
    if progress_callback:
        progress_callback(0, "Loading Whisper model...")
    
    model = get_whisper_model()
    
    if progress_callback:
        progress_callback(10, "Transcribing audio (this may take several minutes)...")
    
    print("⏳ Whisper is processing... (no progress available during transcription)")
    print("   Please wait - the worker is still running!")
    
    try:
        # Transcribe with Turkish language hint for better accuracy
        logger.info("Calling Whisper transcribe() - this will take time...")
        result = model.transcribe(
            str(video_path),
            language="tr",  # Turkish
            task="transcribe",
            verbose=True,  # Enable verbose output to console
            # Word-level timestamps for better subtitle sync
            word_timestamps=True,
        )
        
        if progress_callback:
            progress_callback(100, "Transcription complete")
        
        logger.info(f"✅ Transcription complete: {len(result['segments'])} segments")
        print(f"\n{'='*60}")
        print(f"✅ TRANSCRIPTION COMPLETE!")
        print(f"{'='*60}")
        print(f"Segments: {len(result['segments'])}")
        print(f"Duration: {result.get('duration', 'unknown')} seconds")
        print(f"{'='*60}\n")
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Transcription failed: {str(e)}")
        print(f"\n❌ TRANSCRIPTION FAILED: {str(e)}\n")
        raise


def check_whisper_available() -> bool:
    """
    Check if Whisper is available and can load a model.
    
    Returns:
        True if Whisper is available
    """
    try:
        # Just check if we can import and access models
        available_models = whisper.available_models()
        return len(available_models) > 0
    except Exception:
        return False
