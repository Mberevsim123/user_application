# ============================================================================
# Gunicorn Configuration File
# ============================================================================

import os
import multiprocessing

# Server socket
bind = os.getenv('GUNICORN_BIND', '0.0.0.0:5000')
backlog = 2048

# Worker processes
workers = int(os.getenv('GUNICORN_WORKERS', multiprocessing.cpu_count() * 2 + 1))
worker_class = os.getenv('GUNICORN_WORKER_CLASS', 'gthread')
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 100
timeout = 120
graceful_timeout = 30
keepalive = 5

# Threading
threads = int(os.getenv('GUNICORN_THREADS', 2))

# Process naming
proc_name = 'portfolio'
default_proc_name = 'portfolio'

# Logging
accesslog = os.getenv('GUNICORN_ACCESS_LOG', '-')
errorlog = os.getenv('GUNICORN_ERROR_LOG', '-')
loglevel = os.getenv('GUNICORN_LOG_LEVEL', 'info')
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s"'

# Server mechanics
daemon = False
pidfile = None
umask = 0
user = None
group = None
tmp_upload_dir = None

# SSL (Optional)
keyfile = os.getenv('GUNICORN_KEY_FILE', None)
certfile = os.getenv('GUNICORN_CERT_FILE', None)

# Preload application
preload_app = True

# Reload on code changes (development)
reload = os.getenv('GUNICORN_RELOAD', 'false').lower() == 'true'
reload_extra_files = []

# Environment variables
raw_env = []

# StatsD integration
statsd_host = os.getenv('STATSD_HOST', None)
statsd_prefix = os.getenv('STATSD_PREFIX', None)


# ============================================================================
# Post-fork hook for database connection pooling
# ============================================================================

def post_fork(server, worker):
    """
    Called just after a worker has been forked.
    Useful for re-establishing database connections.
    """
    server.log.info("Worker forked: %s", worker.pid)

    # Re-initialize database connections per worker
    try:
        from sqlalchemy import text
        from app.database.db import db_manager
        # Close any existing connections
        db_manager.db.session.remove()
        # Test connection
        with db_manager.session_scope() as session:
            session.execute(text('SELECT 1'))
        server.log.info("Database connection re-established for worker %s", worker.pid)
    except Exception as e:
        server.log.error(f"Failed to re-establish database connection: {e}")


# ============================================================================
# Worker abort hook
# ============================================================================

def worker_abort(worker):
    """
    Called when a worker receives the SIGABRT signal.
    """
    worker.log.info("Worker %s received SIGABRT", worker.pid)
