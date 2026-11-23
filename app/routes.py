# app/routes.py
import html
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from flask import render_template, request, current_app, abort, Blueprint, redirect, send_file, send_from_directory, url_for, g
from markupsafe import Markup
from app.database.db import db
from app.services.profile_service import ProfileService
from app.services.project_service import ProjectService
from app.services.education_service import EducationService
from app.services.certification_service import CertificationService
from app.services.skill_service import SkillService
from app.services.experience_service import ExperienceService
from app.services.tag_service import TagService
from app.services.contact_service import ContactService
from app.services.blog_service import BlogPostService, BlogCommentService
from app.services.testimonial_service import TestimonialService

from app.utils.helpers import get_client_ip, get_user_agent
from app.utils.upload import resolve_upload_folder
from app.utils.formatting import render_markdown_content
from app.utils.email import EmailManager


app_bp = Blueprint('app', __name__, template_folder='templates')


def _media_url_prefix():
    return current_app.config.get('MEDIA_URL', '/media').strip('/') or 'media'


def _media_public_url(relative_path):
    normalized_path = str(relative_path).replace('\\', '/')
    return f"/{_media_url_prefix()}/{normalized_path}"


def _public_media_url(value):
    if not value:
        return None
    if value.startswith(('http://', 'https://', f"/{_media_url_prefix()}/")):
        return value

    normalized = value.lstrip('/')
    media_prefix = f"{_media_url_prefix()}/"
    if normalized.startswith(media_prefix):
        return '/' + normalized

    upload_root = Path(resolve_upload_folder()).resolve()
    static_upload_marker = 'static/uploads/'
    if static_upload_marker in normalized:
        return _media_public_url(normalized.split(static_upload_marker, 1)[1])

    upload_marker = 'uploads/'
    if upload_marker in normalized:
        return _media_public_url(normalized.split(upload_marker, 1)[1])

    raw_path = Path(value)
    if raw_path.is_absolute():
        try:
            return _media_public_url(raw_path.resolve().relative_to(upload_root))
        except ValueError:
            return value

    static_marker = 'static/'
    if static_marker in normalized:
        return '/' + normalized[normalized.index(static_marker):]

    return '/' + normalized


@app_bp.app_template_filter('media_url')
def media_url_filter(value):
    """Resolve any stored media path (upload path, /media URL, absolute URL) to a public URL."""
    return _public_media_url(value)


@app_bp.app_context_processor
def inject_site_profile():
    """Expose the portfolio owner's profile to every template (navbar, footer, page titles)."""
    if 'site_profile' not in g:
        try:
            g.site_profile = ProfileService.get_profile(db.session)
        except Exception:  # e.g. database unavailable while rendering an error page
            current_app.logger.exception('Could not load site profile for template context')
            g.site_profile = None
    return {'site_profile': g.site_profile}


def _local_media_path(value):
    if not value or value.startswith(('http://', 'https://')):
        return None

    app_root = Path(current_app.root_path).resolve()
    project_root = app_root.parent
    static_root = Path(current_app.static_folder).resolve()
    upload_root = Path(resolve_upload_folder()).resolve()
    raw_value = value.split('?', 1)[0].split('#', 1)[0]
    candidates = []

    raw_path = Path(raw_value)
    media_prefix = f"/{_media_url_prefix()}/"
    is_public_url = raw_value.startswith(('/static/', '/app/static/', media_prefix))
    if raw_path.is_absolute() and not is_public_url:
        candidates.append(raw_path)
    else:
        normalized = raw_value.lstrip('/')
        media_normalized = f"{_media_url_prefix()}/"
        if normalized.startswith(media_normalized):
            candidates.append(upload_root / normalized.removeprefix(media_normalized))
        elif normalized.startswith('static/uploads/'):
            candidates.append(upload_root / normalized.removeprefix('static/uploads/'))
            candidates.append(static_root / normalized.removeprefix('static/'))
            candidates.append(project_root / normalized)
        elif normalized.startswith('static/'):
            candidates.append(static_root / normalized.removeprefix('static/'))
            candidates.append(project_root / normalized)
        elif normalized.startswith('app/static/'):
            static_upload_marker = 'app/static/uploads/'
            if normalized.startswith(static_upload_marker):
                candidates.append(upload_root / normalized.removeprefix(static_upload_marker))
            candidates.append(project_root / normalized)
        else:
            candidates.append(upload_root / normalized)
            candidates.append(project_root / normalized)
            candidates.append(static_root / normalized)

    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved.is_file() and (
            resolved.is_relative_to(upload_root) or
            resolved.is_relative_to(project_root) or
            resolved.is_relative_to(static_root)
        ):
            return resolved

    return None


