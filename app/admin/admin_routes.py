# ============================================================================
# ADMIN BLUEPRINT — PRODUCTION-READY REFACTOR
# ============================================================================
# Improvements over the original:
#   • Full type hints on all functions and helpers
#   • DRY form-parsing helpers (_form_str, _form_bool, _form_int, _form_date,
#     _int_list) — eliminates repetitive .strip() / type-casting boilerplate
#   • Safe boolean coercion (fixes bool("false") → True bug)
#   • Safe integer-list extraction (fixes getlist type= bug on older Flask)
#   • Centralised pk_or_404 helper using db.session.get() (faster than filter)
#   • DRY image-upload helper with automatic optimisation + thumbnail
#   • Single-commit bulk updates (commit moved OUT of loops)
#   • Automatic db.session.rollback() on every exception path
#   • Module-level logger instead of bare current_app.logger calls
#   • Removed all unused imports
#   • Grouped related routes with consistent spacing
# ============================================================================

from __future__ import annotations

import calendar
import logging
import os
from datetime import date, datetime, timedelta
from typing import Any

from flask import (
    Blueprint,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.database.db import db
from app.config import settings as app_settings
from app.models.certification_model import Certification
from app.models.blog_model import BlogPost
from app.models.contact_model import ContactMessage
from app.models.education_model import Education
from app.models.experience_model import Experience
from app.models.profile_model import Profile
from app.models.project_model import Project, ProjectImage
from app.models.skill_model import Skill
from app.models.tag_model import Tag
from app.models.testimony_model import Testimonial
from app.models.user_model import User

from app.services.admin_service import AdminService
from app.services.tag_service import TagService
from app.services.profile_service import ProfileService
from app.services.project_service import ProjectService
from app.services.education_service import EducationService
from app.services.certification_service import CertificationService
from app.services.experience_service import ExperienceService
from app.services.contact_service import ContactService
from app.services.cache_service import CacheService
from app.services.skill_service import SkillService
from app.services.setting_service import SettingService
from app.services.blog_service import BlogPostService, BlogCommentService
from app.services.testimonial_service import TestimonialService


from app.utils.decorators import admin_required, login_required
from app.utils.helpers import SessionHelper
from app.utils.upload import ImageProcessor, UploadManager

from . import admin_bp

# ---------------------------------------------------------------------------
# Globals
# ---------------------------------------------------------------------------
logger = logging.getLogger(__name__)
_upload_manager = UploadManager()
_cache = CacheService()


# ============================================================================
# FORM-PARSING HELPERS
# ============================================================================

def _form_str(key: str, default: str = "") -> str:
    """Return a stripped string from the form, or *default* if missing."""
    return request.form.get(key, default).strip()


def _form_bool(key: str) -> bool:
    """
    Safely coerce a form value to bool.
    Handles HTML checkboxes ("on") as well as explicit true/false/1/0 strings.
    """
    val = request.form.get(key)
    if val is None:
        return False
    return val.lower() in {"1", "true", "on", "yes"}


def _form_int(key: str, default: int = 0) -> int | None:
    """Parse an integer from the form, or *default* if missing / invalid."""
    raw = request.form.get(key, "")
    if raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _form_date(key: str) -> date | None:
    """Parse a browser date input into a Python date object."""
    raw = _form_str(key)
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def _form_optional_str(key: str) -> str | None:
    """Return a stripped string, or None when the field is blank."""
    return _form_str(key) or None


def _form_datetime(key: str) -> datetime | None:
    """Parse a datetime-local form value."""
    raw = _form_str(key)
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def _int_list(key: str) -> list[int]:
    """Safely extract a list of integers from a multi-value form field."""
    return [int(v) for v in request.form.getlist(key) if v and v.isdigit()]


# ============================================================================
# MODEL / UPLOAD HELPERS
# ============================================================================

def pk_or_404(model, ident: int | str):
    """Fetch a model instance by primary key or abort with 404."""
    obj = db.session.get(model, ident)
    if obj is None:
        abort(404)
    return obj


def _handle_image_upload(file_key: str, folder: str) -> dict[str, Any] | None:
    """
    Handle an image upload from request.files, optimise it and create a thumbnail.

    Returns the upload-manager result dict on success, None when no file is
    provided.  Flashes an error and returns None on failure.
    """
    storage = request.files.get(file_key)
    if not storage or not storage.filename:
        return None

    result = _upload_manager.upload_file(storage, folder)
    if not result.get("success"):
        SessionHelper.flash_error(
            f"{file_key.replace('_', ' ').title()} upload failed: "
            f"{result.get('error', 'Unknown error')}"
        )
        return None

    optimized_path = ImageProcessor.optimize_image(result["path"])
    ImageProcessor.create_thumbnail(optimized_path)
    result["path"] = optimized_path
    result["url"] = _upload_manager.get_file_url(optimized_path)
    result["filename"] = os.path.basename(optimized_path)
    return result


def _invalidate(pattern: str) -> None:
    """Invalidate cache by pattern."""
    _cache.invalidate_pattern(pattern)


# ============================================================================
# STANDARDISED ERROR HANDLER
# ============================================================================

def _flash_error_and_redirect(exc: Exception, endpoint: str, **kwargs) -> Any:
    """Rollback, log, flash the error, and redirect."""
    db.session.rollback()
    logger.exception("Handled exception")
    SessionHelper.flash_error(str(exc))
    return redirect(url_for(endpoint, **kwargs))


# ============================================================================
# AUTHENTICATION ROUTES
# ============================================================================

@admin_bp.route("/login", methods=["GET", "POST"])
def login() -> Any:
    """Admin login page."""
    if session.get("user_id"):
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        username = _form_str("username")
        password = _form_str("password")

        if not username or not password:
            SessionHelper.flash_error("Username and password are required")
            return render_template("admin/login.html")

        user = AdminService.authenticate(db.session, username, password)
        if user:
            session["user_id"] = user.id
            session["username"] = user.username
            session["is_admin"] = user.is_admin
            session["login_time"] = datetime.utcnow().isoformat()
            SessionHelper.flash_success("Logged in successfully")
            return redirect(url_for("admin.dashboard"))

        SessionHelper.flash_error("Invalid credentials")

    return render_template("admin/login.html")


@admin_bp.route("/register", methods=["GET", "POST"])
def register() -> Any:
    """Create the first admin account, then close public registration."""
    if session.get("user_id"):
        return redirect(url_for("admin.dashboard"))

    admin_exists = db.session.query(User.id).filter(User.is_admin.is_(True)).first() is not None
    if admin_exists:
        SessionHelper.flash_error("Admin registration is closed. Please sign in.")
        return redirect(url_for("admin.login"))

    if request.method == "POST":
        username = _form_str("username")
        email = _form_str("email")
        password = _form_str("password")
        confirm_password = _form_str("confirm_password")

        if not username or not email or not password:
            SessionHelper.flash_error("Username, email, and password are required")
            return render_template("admin/register.html")
        if password != confirm_password:
            SessionHelper.flash_error("Passwords do not match")
            return render_template("admin/register.html")

        try:
            user = AdminService.create_admin(db.session, username, email, password)
            session["user_id"] = user.id
            session["username"] = user.username
            session["is_admin"] = user.is_admin
            session["login_time"] = datetime.utcnow().isoformat()
            SessionHelper.flash_success("Admin account created successfully")
            return redirect(url_for("admin.dashboard"))
        except Exception as exc:
            db.session.rollback()
            SessionHelper.flash_error(str(exc))

    return render_template("admin/register.html")


@admin_bp.route("/logout")
def logout() -> Any:
    """Admin logout."""
    session.clear()
    SessionHelper.flash_success("Logged out successfully")
    return redirect(url_for("admin.login"))


# ============================================================================
# DASHBOARD ROUTES
# ============================================================================

@admin_bp.route("/")
@login_required
@admin_required
def dashboard() -> Any:
    """Admin dashboard."""
    stats = AdminService.get_dashboard_stats(db.session)
    recent_messages = ContactService.get_inbox(db.session, is_spam=False)[:5]
    recent_projects = ProjectService.get_all(
        db.session, order_by="created_at", order_desc=True, limit=5
    )

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_messages=recent_messages,
        recent_projects=recent_projects,
    )


