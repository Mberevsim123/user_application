from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc, and_, func
from app.models.project_model import Project, ProjectImage, project_skills, project_tags
from app.models.skill_model import Skill
from app.models.tag_model import Tag
from app.core.exceptions import NotFoundError, ValidationError
from app.utils.helpers import generate_slug
from .base_service import BaseService


class ProjectService(BaseService[Project]):
    model = Project

    @classmethod
    def get_published(cls, db: Session, featured_only: bool = False, limit: int = None) -> List[Project]:
        query = db.query(Project).filter(Project.status == 'published')
        if featured_only:
            query = query.filter(Project.is_featured == True)
        query = query.order_by(asc(Project.display_order), desc(Project.created_at))
        if limit:
            query = query.limit(limit)
        return query.all()

    @classmethod
    def get_by_slug(cls, db: Session, slug: str) -> Project:
        project = db.query(Project).filter(Project.slug == slug).first()
        if not project:
            raise NotFoundError('Project', slug)
        return project

    @classmethod
    def create(cls, db: Session, data: Dict[str, Any]) -> Project:
        if 'title' in data and ('slug' not in data or not data['slug']):
            data['slug'] = generate_slug(data['title'])

        if 'slug' in data and data['slug']:
            existing = db.query(Project).filter(Project.slug == data['slug']).first()
            if existing:
                data['slug'] = f"{data['slug']}-{generate_slug(data['title'])[:4]}"

        return super().create(db, data)

    @classmethod
    def update(cls, db: Session, id: int, data: Dict[str, Any]) -> Project:
        project = cls.get_by_id(db, id)

        if 'title' in data and ('slug' not in data or not data['slug']):
            data['slug'] = generate_slug(data['title'])

        if 'slug' in data and data['slug']:
            existing = db.query(Project).filter(Project.slug == data['slug']).first()
            if existing and existing.id != id:
                data['slug'] = f"{data['slug']}-{generate_slug(data['title'])[:4]}"

        for key, value in data.items():
            if hasattr(project, key) and value is not None:
                setattr(project, key, value)

        db.commit()
        db.refresh(project)
        return project

    @classmethod
    def add_skill(cls, db: Session, project_id: int, skill_id: int) -> Project:
        project = cls.get_by_id(db, project_id)
        skill = db.query(Skill).filter(Skill.id == skill_id).first()
        if not skill:
            raise NotFoundError('Skill', skill_id)

        if skill not in project.skills:
            project.skills.append(skill)
            db.commit()
            db.refresh(project)
        return project

    @classmethod
    def remove_skill(cls, db: Session, project_id: int, skill_id: int) -> Project:
        project = cls.get_by_id(db, project_id)
        skill = db.query(Skill).filter(Skill.id == skill_id).first()
        if not skill:
            raise NotFoundError('Skill', skill_id)

        if skill in project.skills:
            project.skills.remove(skill)
            db.commit()
            db.refresh(project)
        return project

    @classmethod
    def add_tag(cls, db: Session, project_id: int, tag_id: int) -> Project:
        project = cls.get_by_id(db, project_id)
        tag = db.query(Tag).filter(Tag.id == tag_id).first()
        if not tag:
            raise NotFoundError('Tag', tag_id)

        if tag not in project.tags:
            project.tags.append(tag)
            db.commit()
            db.refresh(project)
        return project

    @classmethod
    def remove_tag(cls, db: Session, project_id: int, tag_id: int) -> Project:
        project = cls.get_by_id(db, project_id)
        tag = db.query(Tag).filter(Tag.id == tag_id).first()
        if not tag:
            raise NotFoundError('Tag', tag_id)

        if tag in project.tags:
            project.tags.remove(tag)
            db.commit()
            db.refresh(project)
        return project

    @classmethod
    def add_image(cls, db: Session, project_id: int, data: Dict[str, Any]) -> ProjectImage:
        project = cls.get_by_id(db, project_id)
        image = ProjectImage(project_id=project_id, **data)
        db.add(image)
        db.commit()
        db.refresh(image)
        return image

    @classmethod
    def remove_image(cls, db: Session, image_id: int) -> bool:
        image = db.query(ProjectImage).filter(ProjectImage.id == image_id).first()
        if not image:
            raise NotFoundError('ProjectImage', image_id)
        db.delete(image)
        db.commit()
        return True

    @classmethod
    def get_featured(cls, db: Session, limit: int = 6) -> List[Project]:
        return cls.get_published(db, featured_only=True, limit=limit)

    @classmethod
    def get_related(cls, db: Session, project_id: int, limit: int = 3) -> List[Project]:
        project = cls.get_by_id(db, project_id)
        skill_ids = [s.id for s in project.skills]

        if not skill_ids:
            return cls.get_published(db, limit=limit)

        related = db.query(Project).join(project_skills, Project.id == project_skills.c.project_id) \
            .filter(project_skills.c.skill_id.in_(skill_ids)) \
            .filter(Project.id != project_id) \
            .filter(Project.status == 'published') \
            .group_by(Project.id) \
            .order_by(desc(Project.is_featured), desc(Project.created_at)) \
            .limit(limit).all()

        return related

    @classmethod
    def get_stats(cls, db: Session) -> Dict[str, Any]:
        total = db.query(Project).count()
        published = db.query(Project).filter(Project.status == 'published').count()
        featured = db.query(Project).filter(Project.is_featured == True).count()

        return {
            'total': total,
            'published': published,
            'featured': featured,
            'draft': total - published
        }