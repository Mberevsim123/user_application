#!/usr/bin/env python
# ============================================================================
# WSGI Entry Point for Production Servers (Gunicorn, uWSGI, etc.)
# ============================================================================

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import application
from app.main import app as application

# For Gunicorn
app = application

# For uWSGI
if __name__ == "__main__":
    app.run()