def _resume_download_name(profile, path):
    suffix = path.suffix if path else ''
    base = (profile.full_name if profile and profile.full_name else 'resume').lower()
    slug = ''.join(char if char.isalnum() else '-' for char in base).strip('-')
    return f"{slug or 'resume'}-resume{suffix}"


def _docx_preview_html(path):
    try:
        with zipfile.ZipFile(path) as document:
            content = document.read('word/document.xml')
    except (KeyError, OSError, zipfile.BadZipFile):
        return Markup("")

    namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    try:
        root = ElementTree.fromstring(content)
    except ElementTree.ParseError:
        return Markup("")
    blocks = []

    for paragraph in root.findall('.//w:p', namespace):
        text = ''.join(
            node.text or ''
            for node in paragraph.findall('.//w:t', namespace)
        ).strip()
        if not text:
            continue

        style = paragraph.find('.//w:pStyle', namespace)
        style_value = style.attrib.get(f"{{{namespace['w']}}}val", '') if style is not None else ''
        is_list = paragraph.find('.//w:numPr', namespace) is not None

        if style_value.lower().startswith('heading'):
            blocks.append(f"<h2>{html.escape(text)}</h2>")
        elif is_list:
            blocks.append(f"<p class=\"resume-list-item\">{html.escape(text)}</p>")
        else:
            blocks.append(f"<p>{html.escape(text)}</p>")

    return Markup('\n'.join(blocks))


@app_bp.route('/media/<path:filename>')
def media_file(filename):
    upload_root = Path(resolve_upload_folder()).resolve()
    requested_path = (upload_root / filename).resolve()
    if not requested_path.is_file() or not requested_path.is_relative_to(upload_root):
        abort(404)

    return send_from_directory(upload_root, filename)


def _resume_context(profile, *, include_preview=False):
    raw_url = profile.resume_url if profile else None
    resume_path = _local_media_path(raw_url) if raw_url else None
    is_external = bool(raw_url and raw_url.startswith(('http://', 'https://')))
    suffix = resume_path.suffix.lower() if resume_path else ''
    is_pdf = bool(
        (resume_path and suffix == '.pdf') or
        (is_external and raw_url.lower().split('?', 1)[0].endswith('.pdf'))
    )
    is_docx = bool(resume_path and suffix == '.docx')

    context = {
        'resume_available': bool(is_external or resume_path),
        'resume_is_pdf': is_pdf,
        'resume_is_docx': is_docx,
        'resume_preview_html': Markup(""),
    }
    if include_preview and is_docx:
        context['resume_preview_html'] = _docx_preview_html(resume_path)

    return context


def _blog_detail_context(post, comments, *, comment_errors=None, comment_form_data=None, comment_success=False):
    return {
        'post': post,
        'post_tags': post.tags.all(),
        'post_body_html': render_markdown_content(
            post.content or post.excerpt or '',
            strip_title=post.title,
        ),
        'comments': comments,
        'comment_count': BlogCommentService.count_for_post(
            db.session,
            post.id,
            approved_only=True,
        ),
        'comment_errors': comment_errors or {},
        'comment_form_data': comment_form_data or {},
        'comment_success': comment_success,
    }


@app_bp.route('/')
def index():
    profile = ProfileService.get_profile(db.session)
    featured_projects = ProjectService.get_featured(db.session, limit=6)
    skills = SkillService.get_featured(db.session, limit=10)
    current_experience = ExperienceService.get_current(db.session)

    return render_template('app/index.html',
                           profile=profile,
                           projects=featured_projects,
                           skills=skills,
                           experience=current_experience)


@app_bp.route('/about')
def about():
    profile = ProfileService.get_profile(db.session)
    experiences = ExperienceService.get_active(db.session)
    education = EducationService.get_active(db.session)
    certifications = CertificationService.get_active(db.session)
    skills = SkillService.get_skill_cloud(db.session)
    testimonials = TestimonialService.get_approved(db.session, limit=6)

    return render_template('app/about.html',
                           profile=profile,
                           experiences=experiences,
                           education=education,
                           certifications=certifications,
                           skills=skills,
                           testimonials=testimonials,
                           **_resume_context(profile))


@app_bp.route('/resume')
def resume_view():
    profile = ProfileService.get_profile(db.session)

    return render_template(
        'app/resume_review.html',
        profile=profile,
        **_resume_context(profile, include_preview=True),
    )


@app_bp.route('/resume/file')
def resume_file():
    profile = ProfileService.get_profile(db.session)
    if not profile or not profile.resume_url:
        abort(404)

    if profile.resume_url.startswith(('http://', 'https://')):
        return redirect(profile.resume_url)

    resume_path = _local_media_path(profile.resume_url)
    if resume_path is None:
        abort(404)

    return send_file(
        resume_path,
        as_attachment=False,
        download_name=_resume_download_name(profile, resume_path),
    )


