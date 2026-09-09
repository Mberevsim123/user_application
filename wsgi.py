"""Root WSGI entrypoint for deployment."""

from dotenv import load_dotenv

load_dotenv()

from app.main import app as application

app = application
