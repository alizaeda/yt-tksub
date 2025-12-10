# 🎬 yt-tksub

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

**YouTube Turkish Subtitle Translator** - Automatically translate Turkish YouTube videos with AI-powered subtitles in 12+ languages. Built for **maximum quality** with OpenAI Whisper, high-bitrate encoding, and professional subtitle styling.

## ✨ Features

- **🎯 One-Click Processing**: Just paste a YouTube URL and select your language
- **🤖 AI Transcription**: Uses OpenAI Whisper with GPU acceleration support for 10-20x faster processing
- **🌍 Multi-Language Support**: Translate to 12+ languages (Arabic, English, French, Spanish, German, Italian, Portuguese, Russian, Chinese, Japanese, Korean, Hindi)
- **⭐ Dual Translation Engines**:
  - **Google Translate** (Free) - Fast and reliable
  - **GPT-4** (Premium) - Context-aware, higher quality translations
- **🎬 High-Quality Output**: 
  - 1080p+ video download with automatic format selection
  - CRF 18 encoding (visually lossless)
  - 192kbps AAC audio
  - Professional subtitle styling with Segoe UI font for perfect Arabic/multi-language rendering
  - Smaller, cleaner subtitles with semi-transparent background
- **🔥 Burned-In Subtitles**: Creates a final video with subtitles permanently embedded
- **💾 Smart Caching**: Automatically reuses downloaded videos for the same URL
- **🎨 Beautiful Web UI**: Modern dark-mode interface with real-time progress tracking
- **🐳 Docker Support**: Easy deployment with Docker Compose
- **⚡ GPU Acceleration**: Automatic CUDA detection for 10-20x faster transcription

## 🔧 Prerequisites

Before running the system, ensure you have:

1. **Python 3.9+**
   ```bash
   python --version
   ```

2. **FFmpeg** - Required for video processing
   ```bash
   # Windows (using winget)
   winget install ffmpeg
   
   # macOS
   brew install ffmpeg
   
   # Linux (Ubuntu/Debian)
   sudo apt install ffmpeg
   ```

3. **Redis** - Required for job queue
   ```bash
   # Using Docker (recommended)
   docker run -d -p 6379:6379 redis
   
   # macOS
   brew services start redis
   
   # Linux
   sudo apt install redis-server
   sudo systemctl start redis
   ```

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Navigate to the project directory
cd turkish-series

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy the example environment file
copy .env.example .env  # Windows
# or
cp .env.example .env    # macOS/Linux

# Edit .env if needed (defaults should work)
```

### 3. Run the System

```bash
# Easy start (recommended)
python run.py
```

This will:
- Check all requirements
- Start the background worker
- Start the web server
- Open your browser to the UI

### Alternative: Manual Start

If you prefer to start components separately:

```bash
# Terminal 1: Start the worker
rq worker --url redis://localhost:6379

# Terminal 2: Start the server
uvicorn app.main:app --reload --port 8000
```

Then open http://localhost:8000 in your browser.

## 📖 Usage

### Web Interface

1. Open http://localhost:8000
2. Paste a Turkish YouTube video URL
3. Click "Process Video"
4. Wait for processing (progress is shown in real-time)
5. Download your files when complete

### API

You can also use the REST API directly:

```bash
# Submit a new job
curl -X POST http://localhost:8000/api/jobs \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=..."}'

# Check job status
curl http://localhost:8000/api/jobs/{job_id}

# Get download links
curl http://localhost:8000/api/jobs/{job_id}/files
```

Full API documentation: http://localhost:8000/docs

## ⚙️ Configuration

Edit `.env` to customize:

| Variable | Default | Description |
|----------|---------|-------------|
| `REDIS_URL` | `redis://localhost:6379` | Redis connection URL |
| `WHISPER_MODEL` | `large` | Whisper model size (tiny/base/small/medium/large) |
| `OPENAI_API_KEY` | _(empty)_ | Optional: OpenAI API key for GPT-4 translation |
| `DATA_DIR` | `./data` | Directory for downloads and outputs |
| `JOB_TIMEOUT` | `7200` | Max processing time in seconds (2 hours) |
| `HOST` | `0.0.0.0` | Server host |
| `PORT` | `8000` | Server port |

### 🚀 GPU Acceleration (Highly Recommended)

For **10-20x faster transcription**, enable GPU support:

#### Check if you have NVIDIA GPU:
```bash
nvidia-smi
```

