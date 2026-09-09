# Deployment Checklist

## Environment

1. Copy `.env.production.example` to your host's environment settings.
2. Set strong values for `SECRET_KEY` and `JWT_SECRET_KEY`.
3. Set `DEBUG=False` and `ENVIRONMENT=production`.
4. Set `SITE_URL` and `DOMAIN` to the production domain.
5. Use PostgreSQL or another managed production database for `DATABASE_URL`.
6. Configure Redis for `CACHE_REDIS_URL` and `RATELIMIT_STORAGE_URL` when available.
7. Keep list values in JSON array format, for example `DOCUMENT_ALLOWED_EXTENSIONS=["pdf","docx"]`.

## Install

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

## Database

```bash
flask --app wsgi:app db upgrade
flask --app wsgi:app create-admin
```

## Run

```bash
gunicorn -c app/gunicorn.conf.py wsgi:app
```

## Uploads

Uploaded files are stored under `app/static/uploads`. Make this directory persistent on the deployment host if the platform uses ephemeral storage.

Resume review and download use `profile.resume_url` as the only source of truth.
