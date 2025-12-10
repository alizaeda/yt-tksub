# Quick Start Guide - yt-tksub

## ⚠️ Important: FFmpeg PATH Issue

If you just installed FFmpeg via `winget install ffmpeg`, you need to **restart your terminal** for the PATH changes to take effect.

### Option 1: Restart Terminal (Recommended)
1. Close your current terminal
2. Open a **new** PowerShell or CMD window
3. Navigate back to the project:
   ```bash
   cd "M:\personal projects\turkish-series"
   ```
4. Activate virtual environment:
   ```bash
   venv\Scripts\activate
   ```
5. Run the system:
   ```bash
   python run.py
   ```

### Option 2: Use PowerShell (If terminal restart doesn't work)
1. Open **PowerShell** (not Git Bash)
2. Navigate to project:
   ```powershell
   cd "M:\personal projects\turkish-series"
   ```
3. Activate virtual environment:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
4. Run:
   ```powershell
   python run.py
   ```

### Option 3: Verify FFmpeg Installation
Check if FFmpeg is actually installed:

**In PowerShell or CMD:**
```bash
ffmpeg -version
```

If it says "command not found", FFmpeg might not be installed correctly. Try:
```bash
winget install --id Gyan.FFmpeg -e
```

## 🚀 Once FFmpeg is Detected

The system will:
1. ✓ Check all requirements
2. ✓ Start Redis worker
3. ✓ Start web server
4. ✓ Open browser to http://localhost:8000

## 📝 What You'll See

```
🎬 yt-tksub - YouTube Turkish Subtitle Translator
==================================================

Checking requirements...

✓ Loading .env file
✓ Python 3.13.9
✓ FFmpeg installed: ffmpeg version...
✓ Python dependencies installed
✓ Redis is running

✓ All requirements met!

--------------------------------------------------
Starting background worker...
  Worker started (PID: 12345)
Starting web server...
  Server started (PID: 12346)

==================================================

🚀 yt-tksub is running!

   Web UI:   http://localhost:8000
   API Docs: http://localhost:8000/docs

   Press Ctrl+C to stop

==================================================
```

## 🎬 Using the System

1. Browser will open automatically to http://localhost:8000
2. Paste a Turkish YouTube URL
3. Select target language (Arabic, English, French, etc.)
4. Click "Process Video"
5. Wait for processing (progress shown in real-time)
6. Download your files when complete!

## 🔍 Troubleshooting

### "FFmpeg not found" after restart
FFmpeg might not be in PATH. Manually add it:
1. Find FFmpeg location (usually `C:\Program Files\ffmpeg\bin`)
2. Add to System PATH in Windows Environment Variables
3. Restart terminal

### "Redis not available"
Start Redis with Docker:
```bash
docker run -d -p 6379:6379 redis
```

### First run is slow
The first time you process a video, Whisper will download the `large` model (~3GB). This is a one-time download.

## 📚 More Help

- Full documentation: See `README.md`
- API documentation: http://localhost:8000/docs (when running)
- Issues: Open a GitHub issue
