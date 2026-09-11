from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from app.models.tag_model import Tag
from app.models.project_model import project_tags
from app.models.blog_model import blog_tags
from app.core.exceptions import ValidationError
from app.utils.helpers import generate_slug
from .base_service import BaseService


class TagService(BaseService[Tag]):
    model = Tag

    @classmethod
    def get_by_name(cls, db: Session, name: str) -> Optional[Tag]:
        return db.query(Tag).filter(Tag.name == name).first()

    @classmethod
    def get_by_slug(cls, db: Session, slug: str) -> Optional[Tag]:
        return db.query(Tag).filter(Tag.slug == slug).first()

    @classmethod
    def create(cls, db: Session, data: Dict[str, Any]) -> Tag:
        if 'name' in data:
            existing = cls.get_by_name(db, data['name'])
            if existing:
                raise ValidationError('Tag already exists', {'name': 'Tag name must be unique'})

            if 'slug' not in data or not data['slug']:
                data['slug'] = generate_slug(data['name'])

        return super().create(db, data)

    @classmethod
    def update(cls, db: Session, id: int, data: Dict[str, Any]) -> Tag:
        if 'name' in data:
            existing = cls.get_by_name(db, data['name'])
            if existing and existing.id != id:
                raise ValidationError('Tag already exists', {'name': 'Tag name must be unique'})

        if 'name' in data and not data.get('slug'):
            data['slug'] = generate_slug(data['name'])

        return super().update(db, id, data)

    @classmethod
    def get_or_create(cls, db: Session, name: str) -> Tag:
        tag = cls.get_by_name(db, name)
        if not tag:
            tag = cls.create(db, {'name': name})
        return tag

    @classmethod
    def _tag_usage_query(cls, db: Session, *, include_unused: bool = False):
        project_usage = (
            db.query(project_tags.c.tag_id, func.count().label('project_count'))
            .group_by(project_tags.c.tag_id)
            .subquery()
        )
        blog_usage = (
            db.query(blog_tags.c.tag_id, func.count().label('blog_count'))
            .group_by(blog_tags.c.tag_id)
            .subquery()
        )
        usage_count = (
            func.coalesce(project_usage.c.project_count, 0)
            + func.coalesce(blog_usage.c.blog_count, 0)
        ).label('usage_count')

        query = db.query(
            Tag.id,
            Tag.name,
            Tag.slug,
            Tag.color,
            usage_count
        ).outerjoin(project_usage, Tag.id == project_usage.c.tag_id) \
            .outerjoin(blog_usage, Tag.id == blog_usage.c.tag_id)

        if not include_unused:
            query = query.filter(usage_count > 0)

        return query

    @classmethod
    def get_popular_tags(cls, db: Session, limit: int = 10) -> List[Dict[str, Any]]:
        results = (
            cls._tag_usage_query(db)
            .order_by(desc('usage_count'), Tag.name.asc())
            .limit(limit)
            .all()
        )

        return [{'id': r[0], 'name': r[1], 'slug': r[2], 'color': r[3], 'usage': r[4]} for r in results]

    @classmethod
    def get_all_with_usage(cls, db: Session) -> List[Dict[str, Any]]:
        results = cls._tag_usage_query(db, include_unused=True).order_by(Tag.name).all()

        return [{'id': r[0], 'name': r[1], 'slug': r[2], 'color': r[3], 'usage': r[4]} for r in results]