#### Install CUDA-enabled PyTorch:
```bash
# Uninstall CPU version
pip uninstall torch torchvision torchaudio

# Install GPU version (CUDA 12.1)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

#### Verify GPU is working:
```bash
python -c "import torch; print(f'CUDA Available: {torch.cuda.is_available()}'); print(f'GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"None\"}')"
```

**Performance Comparison:**

| Video Length | CPU | GPU (CUDA) | Speedup |
|--------------|-----|------------|---------|
| 1 minute | ~1 min | ~5 sec | 12x |
| 30 minutes | ~30 min | ~2 min | 15x |
| 1 hour | ~1 hour | ~4 min | 15x |
| 2-3 hours | ~3-6 hours | ~15-30 min | 12-20x |

### 🌟 GPT-4 Translation (Optional)

For higher quality, context-aware translations:

1. Get an API key from [OpenAI](https://platform.openai.com/api-keys)
2. Add to `.env`:
   ```bash
   OPENAI_API_KEY=sk-your-key-here
   ```
3. Select "GPT-4 (Premium)" in the web UI

**Cost:** ~$0.50-$1.00 per 30-minute video (much better quality than Google Translate)

### Whisper Model Selection

**For best quality, use `large` model (default):**

| Model | Speed | Accuracy | VRAM | Recommended For |
|-------|-------|----------|------|-----------------|
| `tiny` | Fastest | Lower | ~1GB | Testing only |
| `base` | Fast | Good | ~1GB | Quick previews |
| `small` | Medium | Better | ~2GB | Decent quality |
| `medium` | Slower | High | ~5GB | Good balance |
| `large` | Slowest | **Best** | ~10GB | **Production use** ✓ |

### Quality Settings

The system is optimized for maximum quality:

**Video Download:**
- Prefers 1080p or higher resolution
- Best available video + audio streams
- 192kbps AAC audio encoding

**Subtitle Burning:**
- CRF 18 (visually lossless quality)
- H.264 High Profile
- Slow preset for best compression
- **Segoe UI font** for perfect Arabic/multi-language character rendering
- Font size 18 (smaller, cleaner appearance)
- Bold text with semi-transparent background
- Thinner outline for professional look
- Optimized for web playback (`faststart`)

## 🐳 Docker Deployment

### Using Docker Compose (Recommended)

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

The system will be available at http://localhost:8000

### Manual Docker Build

```bash
# Build image
docker build -t turkish-translator .

# Run with Redis
docker run -d --name redis redis:7-alpine
docker run -d -p 8000:8000 \
  --link redis \
  -e REDIS_URL=redis://redis:6379 \
  -v $(pwd)/data:/app/data \
  turkish-translator
```

## 📁 Output Files

After processing, you'll find:

```
data/outputs/{job_id}/
├── subtitles_turkish.srt     # Original Turkish subtitles
├── subtitles_arabic.srt      # Translated Arabic subtitles
├── {title}_arabic_subs.mp4   # Final video with burned subtitles
└── job_result.json           # Processing metadata
```

## 🔍 Troubleshooting

### "FFmpeg not found"
Install FFmpeg and ensure it's in your PATH:
```bash
ffmpeg -version
```

### "Redis not available"
Start Redis:
```bash
docker run -d -p 6379:6379 redis
```

### "Whisper model download taking forever"
On first run, Whisper downloads the model (~1-3GB). This is a one-time download.

### Video fails to download
- Check your internet connection
- Verify the YouTube URL is valid and accessible
- Some videos may be geo-restricted
- Try updating yt-dlp: `pip install --upgrade yt-dlp`

### Slow transcription
- **Enable GPU acceleration** (see GPU section above) for 10-20x speedup
- Or use a smaller Whisper model: `WHISPER_MODEL=medium` or `small`
- First run downloads the model (~1-3GB) which takes time

### Translation quality issues
- **Use GPT-4** for much better quality (requires API key)
- Google Translate is free but less accurate for context
- For production, consider professional human review

### Squares (□) in subtitles
- This is a font rendering issue
- The system uses Segoe UI which supports Arabic
- Ensure you're using the latest version
- Try re-processing the video

### Video already downloaded but re-downloading
- The system automatically reuses videos with the same URL
- Videos are stored by Video ID in `data/downloads/VIDEO_ID/`
- Delete old job folders to save space, video cache is preserved

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│    Web UI       │────▶│   FastAPI       │────▶│     Redis       │
│   (Browser)     │     │   Server        │     │    (Queue)      │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                                                         ▼
                                                ┌─────────────────┐
                                                │   RQ Worker     │
                                                │  (Processing)   │
                                                └────────┬────────┘
                                                         │
                        ┌────────────────────────────────┼────────────────────────────────┐
                        │                                │                                │
                        ▼                                ▼                                ▼
               ┌─────────────────┐             ┌─────────────────┐             ┌─────────────────┐
               │    yt-dlp       │             │    Whisper      │             │    FFmpeg       │
               │  (Download)     │             │  (Transcribe)   │             │  (Burn Subs)    │
               └─────────────────┘             └─────────────────┘             └─────────────────┘
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

**Important Notes:**
- Respect YouTube's Terms of Service
- Respect copyright laws
- This tool is for personal/educational use
- Be mindful of content creators' rights

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Areas for Contribution
- Better translation APIs (OpenAI, DeepL)
- Performance optimizations
- UI/UX improvements
- Additional language support
- Testing and documentation

## 🔒 Security

See [SECURITY.md](SECURITY.md) for security policy and reporting vulnerabilities.

## 🙏 Acknowledgments

- [OpenAI Whisper](https://github.com/openai/whisper) - Speech recognition
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - Video downloading
- [FFmpeg](https://ffmpeg.org/) - Video processing
- [FastAPI](https://fastapi.tiangolo.com/) - Web framework
- [Redis Queue](https://python-rq.org/) - Background jobs
- [deep-translator](https://github.com/nidhaloff/deep-translator) - Translation

---

**Made with ❤️ for the Turkish and Arabic speaking communities**