@app_bp.route('/resume/download')
def resume_download():
    profile = ProfileService.get_profile(db.session)
    if not profile or not profile.resume_url:
        return redirect(url_for('app.resume_view'))

    if profile.resume_url.startswith(('http://', 'https://')):
        return redirect(profile.resume_url)

    resume_path = _local_media_path(profile.resume_url)
    if resume_path is None:
        return redirect(url_for('app.resume_view'))

    return send_file(
        resume_path,
        as_attachment=True,
        download_name=_resume_download_name(profile, resume_path),
    )


@app_bp.route('/projects')
def projects():
    page = request.args.get('page', 1, type=int)
    per_page = 12

    all_projects = ProjectService.get_published(db.session)
    total = len(all_projects)

    start = (page - 1) * per_page
    end = start + per_page
    projects_page = all_projects[start:end]

    tags = TagService.get_all(db.session)
    skills = SkillService.get_skill_cloud(db.session)

    return render_template('app/projects.html',
                           projects=projects_page,
                           tags=tags,
                           skills=skills,
                           page=page,
                           total=total,
                           per_page=per_page)


@app_bp.route('/tags')
def tags():
    tags = TagService.get_all(db.session)

    return render_template('app/tags.html',
                           tags=tags)


@app_bp.route('/projects/<slug>')
def project_detail(slug):
    try:
        project = ProjectService.get_by_slug(db.session, slug)
        if not project.is_published:
            abort(404)
    except:
        abort(404)

    related = ProjectService.get_related(db.session, project.id)

    return render_template('app/project_detail.html',
                           project=project,
                           related=related)


@app_bp.route('/skills')
def skills():
    skills = SkillService.get_skill_cloud(db.session)
    categories = SkillService.get_categories(db.session)
    stats = SkillService.get_proficiency_stats(db.session)

    return render_template('app/skills.html',
                           skills=skills,
                           categories=categories,
                           stats=stats)


@app_bp.route('/experience')
def experience():
    experiences = ExperienceService.get_active(db.session)
    summary = ExperienceService.get_career_summary(db.session)

    return render_template('app/experience.html',
                           experiences=experiences,
                           summary=summary)


@app_bp.route('/education')
def education():
    education_items = EducationService.get_active(db.session)
    summary = EducationService.get_education_summary(db.session)

    return render_template('app/education.html',
                           education=education_items,
                           summary=summary)


@app_bp.route('/certifications')
def certifications():
    certifications = CertificationService.get_active(db.session)
    stats = CertificationService.get_stats(db.session)

    return render_template('app/certifications.html',
                           certifications=certifications,
                           stats=stats)


# ========================================================================
# Blog
# ========================================================================

@app_bp.route('/blog')
def blog():
    page = request.args.get('page', 1, type=int)
    per_page = 9
    category = request.args.get('category')

    posts = BlogPostService.get_published(
        db.session,
        category=category,
        limit=per_page,
        offset=(page - 1) * per_page,
    )
    total = BlogPostService.count(db.session, status='published')
    featured = BlogPostService.get_featured(db.session, limit=3)

    return render_template('app/blog.html',
                           posts=posts,
                           featured_posts=featured,
                           tags=TagService.get_popular_tags(db.session, limit=12),
                           category=category,
                           page=page,
                           total=total,
                           per_page=per_page)


@app_bp.route('/blog/<slug>')
def blog_detail(slug):
    post = BlogPostService.get_by_slug(db.session, slug, published_only=True)
    if post is None:
        abort(404)

    BlogPostService.record_view(db.session, post.id)
    db.session.refresh(post)
    comments = BlogCommentService.get_for_post(db.session, post.id, approved_only=True)

    return render_template('app/blog_detail.html',
                           **_blog_detail_context(post, comments))


@app_bp.route('/blog/<slug>/comment', methods=['POST'])
@app_bp.route('/blog/<slug>/comment/', methods=['POST'])
@app_bp.route('/blog/<slug>/comments', methods=['POST'])
@app_bp.route('/blog/<slug>/comments/', methods=['POST'])
def blog_add_comment(slug):
    post = BlogPostService.get_by_slug(db.session, slug, published_only=True)
    if post is None:
        abort(404)

    author_name = request.form.get('author_name', '').strip()
    author_email = request.form.get('author_email', '').strip()
    content = request.form.get('content', '').strip()
    parent_id = request.form.get('parent_id', type=int)

    errors = {}
    if not author_name or len(author_name) < 2:
        errors['author_name'] = 'Name must be at least 2 characters'
    if not author_email or '@' not in author_email:
        errors['author_email'] = 'Please provide a valid email'
    if not content or len(content) < 5:
        errors['content'] = 'Comment must be at least 5 characters'

    comments = BlogCommentService.get_for_post(db.session, post.id, approved_only=True)

    if errors:
        return render_template('app/blog_detail.html',
                               **_blog_detail_context(
                                   post,
                                   comments,
                                   comment_errors=errors,
                                   comment_form_data=request.form,
                               ))

    try:
        BlogCommentService.create(db.session, {
            'post_id': post.id,
            'parent_id': parent_id,
            'author_name': author_name,
            'author_email': author_email,
            'author_ip': get_client_ip(),
            'content': content,
        })
    except ValueError as exc:
        errors['content'] = str(exc)
        return render_template('app/blog_detail.html',
                               **_blog_detail_context(
                                   post,
                                   comments,
                                   comment_errors=errors,
                                   comment_form_data=request.form,
                               ))

    return render_template('app/blog_detail.html',
                           **_blog_detail_context(
                               post,
                               comments,
                               comment_success=True,
                           ))


