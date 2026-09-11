# ============================================================================
# Gunicorn Configuration File
# ============================================================================

import os
import multiprocessing

# Server socket
bind = os.getenv('GUNICORN_BIND', f"0.0.0.0:{os.getenv('PORT', '5000')}")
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

# Keep worker startup isolated. This small Flask portfolio does not need
# copy-on-write preload behavior.
preload_app = False

# Reload on code changes (development)
reload = os.getenv('GUNICORN_RELOAD', 'false').lower() == 'true'
reload_extra_files = []

# Environment variables
raw_env = []

# StatsD integration
statsd_host = os.getenv('STATSD_HOST', None)
statsd_prefix = os.getenv('STATSD_PREFIX', None)


# ============================================================================
# Worker abort hook
# ============================================================================

def worker_abort(worker):
    """
    Called when a worker receives the SIGABRT signal.
    """
    worker.log.info("Worker %s received SIGABRT", worker.pid)
