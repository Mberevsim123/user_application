from typing import List, Dict, Any
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Date, Index, UniqueConstraint, CheckConstraint, \
    ForeignKey, Table
from sqlalchemy.orm import validates, relationship
from app.database.db import db
from app.utils.helpers import generate_slug, is_valid_slug, is_valid_url
from .base import TimestampMixin

# Association Tables
project_skills = Table(
    'project_skills',
    db.Model.metadata,
    Column('project_id', Integer, ForeignKey('projects.id', ondelete='CASCADE'), primary_key=True),
    Column('skill_id', Integer, ForeignKey('skills.id', ondelete='CASCADE'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow),
    Index('idx_project_skills_project', 'project_id'),
    Index('idx_project_skills_skill', 'skill_id')
)

project_tags = Table(
    'project_tags',
    db.Model.metadata,
    Column('project_id', Integer, ForeignKey('projects.id', ondelete='CASCADE'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow),
    Index('idx_project_tags_project', 'project_id'),
    Index('idx_project_tags_tag', 'tag_id')
)


class Project(db.Model, TimestampMixin):
    __tablename__ = 'projects'
    __table_args__ = (
        Index('idx_projects_slug', 'slug'),
        Index('idx_projects_status', 'status'),
        Index('idx_projects_is_featured', 'is_featured'),
        Index('idx_projects_display_order', 'display_order'),
        Index('idx_projects_created_at', 'created_at'),
        Index('idx_projects_status_featured', 'status', 'is_featured'),
        UniqueConstraint('slug', name='uq_projects_slug'),
        CheckConstraint("status IN ('draft', 'published', 'archived')",
                        name='ck_projects_status'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    title = Column(String(150), nullable=False)
    slug = Column(String(150), nullable=False, index=True)
    summary = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    featured_image_url = Column(String(500), nullable=True)
    featured_image_alt = Column(String(150), nullable=True)
    video_url = Column(String(500), nullable=True)

    live_demo_url = Column(String(500), nullable=True)
    github_url = Column(String(500), nullable=True)
    documentation_url = Column(String(500), nullable=True)

    is_featured = Column(Boolean, default=False, nullable=False, index=True)
    display_order = Column(Integer, default=0, index=True)
    status = Column(String(20), default='draft', nullable=False, index=True)
    completion_date = Column(Date, nullable=True)
    estimated_hours = Column(Integer, nullable=True)
    team_size = Column(Integer, nullable=True)
    difficulty = Column(String(20), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    skills = relationship('Skill', secondary=project_skills, lazy='dynamic')
    tags = relationship('Tag', secondary=project_tags, lazy='dynamic')
    images = relationship('ProjectImage', back_populates='project', lazy='dynamic',
                          cascade='all, delete-orphan')

    @validates('slug')
    def validate_slug(self, key: str, slug: str) -> str:
        if not slug:
            slug = generate_slug(self.title)
        if not is_valid_slug(slug):
            raise ValueError(f'Invalid slug format: {slug}')
        return slug

    @validates('title')
    def validate_title(self, key: str, title: str) -> str:
        if not title or len(title.strip()) < 3:
            raise ValueError('Title must be at least 3 characters')
        return title.strip()

    @validates('live_demo_url', 'github_url', 'documentation_url', 'video_url')
    def validate_urls(self, key: str, url: str) -> str:
        if url and not is_valid_url(url):
            raise ValueError(f'Invalid URL format for {key}: {url}')
        return url

    @property
    def tech_stack(self) -> List[str]:
        return [skill.name for skill in self.skills]

    @property
    def tag_list(self) -> List[str]:
        return [tag.name for tag in self.tags]

    @property
    def is_published(self) -> bool:
        return self.status == 'published'

    @property
    def is_completed(self) -> bool:
        return self.completion_date is not None and self.completion_date <= datetime.now().date()

    @property
    def image_count(self) -> int:
        return self.images.count()

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'title': self.title,
            'slug': self.slug,
            'summary': self.summary,
            'description': self.description,
            'featured_image': self.featured_image_url,
            'live_demo': self.live_demo_url,
            'github': self.github_url,
            'featured': self.is_featured,
            'status': self.status,
            'skills': self.tech_stack,
            'tags': self.tag_list,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self) -> str:
        return f"<Project {self.title}>"


class ProjectImage(db.Model, TimestampMixin):
    __tablename__ = 'project_images'
    __table_args__ = (
        Index('idx_project_images_project', 'project_id'),
        Index('idx_project_images_display_order', 'display_order'),
        Index('idx_project_images_is_thumbnail', 'is_thumbnail'),
        Index('idx_project_images_created_at', 'created_at'),
        Index('idx_project_images_project_order', 'project_id', 'display_order'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey('projects.id', ondelete='CASCADE'), nullable=False, index=True)
    image_url = Column(String(500), nullable=False)
    alt_text = Column(String(150), nullable=True)
    caption = Column(String(200), nullable=True)
    display_order = Column(Integer, default=0, index=True)
    is_thumbnail = Column(Boolean, default=False, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    project = relationship('Project', back_populates='images')

    @validates('image_url')
    def validate_image_url(self, key: str, url: str) -> str:
        if not is_valid_url(url):
            raise ValueError(f'Invalid image URL format: {url}')
        return url

    def __repr__(self) -> str:
        return f"<ProjectImage {self.id} for Project {self.project_id}>"