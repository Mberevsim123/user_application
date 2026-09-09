# app/api/v1/routes.py
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime
from app.database.db import db
from app.services.project_service import ProjectService
from app.services.contact_service import ContactService
from app.services.profile_service import ProfileService
from app.services.skill_service import SkillService
from app.services.experience_service import ExperienceService
from app.services.education_service import EducationService
from app.services.tag_service import TagService
from app.services.certification_service import CertificationService
from app.services.blog_service import BlogPostService, BlogCommentService
from app.services.testimonial_service import TestimonialService
from app.utils.decorators import rate_limit, cache_response
from app.utils.helpers import get_client_ip
from app.models.project_model import Project
from app.models.skill_model import Skill
from app.models.certification_model import Certification
from app.models.experience_model import Experience
from app.models.education_model import Education
from app.models.blog_model import BlogPost
from app.models.testimony_model import Testimonial

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')


# ========================================================================
# Public API Endpoints
# ========================================================================

@api_bp.route('/profile')
@cache_response(timeout=3600)
def get_profile():
    profile = ProfileService.get_profile(db.session)
    if not profile:
        return jsonify({'error': 'Profile not found'}), 404

    return jsonify({
        'name': profile.full_name,
        'headline': profile.headline,
        'bio': profile.bio,
        'email': profile.email,
        'phone': profile.phone,
        'location': profile.location,
        'avatar': profile.avatar_url,
        'social_links': profile.social_links
    })


@api_bp.route('/projects')
@cache_response(timeout=1800)
def get_projects():
    featured_only = request.args.get('featured', 'false').lower() == 'true'
    limit = request.args.get('limit', type=int)

    projects = ProjectService.get_published(db.session, featured_only, limit)

    return jsonify([{
        'id': p.id,
        'title': p.title,
        'slug': p.slug,
        'summary': p.summary,
        'image': p.featured_image_url,
        'live_demo': p.live_demo_url,
        'github': p.github_url,
        'skills': p.tech_stack,
        'tags': p.tag_list,
        'created_at': p.created_at.isoformat() if p.created_at else None
    } for p in projects])


@api_bp.route('/projects/<slug>')
@cache_response(timeout=3600)
def get_project(slug):
    try:
        project = ProjectService.get_by_slug(db.session, slug)
        if not project.is_published:
            return jsonify({'error': 'Project not found'}), 404

        return jsonify({
            'id': project.id,
            'title': project.title,
            'slug': project.slug,
            'summary': project.summary,
            'description': project.description,
            'image': project.featured_image_url,
            'live_demo': project.live_demo_url,
            'github': project.github_url,
            'documentation': project.documentation_url,
            'video': project.video_url,
            'skills': project.tech_stack,
            'tags': project.tag_list,
            'images': [{'url': img.image_url, 'caption': img.caption} for img in project.images],
            'created_at': project.created_at.isoformat() if project.created_at else None,
            'completion_date': project.completion_date.isoformat() if project.completion_date else None
        })
    except:
        return jsonify({'error': 'Project not found'}), 404


@api_bp.route('/skills')
@cache_response(timeout=3600)
def get_skills():
    category = request.args.get('category')
    featured_only = request.args.get('featured', 'false').lower() == 'true'

    skills = SkillService.get_skills(db.session, category, featured_only)

    return jsonify([{
        'id': s.id,
        'name': s.name,
        'category': s.category,
        'proficiency': s.proficiency_percentage,
        'level': s.proficiency_level,
        'icon': s.icon_class,
        'years': s.years_experience
    } for s in skills])


@api_bp.route('/skills/categories')
@cache_response(timeout=86400)
def get_skill_categories():
    categories = SkillService.get_categories(db.session)
    return jsonify(categories)


@api_bp.route('/experience')
@cache_response(timeout=3600)
def get_experience():
    experiences = ExperienceService.get_active(db.session)
    summary = ExperienceService.get_career_summary(db.session)

    return jsonify({
        'summary': summary,
        'experiences': [{
            'id': e.id,
            'company': e.company,
            'role': e.role,
            'location': e.location,
            'start_date': e.start_date.isoformat() if e.start_date else None,
            'end_date': e.end_date.isoformat() if e.end_date else None,
            'is_current': e.is_current,
            'duration': e.duration_display,
            'date_range': e.date_range_display,
            'description': e.description
        } for e in experiences]
    })


