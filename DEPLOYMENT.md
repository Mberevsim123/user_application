# Deployment Checklist

## Environment

1. Copy `.env.production.example` to your host's environment settings.
2. Set strong values for `SECRET_KEY` and `JWT_SECRET_KEY`.
3. Set `DEBUG=False` and `ENVIRONMENT=production`.
4. Set `SITE_URL` and `DOMAIN` to the production domain.
5. Use PostgreSQL for `DATABASE_URL`.
6. Configure Redis for `CACHE_REDIS_URL` and `RATELIMIT_STORAGE_URL` when available.
7. Keep list values in JSON array format, for example `DOCUMENT_ALLOWED_EXTENSIONS=["pdf","docx"]`.

## Install

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
```

## Render

Use Render's native Python runtime with Python `3.11.9`.

Build command:

```bash
pip install --upgrade pip && pip install -r requirements.txt
```

Start command:

```bash
bash scripts/start.sh
```

Health check path:

```text
/api/v1/health
```

`render.yaml` intentionally does not provision a database. Create or select a Render Postgres database in the dashboard and set the web service's `DATABASE_URL` from that database. Free Render Postgres databases expire after their limited lifetime, so avoid creating one before you are ready to use it.

## Database

```bash
flask --app wsgi:app db -d app/migrations upgrade
flask --app wsgi:app create-admin
```

## Run

```bash
gunicorn -c app/gunicorn.conf.py wsgi:app
```

## Uploads

Uploaded files are stored under `app/static/uploads` for local development. Render's application filesystem is ephemeral, so uploads will not survive redeploys, restarts, or free-tier spin-downs. Use object storage before relying on production uploads.

Resume review and download use `profile.resume_url` as the only source of truth.
