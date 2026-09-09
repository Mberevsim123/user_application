
from sqlalchemy import Column, Integer, String, DateTime, Index, UniqueConstraint
from sqlalchemy.orm import validates
from app.database.db import db
from app.utils.helpers import generate_slug, is_valid_slug
from .base import TimestampMixin
import re
from datetime import datetime


class Tag(db.Model, TimestampMixin):
    __tablename__ = 'tags'
    __table_args__ = (
        Index('idx_tags_name', 'name'),
        Index('idx_tags_slug', 'slug'),
        UniqueConstraint('name', name='uq_tags_name'),
        UniqueConstraint('slug', name='uq_tags_slug'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, index=True)
    slug = Column(String(50), nullable=False, index=True)
    color = Column(String(7), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @validates('slug')
    def validate_slug(self, key: str, slug: str) -> str:
        if not slug:
            slug = generate_slug(self.name)
        if not is_valid_slug(slug):
            raise ValueError(f'Invalid slug format: {slug}')
        return slug

    @validates('color')
    def validate_color(self, key: str, color: str) -> str:
        if color and not re.match(r'^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$', color):
            raise ValueError(f'Invalid hex color format: {color}')
        return color

    @validates('name')
    def validate_name(self, key: str, name: str) -> str:
        if not name or len(name.strip()) < 2:
            raise ValueError('Tag name must be at least 2 characters')
        return name.strip()

    def __repr__(self) -> str:
        return f"<Tag {self.name}>"