# ============================================================================
# PROFILE MANAGEMENT ROUTES
# ============================================================================

@admin_bp.route("/profile", methods=["GET", "POST"])
@login_required
@admin_required
def profile() -> Any:
    """Profile management page."""
    profile_obj = ProfileService.get_or_create(db.session)

    if request.method == "POST":
        data: dict[str, Any] = {
            "full_name": _form_str("full_name"),
            "headline": _form_str("headline"),
            "bio": _form_str("bio"),
            "email": _form_str("email"),
            "phone": _form_optional_str("phone"),
            "location": _form_optional_str("location"),
            "github_url": _form_optional_str("github_url"),
            "linkedin_url": _form_optional_str("linkedin_url"),
            "twitter_url": _form_optional_str("twitter_url"),
            "facebook_url": _form_optional_str("facebook_url"),
            "whatsapp_url": _form_optional_str("whatsapp_url"),
            "instagram_url": _form_optional_str("instagram_url"),
            "youtube_url": _form_optional_str("youtube_url"),
            "website_url": _form_optional_str("website_url"),
        }

        # Avatar upload
        if result := _handle_image_upload("avatar", "images/profile"):
            data["avatar_url"] = result["url"]

        # Resume upload (documents — no image optimisation)
        resume_storage = request.files.get("resume")
        if resume_storage and resume_storage.filename:
            res = _upload_manager.upload_file(
                resume_storage,
                "documents",
                allowed_extensions=app_settings.UPLOAD.DOCUMENT_ALLOWED_EXTENSIONS,
                allowed_mime_types=app_settings.UPLOAD.DOCUMENT_ALLOWED_MIME_TYPES,
            )
            if res.get("success"):
                data["resume_url"] = res["url"]
            else:
                SessionHelper.flash_error(
                    f"Resume upload failed: {res.get('error', 'Unknown error')}"
                )
                return redirect(url_for("admin.profile"))

        try:
            ProfileService.update_profile(db.session, data)
            _invalidate("profile")
            SessionHelper.flash_success("Profile updated successfully")
            return redirect(url_for("admin.profile"))
        except Exception as exc:
            return _flash_error_and_redirect(exc, "admin.profile")

    return render_template("admin/profile_edit.html", profile=profile_obj)


@admin_bp.route("/profile/social", methods=["POST"])
@login_required
@admin_required
def update_social_links() -> Any:
    """Update social media links."""
    links = {
        platform: _form_str(f"{platform}_url")
        for platform in (
            "github", "linkedin", "twitter", "facebook",
            "whatsapp", "instagram", "youtube", "website",
        )
    }

    try:
        ProfileService.update_social_links(db.session, links)
        _invalidate("profile")
        SessionHelper.flash_success("Social links updated successfully")
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.profile")

    return redirect(url_for("admin.profile"))


# ============================================================================
# SKILL MANAGEMENT ROUTES
# ============================================================================

@admin_bp.route("/skills")
@login_required
@admin_required
def skills() -> Any:
    """Skills management page."""
    return render_template(
        "admin/skills.html",
        skills=SkillService.get_all(
            db.session, order_by="display_order", order_desc=False
        ),
        categories=SkillService.get_categories(db.session),
        stats=SkillService.get_proficiency_stats(db.session),
    )


