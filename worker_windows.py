"""
Windows-compatible RQ worker script.

This script creates a worker that doesn't use fork() or SIGALRM,
which are not available on Windows.
"""

import sys
from redis import Redis
from rq import Queue
from rq.worker import SimpleWorker
from rq.timeouts import BaseDeathPenalty
from app.config import get_settings


class NoOpDeathPenalty(BaseDeathPenalty):
    """Death penalty that does nothing - allows jobs to run without timeout."""
    
    def setup_death_penalty(self):
        """No-op: Don't set up any timeout mechanism."""
        pass
    
    def cancel_death_penalty(self):
        """No-op: Nothing to cancel."""
        pass


class WindowsWorker(SimpleWorker):
    """Custom worker for Windows that disables death penalty (no SIGALRM on Windows)."""
    death_penalty_class = NoOpDeathPenalty


def main():
    """Start the RQ worker."""
    settings = get_settings()
    
    # Connect to Redis
    redis_conn = Redis.from_url(settings.redis_url)
    
    # Create queue
    queue = Queue(connection=redis_conn)
    
    # Create custom Windows worker (no fork, no SIGALRM)
    worker = WindowsWorker(
        [queue],
        connection=redis_conn,
    )
    
    print(f"Starting Windows-compatible worker for queue: {queue.name}")
    print(f"Redis URL: {settings.redis_url}")
    print("Worker ready. Waiting for jobs...")
    print("Note: Timeout monitoring disabled (SIGALRM not available on Windows)")
    
    # Start working
    worker.work(logging_level='INFO')

if __name__ == '__main__':
    main()
