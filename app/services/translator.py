"""
Turkish to multi-language translation service.
Supports Google Translate (free) and GPT-4 (paid, better quality).
"""

import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
from deep_translator import GoogleTranslator

from app.utils.srt import parse_srt_file, write_srt_file

logger = logging.getLogger(__name__)

# Maximum characters per translation request (Google Translate limit)
MAX_CHARS_PER_REQUEST = 5000


def translate_text_gpt4(text: str, source: str = "tr", target: str = "ar", context: str = "") -> str:
    """
    Translate text using GPT-4 for higher quality with context awareness.
    
    Args:
        text: Text to translate
        source: Source language code
        target: Target language code
        context: Previous context for better translation
        
    Returns:
        Translated text
    """
    if not text or not text.strip():
        return text
    
    try:
        from openai import OpenAI
        
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            logger.warning("OPENAI_API_KEY not set, falling back to Google Translate")
            return translate_text(text, source, target)
        
        client = OpenAI(api_key=api_key)
        
        # Language name mapping
        lang_names = {
            'tr': 'Turkish', 'ar': 'Arabic', 'en': 'English', 'fr': 'French',
            'es': 'Spanish', 'de': 'German', 'it': 'Italian', 'pt': 'Portuguese',
            'ru': 'Russian', 'zh': 'Chinese', 'ja': 'Japanese', 'ko': 'Korean', 'hi': 'Hindi'
        }
        
        source_lang = lang_names.get(source, source)
        target_lang = lang_names.get(target, target)
        
        # Build system prompt with context awareness
        system_prompt = (
            f"You are a professional translator specializing in {source_lang} to {target_lang} translation. "
            f"Translate the following subtitle text accurately, preserving:\n"
            f"- The exact meaning and tone\n"
            f"- Cultural context and idioms\n"
            f"- Natural flow in {target_lang}\n"
            f"- Character names and proper nouns\n"
            f"Only return the translation, nothing else."
        )
        
        # Add context if available
        user_content = text
        if context:
            user_content = f"Previous context: {context}\n\nTranslate this: {text}"
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_content
                }
            ],
            temperature=0.3,  # Lower temperature for consistent translations
            max_tokens=200,  # Limit response length
        )
        
        translated = response.choices[0].message.content.strip()
        return translated or text
        
    except Exception as e:
        logger.warning(f"GPT-4 translation failed, falling back to Google: {str(e)}")
        return translate_text(text, source, target)


def translate_text(text: str, source: str = "tr", target: str = "ar") -> str:
    """
    Translate text from source language to target language using Google Translate.
    
    Args:
        text: Text to translate
        source: Source language code (default: Turkish)
        target: Target language code (default: Arabic)
        
    Returns:
        Translated text
    """
    if not text or not text.strip():
        return text
    
    try:
        translator = GoogleTranslator(source=source, target=target)
        translated = translator.translate(text)
        return translated or text
    except Exception as e:
        logger.warning(f"Translation failed for text, returning original: {str(e)}")
        return text