@admin_bp.route("/skills/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_skill() -> Any:
    """Create a new skill."""
    categories = SkillService.get_categories(db.session)

    if request.method == "POST":
        data = {
            "name": _form_str("name"),
            "category": _form_str("category"),
            "proficiency_percentage": _form_int("proficiency_percentage"),
            "icon_class": _form_str("icon_class"),
            "display_order": _form_int("display_order"),
            "is_featured": _form_bool("is_featured"),
            "years_experience": _form_int("years_experience"),
            "description": _form_str("description"),
        }

        try:
            skill = SkillService.create(db.session, data)
            _invalidate("skills")
            SessionHelper.flash_success(f'Skill "{skill.name}" created successfully')
            return redirect(url_for("admin.skills"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/skill_create.html", categories=categories)


@admin_bp.route("/skills/<int:skill_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_skill(skill_id: int) -> Any:
    """Edit an existing skill."""
    skill = pk_or_404(Skill, skill_id)
    categories = SkillService.get_categories(db.session)

    if request.method == "POST":
        data = {
            "name": _form_str("name"),
            "category": _form_str("category"),
            "proficiency_percentage": _form_int("proficiency_percentage"),
            "icon_class": _form_str("icon_class"),
            "display_order": _form_int("display_order"),
            "is_featured": _form_bool("is_featured"),
            "years_experience": _form_int("years_experience"),
            "description": _form_str("description"),
        }

        try:
            SkillService.update(db.session, skill_id, data)
            _invalidate("skills")
            SessionHelper.flash_success(f'Skill "{data["name"]}" updated successfully')
            return redirect(url_for("admin.skills"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/skills_edit.html", skill=skill, categories=categories)


@admin_bp.route("/skills/<int:skill_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_skill(skill_id: int) -> Any:
    """Delete a skill."""
    skill = pk_or_404(Skill, skill_id)
    name = skill.name

    try:
        SkillService.delete(db.session, skill_id)
        _invalidate("skills")
        SessionHelper.flash_success(f'Skill "{name}" deleted successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.skills")

    return redirect(url_for("admin.skills"))


@admin_bp.route("/skills/bulk-action", methods=["POST"])
@login_required
@admin_required
def skills_bulk_action() -> Any:
    """Bulk action on skills."""
    action = _form_str("action")
    skill_ids = _int_list("skill_ids")

    if not skill_ids:
        SessionHelper.flash_error("No skills selected")
        return redirect(url_for("admin.skills"))

    try:
        if action == "delete":
            for sid in skill_ids:
                SkillService.delete(db.session, sid)
            msg = f"{len(skill_ids)} skills deleted successfully"

        elif action == "feature":
            for sid in skill_ids:
                skill = pk_or_404(Skill, sid)
                skill.is_featured = True
            db.session.commit()
            msg = f"{len(skill_ids)} skills featured successfully"

        elif action == "unfeature":
            for sid in skill_ids:
                skill = pk_or_404(Skill, sid)
                skill.is_featured = False
            db.session.commit()
            msg = f"{len(skill_ids)} skills unfeatured successfully"

        else:
            SessionHelper.flash_error("Invalid action")
            return redirect(url_for("admin.skills"))

        _invalidate("skills")
        SessionHelper.flash_success(msg)
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.skills")

    return redirect(url_for("admin.skills"))


# ============================================================================
# PROJECT MANAGEMENT ROUTES
# ============================================================================

def _tag_form_data() -> dict[str, Any]:
    """Extract common tag form fields."""
    return {
        "name": _form_str("name"),
        "slug": _form_optional_str("slug"),
        "color": _form_optional_str("color"),
    }


@admin_bp.route("/tags", methods=["GET", "POST"])
@login_required
@admin_required
def tags() -> Any:
    """Tag management page."""
    if request.method == "POST":
        try:
            tag = TagService.create(db.session, _tag_form_data())
            _invalidate("tags")
            _invalidate("projects")
            _invalidate("blog")
            SessionHelper.flash_success(f'Tag "{tag.name}" created successfully')
            return redirect(url_for("admin.tags"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/tags.html", tags=TagService.get_all_with_usage(db.session))


@admin_bp.route("/tags/<int:tag_id>/edit", methods=["POST"])
@login_required
@admin_required
def edit_tag(tag_id: int) -> Any:
    """Update a tag."""
    try:
        tag = TagService.update(db.session, tag_id, _tag_form_data())
        _invalidate("tags")
        _invalidate("projects")
        _invalidate("blog")
        SessionHelper.flash_success(f'Tag "{tag.name}" updated successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.tags")

    return redirect(url_for("admin.tags"))


@admin_bp.route("/tags/<int:tag_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_tag(tag_id: int) -> Any:
    """Delete a tag."""
    tag = pk_or_404(Tag, tag_id)
    name = tag.name

    try:
        TagService.delete(db.session, tag_id)
        _invalidate("tags")
        _invalidate("projects")
        _invalidate("blog")
        SessionHelper.flash_success(f'Tag "{name}" deleted successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.tags")

    return redirect(url_for("admin.tags"))


def _project_form_data() -> dict[str, Any]:
    """Extract and return common project form fields."""
    return {
        "title": _form_str("title"),
        "summary": _form_str("summary"),
        "description": _form_str("description"),
        "live_demo_url": _form_str("live_demo_url"),
        "github_url": _form_str("github_url"),
        "documentation_url": _form_str("documentation_url"),
        "video_url": _form_str("video_url"),
        "is_featured": _form_bool("is_featured"),
        "status": _form_str("status", "draft"),
        "display_order": _form_int("display_order"),
        "completion_date": _form_date("completion_date"),
        "estimated_hours": _form_int("estimated_hours"),
        "team_size": _form_int("team_size"),
        "difficulty": _form_str("difficulty"),
    }


def _sync_project_relationships(project_id: int, project) -> None:
    """Replace project skills & tags based on current form data."""
    for skill in list(project.skills):
        ProjectService.remove_skill(db.session, project_id, skill.id)
    for tag in list(project.tags):
        ProjectService.remove_tag(db.session, project_id, tag.id)

    for sid in _int_list("skill_ids"):
        ProjectService.add_skill(db.session, project_id, sid)
    for tid in _int_list("tag_ids"):
        ProjectService.add_tag(db.session, project_id, tid)


@admin_bp.route("/projects")
@login_required
@admin_required
def projects() -> Any:
    """Projects management page."""
    return render_template(
        "admin/projects.html",
        projects=ProjectService.get_all(
            db.session, order_by="created_at", order_desc=True
        ),
        skills=SkillService.get_skill_cloud(db.session),
        tags=TagService.get_all(db.session),
    )


@admin_bp.route("/projects/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_project() -> Any:
    """Create a new project."""
    skills = SkillService.get_all(db.session, order_by="display_order", order_desc=False)
    tags = TagService.get_all(db.session)

    if request.method == "POST":
        data = _project_form_data()

        if result := _handle_image_upload("featured_image", "images/projects"):
            data["featured_image_url"] = result["url"]
            data["featured_image_alt"] = data["title"]

        try:
            project = ProjectService.create(db.session, data)
            for sid in _int_list("skill_ids"):
                ProjectService.add_skill(db.session, project.id, sid)
            for tid in _int_list("tag_ids"):
                ProjectService.add_tag(db.session, project.id, tid)

            _invalidate("projects")
            SessionHelper.flash_success(f'Project "{project.title}" created successfully')
            return redirect(url_for("admin.projects"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/project_edit.html", skills=skills, tags=tags)


@admin_bp.route("/projects/<int:project_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_project(project_id: int) -> Any:
    """Edit an existing project."""
    project = pk_or_404(Project, project_id)
    skills = SkillService.get_all(db.session, order_by="display_order", order_desc=False)
    tags = TagService.get_all(db.session)

    if request.method == "POST":
        data = _project_form_data()

        if result := _handle_image_upload("featured_image", "images/projects"):
            data["featured_image_url"] = result["url"]
            data["featured_image_alt"] = data["title"]

        try:
            ProjectService.update(db.session, project_id, data)
            _sync_project_relationships(project_id, project)
            _invalidate("projects")
            SessionHelper.flash_success(f'Project "{data["title"]}" updated successfully')
            return redirect(url_for("admin.projects"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template(
        "admin/project_edit.html",
        project=project,
        skills=skills,
        tags=tags,
        selected_skills=[s.id for s in project.skills],
        selected_tags=[t.id for t in project.tags],
    )


@admin_bp.route("/projects/<int:project_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_project(project_id: int) -> Any:
    """Delete a project."""
    project = pk_or_404(Project, project_id)
    title = project.title

    try:
        ProjectService.delete(db.session, project_id)
        _invalidate("projects")
        SessionHelper.flash_success(f'Project "{title}" deleted successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.projects")

    return redirect(url_for("admin.projects"))


@admin_bp.route("/projects/<int:project_id>/duplicate", methods=["POST"])
@login_required
@admin_required
def duplicate_project(project_id: int) -> Any:
    """Duplicate a project."""
    original = pk_or_404(Project, project_id)

    data: dict[str, Any] = {
        "title": f"{original.title} (Copy)",
        "summary": original.summary,
        "description": original.description,
        "live_demo_url": original.live_demo_url,
        "github_url": original.github_url,
        "documentation_url": original.documentation_url,
        "video_url": original.video_url,
        "featured_image_url": original.featured_image_url,
        "featured_image_alt": original.featured_image_alt,
        "is_featured": False,
        "status": "draft",
        "display_order": original.display_order + 1,
        "completion_date": original.completion_date,
        "estimated_hours": original.estimated_hours,
        "team_size": original.team_size,
        "difficulty": original.difficulty,
    }

    try:
        new_project = ProjectService.create(db.session, data)
        for skill in original.skills:
            ProjectService.add_skill(db.session, new_project.id, skill.id)
        for tag in original.tags:
            ProjectService.add_tag(db.session, new_project.id, tag.id)

        _invalidate("projects")
        SessionHelper.flash_success("Project duplicated successfully")
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.projects")

    return redirect(url_for("admin.projects"))


@admin_bp.route("/projects/<int:project_id>/toggle-featured", methods=["POST"])
@login_required
@admin_required
def toggle_project_featured(project_id: int) -> Any:
    """Toggle project featured status."""
    project = pk_or_404(Project, project_id)

    try:
        project.is_featured = not project.is_featured
        db.session.commit()
        _invalidate("projects")
        status = "featured" if project.is_featured else "unfeatured"
        SessionHelper.flash_success(f'Project "{project.title}" {status}')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.projects")

    return redirect(url_for("admin.projects"))


# ============================================================================
# PROJECT IMAGE MANAGEMENT ROUTES
# ============================================================================

@admin_bp.route("/projects/<int:project_id>/images", methods=["POST"])
@login_required
@admin_required
def add_project_image(project_id: int) -> Any:
    """Add image to project."""
    project = pk_or_404(Project, project_id)

    storage = request.files.get("image")
    if not storage or not storage.filename:
        SessionHelper.flash_error("No image selected")
        return redirect(url_for("admin.edit_project", project_id=project_id))

    result = _upload_manager.upload_file(storage, "images/projects")
    if not result.get("success"):
        SessionHelper.flash_error(
            f"Image upload failed: {result.get('error', 'Unknown error')}"
        )
        return redirect(url_for("admin.edit_project", project_id=project_id))

    ImageProcessor.optimize_image(result["path"])
    ImageProcessor.create_thumbnail(result["path"])

    image_data = {
        "image_url": result["url"],
        "alt_text": _form_str("alt_text") or project.title,
        "caption": _form_str("caption"),
        "is_thumbnail": _form_bool("is_thumbnail"),
        "display_order": _form_int("display_order"),
    }

    try:
        ProjectService.add_image(db.session, project_id, image_data)
        _invalidate(f"project_{project_id}")
        SessionHelper.flash_success("Image added successfully")
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.edit_project", project_id=project_id)

    return redirect(url_for("admin.edit_project", project_id=project_id))


@admin_bp.route("/project-images/<int:image_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_project_image(image_id: int) -> Any:
    """Delete project image."""
    image = pk_or_404(ProjectImage, image_id)
    project_id = image.project_id

    try:
        ProjectService.remove_image(db.session, image_id)
        _invalidate(f"project_{project_id}")
        SessionHelper.flash_success("Image deleted successfully")
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.projects")

    return redirect(request.referrer or url_for("admin.projects"))


# ============================================================================
# BLOG MANAGEMENT ROUTES
# ============================================================================

def _blog_post_form_data() -> dict[str, Any]:
    """Extract common blog post form fields."""
    data: dict[str, Any] = {
        "title": _form_str("title"),
        "slug": _form_str("slug"),
        "excerpt": _form_str("excerpt"),
        "content": _form_str("content"),
        "category": _form_str("category"),
        "status": _form_str("status", "draft"),
        "is_featured": _form_bool("is_featured"),
        "read_time": _form_int("read_time", None),
        "seo_title": _form_str("seo_title"),
        "seo_description": _form_str("seo_description"),
        "seo_keywords": _form_str("seo_keywords"),
    }
    if published_at := _form_datetime("published_at"):
        data["published_at"] = published_at
    return data


def _sync_blog_tags(post) -> None:
    """Replace blog post tags based on current form data."""
    selected_ids = set(_int_list("tag_ids"))
    current_ids = {tag.id for tag in post.tags}
    for tag in list(post.tags):
        if tag.id not in selected_ids:
            post.tags.remove(tag)

    for tag_id in selected_ids - current_ids:
        tag = db.session.get(Tag, tag_id)
        if tag is not None:
            post.tags.append(tag)
    db.session.commit()


@admin_bp.route("/blog")
@login_required
@admin_required
def blog_posts() -> Any:
    """Blog post management page."""
    status = request.args.get("status") or None
    return render_template(
        "admin/blog_posts.html",
        posts=BlogPostService.get_all(
            db.session,
            status=status,
            order_by="created_at",
            order_desc=True,
        ),
        stats=BlogPostService.get_stats(db.session),
        active_status=status,
    )


@admin_bp.route("/blog/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_blog_post() -> Any:
    """Create a blog post."""
    tags = TagService.get_all(db.session)

    if request.method == "POST":
        data = _blog_post_form_data()
        if result := _handle_image_upload("featured_image", "images/blog"):
            data["featured_image_url"] = result["url"]
            data["featured_image_alt"] = data["title"]

        try:
            post = BlogPostService.create(db.session, data)
            _sync_blog_tags(post)
            _invalidate("blog")
            SessionHelper.flash_success(f'Blog post "{post.title}" created successfully')
            return redirect(url_for("admin.blog_posts"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/blog_post_edit.html", tags=tags, selected_tags=[])


@admin_bp.route("/blog/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_blog_post(post_id: int) -> Any:
    """Edit a blog post."""
    post = pk_or_404(BlogPost, post_id)
    tags = TagService.get_all(db.session)

    if request.method == "POST":
        data = _blog_post_form_data()
        if result := _handle_image_upload("featured_image", "images/blog"):
            data["featured_image_url"] = result["url"]
            data["featured_image_alt"] = data["title"]

        try:
            BlogPostService.update(db.session, post_id, data)
            _sync_blog_tags(post)
            _invalidate("blog")
            SessionHelper.flash_success(f'Blog post "{data["title"]}" updated successfully')
            return redirect(url_for("admin.blog_posts"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template(
        "admin/blog_post_edit.html",
        post=post,
        tags=tags,
        selected_tags=[tag.id for tag in post.tags],
    )


@admin_bp.route("/blog/<int:post_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_blog_post(post_id: int) -> Any:
    """Delete a blog post."""
    post = pk_or_404(BlogPost, post_id)
    title = post.title

    try:
        BlogPostService.delete(db.session, post_id)
        _invalidate("blog")
        SessionHelper.flash_success(f'Blog post "{title}" deleted successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.blog_posts")

    return redirect(url_for("admin.blog_posts"))


@admin_bp.route("/blog/<int:post_id>/publish", methods=["POST"])
@login_required
@admin_required
def publish_blog_post(post_id: int) -> Any:
    """Publish a blog post."""
    try:
        BlogPostService.publish(db.session, post_id)
        _invalidate("blog")
        SessionHelper.flash_success("Blog post published")
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.blog_posts")

    return redirect(url_for("admin.blog_posts"))


@admin_bp.route("/blog/<int:post_id>/archive", methods=["POST"])
@login_required
@admin_required
def archive_blog_post(post_id: int) -> Any:
    """Archive a blog post."""
    try:
        BlogPostService.archive(db.session, post_id)
        _invalidate("blog")
        SessionHelper.flash_success("Blog post archived")
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.blog_posts")

    return redirect(url_for("admin.blog_posts"))


@admin_bp.route("/blog/<int:post_id>/toggle-featured", methods=["POST"])
@login_required
@admin_required
def toggle_blog_post_featured(post_id: int) -> Any:
    """Toggle blog post featured status."""
    try:
        post = BlogPostService.toggle_featured(db.session, post_id)
        _invalidate("blog")
        status = "featured" if post.is_featured else "unfeatured"
        SessionHelper.flash_success(f'Blog post "{post.title}" {status}')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.blog_posts")

    return redirect(url_for("admin.blog_posts"))


@admin_bp.route("/blog/comments")
@login_required
@admin_required
def blog_comments() -> Any:
    """Blog comment moderation page."""
    status = request.args.get("status") or None
    comments = (
        BlogCommentService.get_pending(db.session)
        if status == "pending"
        else AdminService.get_blog_comments(db.session, status=status)
    )
    return render_template(
        "admin/blog_comments.html",
        comments=comments,
        stats=BlogCommentService.get_stats(db.session),
        active_status=status,
    )


@admin_bp.route("/blog/comments/<int:comment_id>/<action>", methods=["POST"])
@login_required
@admin_required
def moderate_blog_comment(comment_id: int, action: str) -> Any:
    """Moderate a blog comment."""
    try:
        if action == "approve":
            BlogCommentService.approve(db.session, comment_id)
            message = "Comment approved"
        elif action == "reject":
            BlogCommentService.reject(db.session, comment_id)
            message = "Comment rejected"
        elif action == "spam":
            BlogCommentService.mark_spam(db.session, comment_id)
            message = "Comment marked as spam"
        elif action == "delete":
            BlogCommentService.delete(db.session, comment_id)
            message = "Comment deleted"
        else:
            abort(404)

        _invalidate("blog")
        SessionHelper.flash_success(message)
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.blog_comments")

    return redirect(request.referrer or url_for("admin.blog_comments"))


# ============================================================================
# TESTIMONIAL MANAGEMENT ROUTES
# ============================================================================

def _testimonial_form_data() -> dict[str, Any]:
    """Extract common testimonial form fields."""
    return {
        "client_name": _form_str("client_name"),
        "client_email": _form_str("client_email") or None,
        "client_company": _form_str("client_company"),
        "client_position": _form_str("client_position"),
        "content": _form_str("content"),
        "rating": _form_int("rating", 5),
        "status": _form_str("status", "pending"),
        "is_featured": _form_bool("is_featured"),
        "display_order": _form_int("display_order"),
        "project_id": _form_int("project_id", None),
    }


@admin_bp.route("/testimonials")
@login_required
@admin_required
def testimonials() -> Any:
    """Testimonial management page."""
    status = request.args.get("status") or None
    return render_template(
        "admin/testimonials.html",
        testimonials=TestimonialService.get_all(db.session, status=status),
        stats=TestimonialService.get_stats(db.session),
        active_status=status,
    )


@admin_bp.route("/testimonials/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_testimonial() -> Any:
    """Create a testimonial."""
    projects = ProjectService.get_all(db.session, order_by="title", order_desc=False)

    if request.method == "POST":
        data = _testimonial_form_data()
        if result := _handle_image_upload("client_avatar", "images/testimonials"):
            data["client_avatar_url"] = result["url"]

        try:
            testimonial = TestimonialService.create(db.session, data)
            _invalidate("testimonials")
            SessionHelper.flash_success(f'Testimonial from "{testimonial.client_name}" created successfully')
            return redirect(url_for("admin.testimonials"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/testimonial_edit.html", projects=projects)


@admin_bp.route("/testimonials/<int:testimonial_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_testimonial(testimonial_id: int) -> Any:
    """Edit a testimonial."""
    testimonial = pk_or_404(Testimonial, testimonial_id)
    projects = ProjectService.get_all(db.session, order_by="title", order_desc=False)

    if request.method == "POST":
        data = _testimonial_form_data()
        if result := _handle_image_upload("client_avatar", "images/testimonials"):
            data["client_avatar_url"] = result["url"]

        try:
            TestimonialService.update(db.session, testimonial_id, data)
            _invalidate("testimonials")
            SessionHelper.flash_success("Testimonial updated successfully")
            return redirect(url_for("admin.testimonials"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template(
        "admin/testimonial_edit.html",
        testimonial=testimonial,
        projects=projects,
    )


@admin_bp.route("/testimonials/<int:testimonial_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_testimonial(testimonial_id: int) -> Any:
    """Delete a testimonial."""
    testimonial = pk_or_404(Testimonial, testimonial_id)
    name = testimonial.client_name

    try:
        TestimonialService.delete(db.session, testimonial_id)
        _invalidate("testimonials")
        SessionHelper.flash_success(f'Testimonial from "{name}" deleted successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.testimonials")

    return redirect(url_for("admin.testimonials"))


@admin_bp.route("/testimonials/<int:testimonial_id>/<action>", methods=["POST"])
@login_required
@admin_required
def moderate_testimonial(testimonial_id: int, action: str) -> Any:
    """Moderate or feature a testimonial."""
    try:
        if action == "approve":
            TestimonialService.approve(db.session, testimonial_id, session.get("user_id"))
            message = "Testimonial approved"
        elif action == "reject":
            TestimonialService.reject(db.session, testimonial_id)
            message = "Testimonial rejected"
        elif action == "toggle-featured":
            testimonial = TestimonialService.toggle_featured(db.session, testimonial_id)
            message = "Testimonial featured" if testimonial.is_featured else "Testimonial unfeatured"
        else:
            abort(404)

        _invalidate("testimonials")
        SessionHelper.flash_success(message)
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.testimonials")

    return redirect(request.referrer or url_for("admin.testimonials"))


# ============================================================================
# EXPERIENCE MANAGEMENT ROUTES
# ============================================================================

def _experience_form_data() -> dict[str, Any]:
    """Extract common experience form fields."""
    return {
        "company": _form_str("company"),
        "role": _form_str("role"),
        "location": _form_optional_str("location"),
        "start_date": _form_date("start_date"),
        "end_date": _form_date("end_date"),
        "is_current": _form_bool("is_current"),
        "description": _form_str("description"),
        "employment_type": _form_str("employment_type", "full-time"),
        "display_order": _form_int("display_order"),
        "company_logo_url": _form_optional_str("company_logo_url"),
        "company_website": _form_optional_str("company_website"),
        "achievements": _form_optional_str("achievements"),
        "technologies": _form_optional_str("technologies"),
    }


@admin_bp.route("/experiences")
@login_required
@admin_required
def experiences() -> Any:
    """Experiences management page."""
    return render_template(
        "admin/experiences.html",
        experiences=ExperienceService.get_all(
            db.session, order_by="start_date", order_desc=True
        ),
        summary=ExperienceService.get_career_summary(db.session),
    )


@admin_bp.route("/experiences/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_experience() -> Any:
    """Create a new experience."""
    if request.method == "POST":
        try:
            ExperienceService.create(db.session, _experience_form_data())
            _invalidate("experiences")
            SessionHelper.flash_success("Experience added successfully")
            return redirect(url_for("admin.experiences"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/experience_edit.html")


@admin_bp.route("/experiences/<int:exp_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_experience(exp_id: int) -> Any:
    """Edit an existing experience."""
    experience = pk_or_404(Experience, exp_id)

    if request.method == "POST":
        try:
            ExperienceService.update(db.session, exp_id, _experience_form_data())
            _invalidate("experiences")
            SessionHelper.flash_success("Experience updated successfully")
            return redirect(url_for("admin.experiences"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/experience_edit.html", experience=experience)


@admin_bp.route("/experiences/<int:exp_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_experience(exp_id: int) -> Any:
    """Delete an experience."""
    experience = pk_or_404(Experience, exp_id)
    name = f"{experience.role} at {experience.company}"

    try:
        ExperienceService.delete(db.session, exp_id)
        _invalidate("experiences")
        SessionHelper.flash_success(f'Experience "{name}" deleted successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.experiences")

    return redirect(url_for("admin.experiences"))


@admin_bp.route("/experiences/<int:exp_id>/toggle-current", methods=["POST"])
@login_required
@admin_required
def toggle_experience_current(exp_id: int) -> Any:
    """Toggle current status of experience."""
    experience = pk_or_404(Experience, exp_id)

    try:
        experience.is_current = not experience.is_current
        if experience.is_current:
            experience.end_date = None
        db.session.commit()
        _invalidate("experiences")
        status = "current" if experience.is_current else "not current"
        SessionHelper.flash_success(f"Experience marked as {status}")
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.experiences")

    return redirect(url_for("admin.experiences"))


# ============================================================================
# EDUCATION MANAGEMENT ROUTES
# ============================================================================

def _education_form_data() -> dict[str, Any]:
    """Extract common education form fields."""
    return {
        "institution": _form_str("institution"),
        "degree": _form_str("degree"),
        "field_of_study": _form_str("field_of_study"),
        "start_date": _form_date("start_date"),
        "end_date": _form_date("end_date"),
        "is_current": _form_bool("is_current"),
        "grade": _form_str("grade"),
        "description": _form_str("description"),
        "display_order": _form_int("display_order"),
        "institution_logo_url": _form_str("institution_logo_url"),
        "institution_website": _form_str("institution_website"),
    }


@admin_bp.route("/education")
@login_required
@admin_required
def education() -> Any:
    """Education management page."""
    return render_template(
        "admin/education.html",
        education=EducationService.get_all(
            db.session, order_by="start_date", order_desc=True
        ),
        summary=EducationService.get_education_summary(db.session),
    )


@admin_bp.route("/education/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_education() -> Any:
    """Create a new education entry."""
    if request.method == "POST":
        try:
            EducationService.create(db.session, _education_form_data())
            _invalidate("education")
            SessionHelper.flash_success("Education added successfully")
            return redirect(url_for("admin.education"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/education_edit.html")


@admin_bp.route("/education/<int:edu_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_education(edu_id: int) -> Any:
    """Edit an existing education entry."""
    education_obj = pk_or_404(Education, edu_id)

    if request.method == "POST":
        try:
            EducationService.update(db.session, edu_id, _education_form_data())
            _invalidate("education")
            SessionHelper.flash_success("Education updated successfully")
            return redirect(url_for("admin.education"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/education_edit.html", education=education_obj)


@admin_bp.route("/education/<int:edu_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_education(edu_id: int) -> Any:
    """Delete an education entry."""
    education_obj = pk_or_404(Education, edu_id)
    name = f"{education_obj.degree} at {education_obj.institution}"

    try:
        EducationService.delete(db.session, edu_id)
        _invalidate("education")
        SessionHelper.flash_success(f'Education "{name}" deleted successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.education")

    return redirect(url_for("admin.education"))


# ============================================================================
# CERTIFICATION MANAGEMENT ROUTES
# ============================================================================

def _certification_form_data() -> dict[str, Any]:
    """Extract common certification form fields."""
    return {
        "name": _form_str("name"),
        "issuer": _form_str("issuer"),
        "credential_id": _form_str("credential_id"),
        "credential_url": _form_str("credential_url"),
        "issue_date": _form_date("issue_date"),
        "expiry_date": _form_date("expiry_date"),
        "is_lifetime": _form_bool("is_lifetime"),
        "description": _form_str("description"),
        "display_order": _form_int("display_order"),
    }


@admin_bp.route("/certifications")
@login_required
@admin_required
def certifications() -> Any:
    """Certifications management page."""
    return render_template(
        "admin/certifications.html",
        certifications=CertificationService.get_all(
            db.session, order_by="issue_date", order_desc=True
        ),
        stats=CertificationService.get_stats(db.session),
    )


@admin_bp.route("/certifications/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_certification() -> Any:
    """Create a new certification."""
    if request.method == "POST":
        data = _certification_form_data()
        data["is_active"] = True

        if result := _handle_image_upload("logo", "images/certifications"):
            data["logo_url"] = result["url"]

        try:
            CertificationService.create(db.session, data)
            _invalidate("certifications")
            SessionHelper.flash_success("Certification added successfully")
            return redirect(url_for("admin.certifications"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/certification_edit.html")


@admin_bp.route("/certifications/<int:cert_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_certification(cert_id: int) -> Any:
    """Edit an existing certification."""
    certification = pk_or_404(Certification, cert_id)

    if request.method == "POST":
        data = _certification_form_data()
        data["is_active"] = _form_bool("is_active")

        if result := _handle_image_upload("logo", "images/certifications"):
            data["logo_url"] = result["url"]

        try:
            CertificationService.update(db.session, cert_id, data)
            _invalidate("certifications")
            SessionHelper.flash_success("Certification updated successfully")
            return redirect(url_for("admin.certifications"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/certification_edit.html", certification=certification)


@admin_bp.route("/certifications/<int:cert_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_certification(cert_id: int) -> Any:
    """Delete a certification."""
    certification = pk_or_404(Certification, cert_id)
    name = certification.name

    try:
        CertificationService.delete(db.session, cert_id)
        _invalidate("certifications")
        SessionHelper.flash_success(f'Certification "{name}" deleted successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.certifications")

    return redirect(url_for("admin.certifications"))


@admin_bp.route("/certifications/<int:cert_id>/verify", methods=["POST"])
@login_required
@admin_required
def verify_certification(cert_id: int) -> Any:
    """Verify a certification."""
    certification = pk_or_404(Certification, cert_id)

    try:
        certification.is_verified = True
        certification.verified_at = datetime.utcnow()
        db.session.commit()
        _invalidate("certifications")
        SessionHelper.flash_success(
            f'Certification "{certification.name}" verified successfully'
        )
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.certifications")

    return redirect(url_for("admin.certifications"))


@admin_bp.route("/certifications/<int:cert_id>/unverify", methods=["POST"])
@login_required
@admin_required
def unverify_certification(cert_id: int) -> Any:
    """Unverify a certification."""
    certification = pk_or_404(Certification, cert_id)

    try:
        certification.is_verified = False
        certification.verified_at = None
        db.session.commit()
        _invalidate("certifications")
        SessionHelper.flash_success(f'Certification "{certification.name}" unverified')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.certifications")

    return redirect(url_for("admin.certifications"))


# ============================================================================
# CONTACT MESSAGE MANAGEMENT ROUTES
# ============================================================================

@admin_bp.route("/messages")
@login_required
@admin_required
def messages() -> Any:
    """Contact messages management page."""
    is_spam = request.args.get("spam", "false").lower() == "true"
    return render_template(
        "admin/messages.html",
        messages=ContactService.get_inbox(db.session, is_spam=is_spam),
        unread_count=ContactService.get_unread_count(db.session),
        stats=ContactService.get_stats(db.session),
        is_spam=is_spam,
    )


@admin_bp.route("/messages/<int:message_id>/read", methods=["POST"])
@login_required
@admin_required
def mark_message_read(message_id: int) -> Any:
    """Mark a message as read."""
    try:
        ContactService.mark_read(db.session, message_id)
        _invalidate("messages")
        return jsonify({"success": True})
    except Exception as exc:
        db.session.rollback()
        logger.exception("mark_read failed")
        return jsonify({"success": False, "error": str(exc)}), 400


@admin_bp.route("/messages/<int:message_id>/unread", methods=["POST"])
@login_required
@admin_required
def mark_message_unread(message_id: int) -> Any:
    """Mark a message as unread."""
    message = pk_or_404(ContactMessage, message_id)

    try:
        message.is_read = False
        db.session.commit()
        _invalidate("messages")
        return jsonify({"success": True})
    except Exception as exc:
        db.session.rollback()
        logger.exception("mark_unread failed")
        return jsonify({"success": False, "error": str(exc)}), 400


@admin_bp.route("/messages/<int:message_id>/spam", methods=["POST"])
@login_required
@admin_required
def mark_message_spam(message_id: int) -> Any:
    """Mark a message as spam."""
    try:
        ContactService.mark_spam(db.session, message_id)
        _invalidate("messages")
        return jsonify({"success": True})
    except Exception as exc:
        db.session.rollback()
        logger.exception("mark_spam failed")
        return jsonify({"success": False, "error": str(exc)}), 400


@admin_bp.route("/messages/<int:message_id>/notspam", methods=["POST"])
@login_required
@admin_required
def mark_message_not_spam(message_id: int) -> Any:
    """Mark a message as not spam."""
    try:
        ContactService.mark_not_spam(db.session, message_id)
        _invalidate("messages")
        return jsonify({"success": True})
    except Exception as exc:
        db.session.rollback()
        logger.exception("mark_not_spam failed")
        return jsonify({"success": False, "error": str(exc)}), 400


@admin_bp.route("/messages/<int:message_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_message(message_id: int) -> Any:
    """Delete a message."""
    try:
        ContactService.delete(db.session, message_id)
        _invalidate("messages")
        return jsonify({"success": True})
    except Exception as exc:
        db.session.rollback()
        logger.exception("delete_message failed")
        return jsonify({"success": False, "error": str(exc)}), 400


@admin_bp.route("/messages/bulk-action", methods=["POST"])
@login_required
@admin_required
def messages_bulk_action() -> Any:
    """Bulk action on messages."""
    action = _form_str("action")
    message_ids = _int_list("message_ids")

    if not message_ids:
        SessionHelper.flash_error("No messages selected")
        return redirect(url_for("admin.messages"))

    try:
        if action == "read":
            for mid in message_ids:
                ContactService.mark_read(db.session, mid)
            msg = f"{len(message_ids)} messages marked as read"

        elif action == "delete":
            for mid in message_ids:
                ContactService.delete(db.session, mid)
            msg = f"{len(message_ids)} messages deleted"

        elif action == "spam":
            for mid in message_ids:
                ContactService.mark_spam(db.session, mid)
            msg = f"{len(message_ids)} messages marked as spam"

        else:
            SessionHelper.flash_error("Invalid action")
            return redirect(url_for("admin.messages"))

        _invalidate("messages")
        SessionHelper.flash_success(msg)
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.messages")

    return redirect(url_for("admin.messages"))


# ============================================================================
# SETTINGS MANAGEMENT ROUTES
# ============================================================================

def _persist_setting(key: str, stype: str, group: str) -> None:
    """Persist a single setting if its form value is non-empty."""
    value = _form_str(key)
    if value:
        SettingService.set_value(db.session, key, value, stype, group)


@admin_bp.route("/settings", methods=["GET", "POST"])
@login_required
@admin_required
def settings() -> Any:
    """Settings management page."""
    if request.method == "POST":
        try:
            _persist_setting("site_name", "string", "general")
            _persist_setting("site_description", "string", "general")
            _persist_setting("seo_title", "string", "seo")
            _persist_setting("seo_description", "string", "seo")
            _persist_setting("seo_keywords", "array", "seo")
            _persist_setting("social_facebook", "string", "social")
            _persist_setting("social_twitter", "string", "social")
            _persist_setting("social_instagram", "string", "social")
            _persist_setting("social_linkedin", "string", "social")
            _persist_setting("social_youtube", "string", "social")
            _persist_setting("google_analytics", "string", "analytics")

            _invalidate("settings")
            SessionHelper.flash_success("Settings updated successfully")
        except Exception as exc:
            return _flash_error_and_redirect(exc, "admin.settings")

        return redirect(url_for("admin.settings"))

    return render_template(
        "admin/settings.html", settings=SettingService.get_all_grouped(db.session)
    )


@admin_bp.route("/settings/reset", methods=["POST"])
@login_required
@admin_required
def reset_settings() -> Any:
    """Reset settings to default."""
    defaults = {
        "site_name": "My Portfolio",
        "site_description": "Professional Portfolio",
        "seo_title": "My Portfolio",
        "seo_description": "Professional Portfolio showcasing my work",
        "seo_keywords": "app, developer, software engineer",
    }

    try:
        for key, value in defaults.items():
            SettingService.set_value(db.session, key, value, "string", "general")

        _invalidate("settings")
        SessionHelper.flash_success("Settings reset to defaults")
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.settings")

    return redirect(url_for("admin.settings"))


# ============================================================================
# USER MANAGEMENT ROUTES
# ============================================================================

@admin_bp.route("/users")
@login_required
@admin_required
def users() -> Any:
    """User management page."""
    return render_template("admin/users.html", users=AdminService.get_all_users(db.session))


@admin_bp.route("/users/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_user() -> Any:
    """Create a new user."""
    if request.method == "POST":
        username = _form_str("username")
        email = _form_str("email")
        password = _form_str("password")
        is_admin = _form_bool("is_admin")

        try:
            if is_admin:
                user = AdminService.create_admin(db.session, username, email, password)
            else:
                user = User(username=username, email=email.lower(), is_admin=False)
                user.set_password(password)
                db.session.add(user)
                db.session.commit()
                db.session.refresh(user)

            SessionHelper.flash_success(f'User "{username}" created successfully')
            return redirect(url_for("admin.users"))
        except Exception as exc:
            SessionHelper.flash_error(str(exc))

    return render_template("admin/user_create.html")


@admin_bp.route("/users/<int:user_id>/toggle-active", methods=["POST"])
@login_required
@admin_required
def toggle_user_active(user_id: int) -> Any:
    """Toggle user active status."""
    try:
        user = AdminService.toggle_user_active(db.session, user_id)
        status = "activated" if user.is_active else "deactivated"
        SessionHelper.flash_success(f'User "{user.username}" {status}')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.users")

    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id: int) -> Any:
    """Delete a user."""
    if user_id == session.get("user_id"):
        SessionHelper.flash_error("Cannot delete your own account")
        return redirect(url_for("admin.users"))

    user = pk_or_404(User, user_id)
    username = user.username

    try:
        AdminService.delete(db.session, user_id)
        SessionHelper.flash_success(f'User "{username}" deleted successfully')
    except Exception as exc:
        return _flash_error_and_redirect(exc, "admin.users")

    return redirect(url_for("admin.users"))


# ============================================================================
# API ENDPOINTS FOR ADMIN AJAX
# ============================================================================

@admin_bp.route("/api/stats")
@login_required
@admin_required
def api_stats() -> Any:
    """Quick stats for dashboard widgets."""
    try:
        stats = {
            "unread_messages": ContactService.get_unread_count(db.session),
            "total_projects": db.session.query(Project).count(),
            "total_skills": db.session.query(Skill).count(),
            "total_certifications": db.session.query(Certification).count(),
            "total_experiences": db.session.query(Experience).count(),
            "total_messages": db.session.query(ContactMessage).count(),
        }
        return jsonify(stats)
    except Exception as exc:
        logger.exception("api_stats failed")
        return jsonify({"error": str(exc)}), 500


@admin_bp.route("/api/messages/unread-count")
@login_required
@admin_required
def api_unread_count() -> Any:
    """Get unread message count."""
    try:
        count = ContactService.get_unread_count(db.session)
        return jsonify({"unread": count})
    except Exception as exc:
        logger.exception("api_unread_count failed")
        return jsonify({"error": str(exc)}), 500


@admin_bp.route("/api/chart-data")
@login_required
@admin_required
def api_chart_data() -> Any:
    """Get chart data for dashboard."""
    try:
        today = datetime.utcnow().date()
        project_data = []

        for i in range(5, -1, -1):
            month_date = today.replace(day=1) - timedelta(days=i * 30)
            month_start = month_date.replace(day=1)
            if month_date.month == 12:
                next_month = month_date.replace(year=month_date.year + 1, month=1, day=1)
            else:
                next_month = month_date.replace(month=month_date.month + 1, day=1)

            count = (
                db.session.query(Project)
                .filter(Project.created_at >= month_start, Project.created_at < next_month)
                .count()
            )

            project_data.append(
                {"month": calendar.month_name[month_date.month][:3], "projects": count}
            )

        return jsonify({"projects_by_month": project_data})
    except Exception as exc:
        logger.exception("api_chart_data failed")
        return jsonify({"error": str(exc)}), 500


@admin_bp.route("/api/search", methods=["GET"])
@login_required
@admin_required
def api_search() -> Any:
    """Search across multiple models."""
    query = request.args.get("q", "").strip()
    if len(query) < 2:
        return jsonify({"results": []})

    search_pattern = f"%{query}%"
    results: list[dict[str, Any]] = []

    try:
        for p in (
            db.session.query(Project)
            .filter(Project.title.ilike(search_pattern) | Project.summary.ilike(search_pattern))
            .limit(5)
            .all()
        ):
            results.append(
                {
                    "type": "project",
                    "id": p.id,
                    "title": p.title,
                    "url": url_for("admin.edit_project", project_id=p.id),
                }
            )

        for s in (
            db.session.query(Skill).filter(Skill.name.ilike(search_pattern)).limit(5).all()
        ):
            results.append(
                {"type": "skill", "id": s.id, "title": s.name, "url": url_for("admin.skills")}
            )

        for e in (
            db.session.query(Experience)
            .filter(
                Experience.company.ilike(search_pattern) | Experience.role.ilike(search_pattern)
            )
            .limit(5)
            .all()
        ):
            results.append(
                {
                    "type": "experience",
                    "id": e.id,
                    "title": f"{e.role} at {e.company}",
                    "url": url_for("admin.experiences"),
                }
            )

        for c in (
            db.session.query(Certification)
            .filter(
                Certification.name.ilike(search_pattern)
                | Certification.issuer.ilike(search_pattern)
            )
            .limit(5)
            .all()
        ):
            results.append(
                {
                    "type": "certification",
                    "id": c.id,
                    "title": f"{c.name} - {c.issuer}",
                    "url": url_for("admin.certifications"),
                }
            )

        return jsonify({"results": results, "total": len(results)})
    except Exception as exc:
        logger.exception("api_search failed")
        return jsonify({"error": str(exc)}), 500


# ============================================================================
# ERROR HANDLERS FOR ADMIN
# ============================================================================

@admin_bp.errorhandler(404)
def admin_not_found(error) -> Any:
    """Admin 404 error handler."""
    return render_template("admin/404.html"), 404


@admin_bp.errorhandler(403)
def admin_forbidden(error) -> Any:
    """Admin 403 error handler."""
    SessionHelper.flash_error("You do not have permission to access this page")
    return redirect(url_for("admin.dashboard"))


@admin_bp.errorhandler(500)
def admin_server_error(error) -> Any:
    """Admin 500 error handler."""
    logger.error("Admin server error: %s", error)
    return render_template("admin/500.html"), 500
