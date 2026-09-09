#!/usr/bin/env python
# ============================================================================
# RUN SCRIPT - Production Entry Point
# ============================================================================

import os
import sys
import argparse
from dotenv import load_dotenv

# Add the parent directory to path so imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
load_dotenv()

# Import application - using absolute import
from app.main import app
from app.config import settings


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Run the Portfolio Application',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py                    # Run with default settings
  python run.py --host 0.0.0.0    # Run on all interfaces
  python run.py --port 8080       # Run on port 8080
  python run.py --debug           # Run in debug mode
  python run.py --gunicorn        # Run with gunicorn (production)
        """
    )
    
    parser.add_argument(
        '--host',
        type=str,
        default='0.0.0.0',
        help='Host to bind to (default: 0.0.0.0)'
    )
    
    parser.add_argument(
        '--port',
        type=int,
        default=5000,
        help='Port to bind to (default: 5000)'
    )
    
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Run in debug mode'
    )
    
    parser.add_argument(
        '--gunicorn',
        action='store_true',
        help='Run with gunicorn (production)'
    )
    
    parser.add_argument(
        '--workers',
        type=int,
        default=4,
        help='Number of gunicorn workers (default: 4)'
    )
    
    parser.add_argument(
        '--threads',
        type=int,
        default=2,
        help='Number of threads per worker (default: 2)'
    )
    
    return parser.parse_args()


def run_gunicorn(host: str, port: int, workers: int, threads: int):
    """Run with gunicorn"""
    try:
        from gunicorn.app.base import BaseApplication
        
        class GunicornApp(BaseApplication):
            def __init__(self, app, options=None):
                self.options = options or {}
                self.application = app
                super().__init__()
            
            def load_config(self):
                for key, value in self.options.items():
                    if key in self.cfg.settings and value is not None:
                        self.cfg.set(key, value)
            
            def load(self):
                return self.application
        
        options = {
            'bind': f'{host}:{port}',
            'workers': workers,
            'threads': threads,
            'worker_class': 'gthread',
            'timeout': 120,
            'graceful_timeout': 30,
            'max_requests': 1000,
            'max_requests_jitter': 100,
            'preload_app': True,
            'accesslog': '-',
            'errorlog': '-',
            'loglevel': 'info',
            'capture_output': True,
        }
        
        print(f"Starting gunicorn on {host}:{port} with {workers} workers, {threads} threads")
        GunicornApp(app, options).run()
        
    except ImportError:
        print("Gunicorn not installed. Run: pip install gunicorn")
        print("Falling back to Flask development server...")
        app.run(host=host, port=port, debug=False, threaded=True)


def main():
    """Main entry point"""
    args = parse_args()
    
    # Override debug settings
    if args.debug:
        settings.DEBUG = True
        app.debug = True
    
    print("=" * 60)
    print(f"  {settings.APP_NAME} v{settings.APP_VERSION}")
    print("=" * 60)
    print(f"  Environment: {settings.ENVIRONMENT}")
    print(f"  Debug Mode: {settings.DEBUG}")
    print(f"  Host: {args.host}")
    print(f"  Port: {args.port}")
    print("=" * 60)
    
    if args.gunicorn:
        run_gunicorn(args.host, args.port, args.workers, args.threads)
    else:
        # Run with Flask development server
        app.run(
            host=args.host,
            port=args.port,
            debug=settings.DEBUG,
            threaded=True
        )


if __name__ == '__main__':
    main()