# ========================================================================
# Testimonials
# ========================================================================

@app_bp.route('/testimonials')
def testimonials():
    page = request.args.get('page', 1, type=int)
    per_page = 9

    items = TestimonialService.get_approved(
        db.session,
        limit=per_page,
        offset=(page - 1) * per_page,
    )
    total = TestimonialService.count(db.session, status='approved')
    stats = TestimonialService.get_stats(db.session)

    return render_template('app/testimonials.html',
                           testimonials=items,
                           stats=stats,
                           page=page,
                           total=total,
                           per_page=per_page)


@app_bp.route('/testimonials/submit', methods=['GET', 'POST'])
def submit_testimonial():
    if request.method == 'POST':
        client_name = request.form.get('client_name', '').strip()
        client_email = request.form.get('client_email', '').strip()
        client_company = request.form.get('client_company', '').strip()
        client_position = request.form.get('client_position', '').strip()
        content = request.form.get('content', '').strip()
        rating = request.form.get('rating', type=int)
        project_id = request.form.get('project_id', type=int)

        errors = {}
        if not client_name or len(client_name) < 2:
            errors['client_name'] = 'Name must be at least 2 characters'
        if not content or len(content) < 10:
            errors['content'] = 'Testimonial must be at least 10 characters'
        if rating is None or not (1 <= rating <= 5):
            errors['rating'] = 'Please select a rating between 1 and 5'

        if errors:
            return render_template('app/testimonial_submit.html',
                                   errors=errors,
                                   form_data=request.form)

        try:
            TestimonialService.create(db.session, {
                'client_name': client_name,
                'client_email': client_email or None,
                'client_company': client_company or None,
                'client_position': client_position or None,
                'content': content,
                'rating': rating,
                'project_id': project_id,
            })
        except ValueError as exc:
            errors['content'] = str(exc)
            return render_template('app/testimonial_submit.html',
                                   errors=errors,
                                   form_data=request.form)

        return render_template('app/testimonial_submit.html', success=True)

    return render_template('app/testimonial_submit.html')


@app_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    profile = ProfileService.get_profile(db.session)

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()

        errors = {}
        if not name or len(name) < 2:
            errors['name'] = 'Name must be at least 2 characters'
        if not email or '@' not in email:
            errors['email'] = 'Please provide a valid email'
        if not subject or len(subject) < 3:
            errors['subject'] = 'Subject must be at least 3 characters'
        if not message or len(message) < 10:
            errors['message'] = 'Message must be at least 10 characters'

        if errors:
            return render_template('app/contact.html',
                                   profile=profile,
                                   errors=errors,
                                   form_data=request.form)

        contact_data = {
            'sender_name': name,
            'sender_email': email,
            'subject': subject,
            'message': message,
            'ip_address': get_client_ip()
        }
        ContactService.create(db.session, contact_data)

        try:
            EmailManager.send_admin_notification(name, email, message, subject)
            EmailManager.send_contact_confirmation(name, email)
        except Exception as e:
            current_app.logger.error(f"Email sending failed: {str(e)}")

        return render_template('app/contact.html',
                               profile=profile,
                               success=True)

    return render_template('app/contact.html', profile=profile)


@app_bp.route('/sitemap.xml')
def sitemap():
    from utils.seo import seo_manager
    sitemap_xml = seo_manager.generate_sitemap_xml()
    return current_app.response_class(sitemap_xml, mimetype='application/xml')


@app_bp.route('/robots.txt')
def robots():
    from utils.seo import seo_manager
    robots_txt = seo_manager.generate_robots_txt()
    return current_app.response_class(robots_txt, mimetype='text/plain')


@app_bp.errorhandler(404)
def not_found(error):
    return render_template('errors/404.html'), 404


@app_bp.errorhandler(500)
def server_error(error):
    return render_template('errors/500.html'), 500
