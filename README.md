# Professional Portfolio

A production-ready Flask portfolio application for a software engineer or technical professional. It includes a public portfolio, project case studies, blog publishing, testimonials, contact handling, resume review/download, and a full admin dashboard.

## Features

- Public home, about, projects, blog, skills, experience, education, certifications, testimonials, and contact pages
- Admin dashboard for managing portfolio content
- Project and blog detail pages with readable long-form layouts
- Blog comments with moderation support
- Profile-managed resume upload, review, and download
- PDF resume inline preview
- DOCX resume text extraction for browser review
- Secure file upload validation for images and resumes
- SEO metadata, sitemap, and robots routes
- Flask-WTF CSRF support
- SQLAlchemy models and Alembic migrations
- Gunicorn-ready WSGI deployment setup

## Tech Stack

- Python 3.11.9
- Flask
- Flask-SQLAlchemy
- Flask-Migrate / Alembic
- Flask-WTF
- Flask-Limiter
- Gunicorn
- SQLite for local development
- PostgreSQL recommended for production
- Redis recommended for cache and rate limit storage in production

## Project Structure

```text
app/
  admin/              Admin dashboard routes
  api/                API routes
  database/           SQLAlchemy setup
  forms/              Form definitions
  migrations/         Alembic migrations
  models/             Database models
  services/           Business/service layer
  static/             CSS, JS, images, uploaded files
  templates/          Public and admin Jinja templates
  utils/              Helpers, uploads, formatting, SEO
  main.py             Flask app factory and CLI commands
  wsgi.py             Package WSGI entrypoint
wsgi.py               Root WSGI entrypoint for deployment
Procfile              Gunicorn process definition
DEPLOYMENT.md         Deployment checklist
```

## Public Site Front-End

Templates hold markup only — no inline `<style>` or `<script>` blocks.

```text
static/css/site.css            Design system: tokens, type, layout, components, nav, footer, motion
static/css/pages/<page>.css    Page-specific layout (home, about, work, writing, career, ...)
static/js/main.js              Global behaviour wired through data-* hooks
static/js/pages/<page>.js      Page-specific behaviour (e.g. project filtering)
templates/app/components/ui.html   Shared macros: icons, page hero, cards, pagination, CTA band
templates/errors/_layout.html      Shared layout for every error page
```