@api_bp.route('/education')
@cache_response(timeout=3600)
def get_education():
    education = EducationService.get_active(db.session)

    return jsonify([{
        'id': e.id,
        'institution': e.institution,
        'degree': e.degree,
        'field': e.field_of_study,
        'start_date': e.start_date.isoformat() if e.start_date else None,
        'end_date': e.end_date.isoformat() if e.end_date else None,
        'is_current': e.is_current,
        'date_range': e.date_range_display,
        'grade': e.grade_display
    } for e in education])


@api_bp.route('/certifications')
@cache_response(timeout=3600)
def get_certifications():
    certifications = CertificationService.get_active(db.session)

    return jsonify([{
        'id': c.id,
        'name': c.name,
        'issuer': c.issuer,
        'credential_id': c.credential_id,
        'credential_url': c.credential_url,
        'logo_url': c.logo_url,
        'issue_date': c.issue_date.isoformat() if c.issue_date else None,
        'expiry_date': c.expiry_date.isoformat() if c.expiry_date else None,
        'is_lifetime': c.is_lifetime,
        'is_verified': c.is_verified,
        'date_range': c.date_range_display
    } for c in certifications])


@api_bp.route('/tags')
@cache_response(timeout=3600)
def get_tags():
    tags = TagService.get_all_with_usage(db.session)
    return jsonify(tags)


# ========================================================================
# Blog
# ========================================================================

@api_bp.route('/blog')
@cache_response(timeout=900)
def get_blog_posts():
    category = request.args.get('category')
    limit = request.args.get('limit', type=int) or 20
    offset = request.args.get('offset', type=int) or 0

    posts = BlogPostService.get_published(db.session, category=category, limit=limit, offset=offset)

    return jsonify([{
        'id': p.id,
        'title': p.title,
        'slug': p.slug,
        'excerpt': p.excerpt,
        'image': p.featured_image_url,
        'category': p.category,
        'tags': p.tag_list,
        'is_featured': p.is_featured,
        'view_count': p.view_count,
        'read_time': p.estimated_read_time,
        'author': p.author.username if p.author else None,
        'published_at': p.published_at.isoformat() if p.published_at else None
    } for p in posts])


@api_bp.route('/blog/<slug>')
@cache_response(timeout=1800)
def get_blog_post(slug):
    post = BlogPostService.get_by_slug(db.session, slug, published_only=True)
    if post is None:
        return jsonify({'error': 'Post not found'}), 404

    return jsonify(post.to_dict())


@api_bp.route('/blog/<slug>/comments')
@cache_response(timeout=300)
def get_blog_comments(slug):
    post = BlogPostService.get_by_slug(db.session, slug, published_only=True)
    if post is None:
        return jsonify({'error': 'Post not found'}), 404

    comments = BlogCommentService.get_for_post(db.session, post.id, approved_only=True)
    return jsonify([c.to_dict() for c in comments])


