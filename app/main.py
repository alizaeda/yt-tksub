"""
FastAPI application entry point.
Turkish Video Translation System
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config import get_settings
from app.routes import jobs, health

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="yt-tksub API",
    description="""
    ## 🎬 YouTube Turkish Subtitle Translator
    
    Automatically process Turkish YouTube videos and create translated subtitles.
    
    ### How it works:
    1. Submit a YouTube URL and choose target language
    2. The system downloads the video
    3. Transcribes Turkish audio using AI (Whisper)
    4. Translates subtitles to your chosen language
    5. Burns subtitles into the video
    
    ### Supported Languages:
    Arabic, English, French, Spanish, German, Italian, Portuguese, Russian, Chinese, Japanese, Korean, Hindi
    
    ### Outputs:
    - Final video with embedded subtitles
    - Translated SRT subtitle file
    - Turkish SRT subtitle file
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(jobs.router)
app.include_router(health.router)

# Mount static files
static_path = Path(__file__).parent.parent / "static"
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")


@app.get("/", include_in_schema=False)
async def root():
    """Serve the main web UI."""
    index_path = static_path / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "yt-tksub API", "docs": "/docs"}


@app.on_event("startup")
async def startup_event():
    """Application startup tasks."""
    settings = get_settings()
    
    # Ensure data directories exist
    settings.downloads_dir.mkdir(parents=True, exist_ok=True)
    settings.outputs_dir.mkdir(parents=True, exist_ok=True)
    settings.temp_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info("yt-tksub started")
    logger.info(f"Data directory: {settings.data_dir}")
    logger.info(f"Whisper model: {settings.whisper_model}")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown tasks."""
    logger.info("yt-tksub shutting down")