def translate_segments(
    segments: List[Dict[str, Any]],
    source: str = "tr",
    target: str = "ar",
    provider: str = "google",
    progress_callback: Optional[Callable[[int, str], None]] = None
) -> List[Dict[str, Any]]:
    """
    Translate a list of subtitle segments while preserving timing.
    
    Args:
        segments: List of segment dictionaries with 'text', 'start', 'end'
        source: Source language code
        target: Target language code
        provider: Translation provider ('google' or 'gpt4')
        progress_callback: Optional progress callback (percent, message)
        
    Returns:
        New list of segments with translated text
    """
    if not segments:
        return []
    
    translated_segments = []
    total = len(segments)
    
    # Choose translation function based on provider
    if provider == "gpt4":
        logger.info(f"🌟 Using GPT-4 for translation ({source} -> {target})")
        print(f"\n{'='*60}")
        print(f"🌟 TRANSLATION: GPT-4 (Context-Aware)")
        print(f"{'='*60}")
        print(f"Segments: {total}")
        print(f"Direction: {source.upper()} → {target.upper()}")
        print(f"{'='*60}\n")
        use_gpt4 = True
    else:
        logger.info(f"🔄 Using Google Translate ({source} -> {target})")
        print(f"\n{'='*60}")
        print(f"🔄 TRANSLATION: Google Translate (Free)")
        print(f"{'='*60}")
        print(f"Segments: {total}")
        print(f"Direction: {source.upper()} → {target.upper()}")
        print(f"{'='*60}\n")
        translator = GoogleTranslator(source=source, target=target)
        use_gpt4 = False
    
    # Track context for GPT-4 (last 2 segments)
    context_window = []
    
    for i, segment in enumerate(segments):
        try:
            original_text = segment.get('text', '').strip()
            
            if original_text:
                if use_gpt4:
                    # Build context from previous segments
                    context = " ".join(context_window[-2:]) if context_window else ""
                    translated_text = translate_text_gpt4(original_text, source, target, context)
                    # Update context window
                    context_window.append(translated_text)
                    if len(context_window) > 3:
                        context_window.pop(0)
                else:
                    translated_text = translator.translate(original_text)
            else:
                translated_text = ''
            
            translated_segments.append({
                'index': segment.get('index', i + 1),
                'start': segment['start'],
                'end': segment['end'],
                'text': translated_text or original_text,
            })
            
            if progress_callback:
                percent = int((i + 1) / total * 100)
                provider_name = "GPT-4" if use_gpt4 else "Google Translate"
                progress_callback(percent, f"Translating with {provider_name}: {i + 1}/{total}")
            
            # Log progress every 10 segments
            if (i + 1) % 10 == 0 or (i + 1) == total:
                print(f"  Translated: {i + 1}/{total} ({int((i + 1)/total*100)}%)")
                
        except Exception as e:
            logger.warning(f"Failed to translate segment {i + 1}: {str(e)}")
            # Keep original text on failure
            translated_segments.append({
                'index': segment.get('index', i + 1),
                'start': segment['start'],
                'end': segment['end'],
                'text': segment.get('text', ''),
            })
    
    print(f"✅ Translation complete: {total} segments\n")
    return translated_segments


def translate_srt_file(
    input_path: Path,
    output_path: Path,
    source: str = "tr",
    target: str = "ar",
    progress_callback: Optional[Callable[[int, str], None]] = None
) -> Path:
    """
    Translate an SRT file from source to target language.
    
    Args:
        input_path: Path to the source SRT file
        output_path: Path to write the translated SRT file
        source: Source language code
        target: Target language code
        progress_callback: Optional progress callback
        
    Returns:
        Path to the translated SRT file
    """
    logger.info(f"Translating SRT: {input_path} ({source} -> {target})")
    
    # Parse the input SRT
    segments = parse_srt_file(input_path)
    
    if not segments:
        raise ValueError("No subtitles found in input file")
    
    # Translate segments
    translated_segments = translate_segments(
        segments,
        source=source,
        target=target,
        progress_callback=progress_callback
    )
    
    # Write the translated SRT
    write_srt_file(translated_segments, output_path)
    
    logger.info(f"Translated SRT written: {output_path}")
    
    return output_path


def translate_whisper_result(
    whisper_result: dict,
    output_path: Path,
    progress_callback: Optional[Callable[[int, str], None]] = None
) -> Path:
    """
    Translate Whisper transcription result directly to Arabic SRT.
    
    Args:
        whisper_result: Result from whisper.transcribe()
        output_path: Path to write the Arabic SRT file
        progress_callback: Optional progress callback
        
    Returns:
        Path to the Arabic SRT file
    """
    from app.utils.srt import whisper_to_srt_segments, write_srt_file
    
    logger.info("Translating Whisper result to Arabic")
    
    # Convert Whisper result to segments
    segments = whisper_to_srt_segments(whisper_result)
    
    if not segments:
        raise ValueError("No segments found in Whisper result")
    
    # Translate segments
    translated_segments = translate_segments(
        segments,
        source="tr",
        target="ar",
        progress_callback=progress_callback
    )
    
    # Write the translated SRT
    write_srt_file(translated_segments, output_path)
    
    logger.info(f"Arabic SRT written: {output_path}")
    
    return output_path