- A page links its stylesheet with `{% block page_css %}` and scripts with `{% block page_js %}`.
- `site_profile` (the owner's profile) is available in every template; use `|media_url` for any stored image path.
- Behaviour hooks: `data-reveal` (scroll reveal), `data-count` (count-up), `.meter` (animated bars),
  `data-scrollspy`, `data-progress` (reading progress). All respect `prefers-reduced-motion`.
- `static/css/style.css` is the admin dashboard stylesheet and is not loaded by the public site.

## Local Setup

1. Create and activate a virtual environment.

```bash
python -m venv .venv
. .venv/bin/activate
```

2. Install development dependencies.

```bash
pip install -r requirements-dev.txt
```

3. Create a local `.env` file from the safe example.

```bash
cp .env.example .env
```

4. Update local values in `.env` as needed.

At minimum, keep:

```env
DEBUG=True
ENVIRONMENT=development
DATABASE_URL=sqlite:///portfolio.db
SITE_URL=http://localhost:5000
```

5. Run database migrations.

```bash
flask --app wsgi:app db -d app/migrations upgrade
```

6. Create an admin user.

```bash
flask --app wsgi:app create-admin
```

7. Start the development server.

```bash
flask --app wsgi:app run
```

## Admin Dashboard

Admin routes are available under:

```text
/admin
```

Use the admin dashboard to manage:

- Profile information
- Resume upload
- Projects
- Skills
- Experience
- Education
- Certifications
- Blog posts
- Blog comments
- Testimonials
- Messages
- Users
- Settings

## Resume Flow

The only source of truth for the resume is:

```python
profile.resume_url
```

The admin profile page uploads the resume and stores the resulting public URL in `profile.resume_url`.

Supported resume formats:

- PDF
- DOCX

Public routes:

```text
/resume           Resume review page
/resume/file      Inline resume file response
/resume/download  Forced resume download
```

PDF files are embedded in the review page. DOCX files are parsed server-side and rendered as readable text in the review page, with download preserved for the original file.

Uploaded files are stored under the configured upload root:

```text
UPLOAD_FOLDER=app/static/uploads
```

New uploads are served through:

```text
MEDIA_URL=/media
```

For Render production deployments, point `UPLOAD_FOLDER` at a persistent disk mount, for example `/var/data/uploads`. Without a persistent disk or external object storage, files uploaded through the admin UI can be lost on deploys or service restarts.

## Environment Variables

Do not commit `.env` or real secrets. This repository includes safe examples only:

- `.env.example`
- `.env.production.example`

List-style values must use JSON array syntax:

```env
ALLOWED_EXTENSIONS=["png","jpg","jpeg","gif","webp","svg"]
DOCUMENT_ALLOWED_EXTENSIONS=["pdf","docx"]
SITE_KEYWORDS=["portfolio","developer","software engineer"]
```

Important production settings:

```env
DEBUG=False
ENVIRONMENT=production
SECRET_KEY=<strong-random-secret>
JWT_SECRET_KEY=<different-strong-random-secret>
DATABASE_URL=postgresql://user:password@host:5432/portfolio
SESSION_COOKIE_SECURE=True
SITE_URL=https://your-domain.com
UPLOAD_FOLDER=/var/data/uploads
MEDIA_URL=/media
```

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for the deployment checklist.

### Render Deployment

This repository is prepared for Render's native Python runtime. Do not select Docker for this service.

Render build command:

```bash
pip install --upgrade pip && pip install -r requirements.txt
```

Render start command:

```bash
bash scripts/start.sh
```

The startup script runs:

```bash
flask db -d app/migrations upgrade
exec gunicorn -c app/gunicorn.conf.py wsgi:app
```

Health check path:

```text
/api/v1/health
```

Required Render environment variables:

```env
PYTHON_VERSION=3.11.9
ENVIRONMENT=production
DEBUG=False
SECRET_KEY=<generated-or-strong-random-secret>
JWT_SECRET_KEY=<generated-or-strong-random-secret>
DATABASE_URL=<render-postgres-external-or-internal-url>
SESSION_COOKIE_SECURE=True
SITE_URL=https://your-domain.com
DOMAIN=your-domain.com
CORS_ORIGINS=["https://your-domain.com"]
```

Optional email settings:

```env
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_DEFAULT_SENDER=noreply@your-domain.com
```

`render.yaml` configures the web service only and expects `DATABASE_URL` to be supplied manually. You may create a Render Postgres database in the dashboard and paste its connection string into the web service. Creating a free Render Postgres database in a Blueprint starts its limited lifetime immediately, so this repo avoids provisioning it automatically.

Production Gunicorn target:

```bash
gunicorn -c app/gunicorn.conf.py wsgi:app
```

For platforms that support a `Procfile`, the web process is:

```text
web: gunicorn -c app/gunicorn.conf.py wsgi:app
```

## Database

Local development uses SQLite by default:

```env
DATABASE_URL=sqlite:///portfolio.db
```

Production must use PostgreSQL:

```env
DATABASE_URL=postgresql://user:password@host:5432/portfolio
```

Legacy `postgres://` URLs are normalized to `postgresql://` at configuration load time for SQLAlchemy compatibility.

Run migrations:

```bash
flask --app wsgi:app db -d app/migrations upgrade
```

## Security Notes

- Real `.env` files are ignored by Git.
- Local databases, logs, virtual environments, IDE files, and uploaded files are ignored by Git.
- Admin pages use `noindex, nofollow`.
- CSRF protection is enabled by default.
- Resume upload accepts PDF and DOCX only.
- Image uploads and document uploads use separate allowlists.

## Verification

Useful checks before deployment:

```bash
python -m py_compile app/config.py app/routes.py app/admin/admin_routes.py app/utils/upload.py wsgi.py app/wsgi.py
flask --app wsgi:app routes
gunicorn --check-config -c app/gunicorn.conf.py wsgi:app
```

## License

Add a license before publishing if this project will be shared publicly or reused by others.