@api_bp.route('/blog/<slug>/comments', methods=['POST'])
@rate_limit(max_requests=5, window=3600)
def post_blog_comment(slug):
    post = BlogPostService.get_by_slug(db.session, slug, published_only=True)
    if post is None:
        return jsonify({'error': 'Post not found'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request'}), 400

    author_name = data.get('author_name', '').strip()
    author_email = data.get('author_email', '').strip()
    content = data.get('content', '').strip()
    parent_id = data.get('parent_id')

    errors = {}
    if not author_name or len(author_name) < 2:
        errors['author_name'] = 'Name must be at least 2 characters'
    if not author_email or '@' not in author_email:
        errors['author_email'] = 'Please provide a valid email'
    if not content or len(content) < 5:
        errors['content'] = 'Comment must be at least 5 characters'

    if errors:
        return jsonify({'errors': errors}), 400

    try:
        comment = BlogCommentService.create(db.session, {
            'post_id': post.id,
            'parent_id': parent_id,
            'author_name': author_name,
            'author_email': author_email,
            'author_ip': get_client_ip(),
            'content': content,
        })
    except ValueError as exc:
        return jsonify({'errors': {'content': str(exc)}}), 400

    return jsonify({
        'success': True,
        'message': 'Comment submitted and awaiting approval',
        'id': comment.id
    })


# ========================================================================
# Testimonials
# ========================================================================

@api_bp.route('/testimonials')
@cache_response(timeout=1800)
def get_testimonials():
    featured_only = request.args.get('featured', 'false').lower() == 'true'
    limit = request.args.get('limit', type=int)
    offset = request.args.get('offset', type=int) or 0

    if featured_only:
        items = TestimonialService.get_featured(db.session, limit=limit or 6)
    else:
        items = TestimonialService.get_approved(db.session, limit=limit, offset=offset)

    return jsonify([{
        'id': t.id,
        'client_name': t.client_name,
        'client_company': t.client_company,
        'client_position': t.client_position,
        'avatar': t.client_avatar_url,
        'content': t.content,
        'rating': t.rating,
        'rating_stars': t.rating_stars,
        'is_featured': t.is_featured,
        'project': t.project_relation.title if t.project_relation else None,
        'created_at': t.created_at.isoformat() if t.created_at else None
    } for t in items])


@api_bp.route('/testimonials', methods=['POST'])
@rate_limit(max_requests=5, window=3600)
def submit_testimonial_api():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request'}), 400

    client_name = data.get('client_name', '').strip()
    content = data.get('content', '').strip()
    rating = data.get('rating')

    errors = {}
    if not client_name or len(client_name) < 2:
        errors['client_name'] = 'Name must be at least 2 characters'
    if not content or len(content) < 10:
        errors['content'] = 'Testimonial must be at least 10 characters'
    if rating is None or not isinstance(rating, int) or not (1 <= rating <= 5):
        errors['rating'] = 'Rating must be an integer between 1 and 5'

    if errors:
        return jsonify({'errors': errors}), 400

    try:
        testimonial = TestimonialService.create(db.session, {
            'client_name': client_name,
            'client_email': data.get('client_email', '').strip() or None,
            'client_company': data.get('client_company', '').strip() or None,
            'client_position': data.get('client_position', '').strip() or None,
            'content': content,
            'rating': rating,
            'project_id': data.get('project_id'),
        })
    except ValueError as exc:
        return jsonify({'errors': {'content': str(exc)}}), 400

    return jsonify({
        'success': True,
        'message': 'Testimonial submitted and awaiting approval',
        'id': testimonial.id
    })


@api_bp.route('/contact', methods=['POST'])
@rate_limit(max_requests=10, window=3600)
def submit_contact():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid request'}), 400

    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    subject = data.get('subject', '').strip()
    message = data.get('message', '').strip()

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
        return jsonify({'errors': errors}), 400

    contact_data = {
        'sender_name': name,
        'sender_email': email,
        'subject': subject,
        'message': message,
        'ip_address': get_client_ip()
    }
    ContactService.create(db.session, contact_data)

    return jsonify({
        'success': True,
        'message': 'Your message has been sent successfully'
    })


@api_bp.route('/search')
@cache_response(timeout=300)
def search():
    query = request.args.get('q', '').strip()
    if len(query) < 2:
        return jsonify({'results': []})

    search_pattern = f"%{query}%"
    results = []

    # Search projects
    projects = db.session.query(Project).filter(
        Project.status == 'published',
        (Project.title.ilike(search_pattern) |
         Project.summary.ilike(search_pattern) |
         Project.description.ilike(search_pattern))
    ).limit(10).all()

    for p in projects:
        results.append({
            'type': 'project',
            'title': p.title,
            'slug': p.slug,
            'summary': p.summary,
            'url': f'/projects/{p.slug}'
        })

    # Search skills
    skills = db.session.query(Skill).filter(
        Skill.name.ilike(search_pattern)
    ).limit(5).all()

    for s in skills:
        results.append({
            'type': 'skill',
            'title': s.name,
            'category': s.category,
            'url': '/skills'
        })

    # Search blog posts
    posts = db.session.query(BlogPost).filter(
        BlogPost.status == 'published',
        (BlogPost.title.ilike(search_pattern) |
         BlogPost.excerpt.ilike(search_pattern))
    ).limit(5).all()

    for post in posts:
        results.append({
            'type': 'blog_post',
            'title': post.title,
            'slug': post.slug,
            'summary': post.excerpt,
            'url': f'/blog/{post.slug}'
        })

    return jsonify({
        'query': query,
        'count': len(results),
        'results': results
    })


# ========================================================================
# Health Check
# ========================================================================

@api_bp.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'version': '1.0.0',
        'timestamp': datetime.utcnow().isoformat()
    })


@api_bp.route('/stats')
@cache_response(timeout=300)
def public_stats():
    return jsonify({
        'projects': db.session.query(Project).filter(Project.status == 'published').count(),
        'skills': db.session.query(Skill).count(),
        'certifications': db.session.query(Certification).filter(Certification.is_active == True).count(),
        'experiences': db.session.query(Experience).count(),
        'blog_posts': db.session.query(BlogPost).filter(BlogPost.status == 'published').count(),
        'testimonials': db.session.query(Testimonial).filter(Testimonial.status == 'approved').count()
    })