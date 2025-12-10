#!/usr/bin/env python3
"""
Easy-start script for yt-tksub (YouTube Turkish Subtitle Translator).

This script:
1. Checks system requirements
2. Starts the RQ worker (background processing)
3. Starts the FastAPI server
4. Opens the web UI in your browser

Usage:
    python run.py
"""

import os
import sys
import signal
import subprocess
import webbrowser
import time
from pathlib import Path


def check_python_version():
    """Check Python version is 3.9+"""
    if sys.version_info < (3, 9):
        print("❌ Python 3.9 or higher is required")
        print(f"   Current version: {sys.version}")
        return False
    print(f"✓ Python {sys.version.split()[0]}")
    return True


def check_ffmpeg():
    """Check if FFmpeg is installed"""
    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            # Extract version from first line
            version_line = result.stdout.split('\n')[0]
            print(f"✓ FFmpeg installed: {version_line[:50]}...")
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    print("❌ FFmpeg not found!")
    print("   Please install FFmpeg:")
    print("   - Windows: winget install ffmpeg")
    print("   - Mac: brew install ffmpeg")
    print("   - Linux: apt install ffmpeg")
    return False


def check_redis():
    """Check if Redis is available"""
    try:
        import redis
        r = redis.Redis.from_url(os.getenv('REDIS_URL', 'redis://localhost:6379'))
        r.ping()
        print("✓ Redis is running")
        return True
    except Exception as e:
        print("❌ Redis not available!")
        print(f"   Error: {e}")
        print("   Please start Redis:")
        print("   - Docker: docker run -d -p 6379:6379 redis")
        print("   - Windows: Install Redis or use Docker")
        print("   - Mac: brew services start redis")
        print("   - Linux: sudo systemctl start redis")
        return False


def check_dependencies():
    """Check if Python dependencies are installed"""
    try:
        import fastapi
        import yt_dlp
        import whisper
        import deep_translator
        import rq
        print("✓ Python dependencies installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e.name}")
        print("   Run: pip install -r requirements.txt")
        return False


def load_env():
    """Load environment variables from .env file"""
    env_file = Path(__file__).parent / '.env'
    
    if env_file.exists():
        print("✓ Loading .env file")
        from dotenv import load_dotenv
        load_dotenv(env_file)
    else:
        # Copy from example if exists
        example_file = Path(__file__).parent / '.env.example'
        if example_file.exists():
            print("  Creating .env from .env.example...")
            import shutil
            shutil.copy(example_file, env_file)
            from dotenv import load_dotenv
            load_dotenv(env_file)


def main():
    """Main entry point"""
    print("\n🎬 yt-tksub - YouTube Turkish Subtitle Translator")
    print("=" * 50)
    print("\nChecking requirements...\n")
    
    # Load environment
    load_env()
    
    # Check all requirements
    checks = [
        check_python_version(),
        check_ffmpeg(),
        check_dependencies(),
        check_redis(),
    ]
    
    if not all(checks):
        print("\n❌ Some requirements are not met. Please fix the issues above.")
        sys.exit(1)
        print("\n✓ All requirements met!\n")
    print("-" * 50)
    
    # Get settings
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', '8000'))
    redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379')
    
    processes = []
    
    def cleanup(signum=None, frame=None):
        """Clean up processes on exit"""
        print("\n\n🛑 Shutting down...")
        for proc in processes:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except:
                proc.kill()
        sys.exit(0)
    
    # Handle Ctrl+C
    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)
    
    try:
        # Start RQ worker
        print("Starting background worker...")
        print("  (Worker output will appear below)")
        worker_env = os.environ.copy()
        
        # Use custom Windows-compatible worker script
        worker_cmd = [sys.executable, 'worker_windows.py']
        
        worker_proc = subprocess.Popen(
            worker_cmd,
            cwd=Path(__file__).parent,
            env=worker_env,
            # Don't redirect output so we can see worker logs and errors
        )
        processes.append(worker_proc)
        print(f"  Worker started (PID: {worker_proc.pid})")
        print(f"  Using Windows-compatible worker")
        
        # Wait a moment for worker to initialize
        time.sleep(2)
        
        # Start FastAPI server
        print("Starting web server...")
        server_proc = subprocess.Popen(
            [
                sys.executable, '-m', 'uvicorn',
                'app.main:app',
                '--host', host,
                '--port', str(port),
                '--reload'
            ],
            cwd=Path(__file__).parent,
            env=os.environ.copy(),
        )
        processes.append(server_proc)
        print(f"  Server started (PID: {server_proc.pid})")
        
        # Wait for server to be ready
        time.sleep(2)
        
        url = f"http://localhost:{port}"
        print("\n" + "=" * 50)
        print(f"\n🚀 yt-tksub is running!")
        print(f"\n   Web UI:   {url}")
        print(f"   API Docs: {url}/docs")
        print(f"\n   Press Ctrl+C to stop\n")
        print("=" * 50 + "\n")
        
        # Open browser
        webbrowser.open(url)
        
        # Wait for processes
        server_proc.wait()
        
    except KeyboardInterrupt:
        cleanup()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        cleanup()


if __name__ == '__main__':
    main()
