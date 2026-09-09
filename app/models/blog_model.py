from datetime import datetime
from typing import List, Dict, Any

from sqlalchemy import (
    Column, Integer, SmallInteger, String, Text, Boolean, DateTime,
    ForeignKey, Index, Table, update,
)
from sqlalchemy.orm import relationship, validates, backref, object_session

from app.database.db import db
from app.utils.helpers import generate_slug, is_valid_slug, is_valid_email
from .base import TimestampMixin


blog_tags = Table(
    'blog_tags',
    db.Model.metadata,
    Column('blog_post_id', Integer, ForeignKey('blog_posts.id', ondelete='CASCADE'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow),
    Index('idx_blog_tags_blog_post', 'blog_post_id'),
    Index('idx_blog_tags_tag', 'tag_id'),
)


class BlogPost(db.Model, TimestampMixin):
    __tablename__ = 'blog_posts'
    __table_args__ = (
        # slug's uniqueness/index already comes from Column(unique=True) below —
        # no separate Index or UniqueConstraint needed.
        Index('idx_blog_posts_status_published', 'status', 'published_at'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'},
    )

    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    slug = Column(String(200), nullable=False, unique=True)
    excerpt = Column(String(500), nullable=True)
    content = Column(Text, nullable=False)
    featured_image_url = Column(String(500), nullable=True)
    featured_image_alt = Column(String(150), nullable=True)

    category = Column(String(50), nullable=True, index=True)

    status = Column(String(20), default='draft', nullable=False, index=True)
    published_at = Column(DateTime, nullable=True, index=True)

    author_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)

    is_featured = Column(Boolean, default=False, nullable=False, index=True)
    view_count = Column(Integer, default=0, nullable=False)
    read_time = Column(SmallInteger, nullable=True)  # estimated minutes, always small

    seo_title = Column(String(200), nullable=True)
    seo_description = Column(String(300), nullable=True)
    seo_keywords = Column(Text, nullable=True)

    # created_at / updated_at inherited from TimestampMixin — not redeclared here.

    author = relationship('User', backref='blog_posts')
    tags = relationship('Tag', secondary=blog_tags, lazy='dynamic')
    comments = relationship('BlogComment', back_populates='post', lazy='dynamic', cascade='all, delete-orphan')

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

    @property
    def is_published(self) -> bool:
        return self.status == 'published' and self.published_at is not None

    @property
    def tag_list(self) -> List[str]:
        return [tag.name for tag in self.tags]

    @tag_list.setter
    def tag_list(self, value: List[str]):
        from app.models.tag_model import Tag

        session = object_session(self)
        tags = []
        for name in value or []:
            if isinstance(name, Tag):
                tags.append(name)
                continue
            name = str(name).strip()
            if not name:
                continue
            tag = session.query(Tag).filter(Tag.name == name).first() if session else None
            tags.append(tag or Tag(name=name, slug=generate_slug(name)))
        self.tags = tags

    @property
    def estimated_read_time(self) -> int:
        if self.read_time:
            return self.read_time
        word_count = len(self.content.split())
        return max(1, round(word_count / 200))

    def increment_view_count(self) -> None:
        """
        Atomic, race-free increment. Issues an UPDATE ... SET view_count =
        view_count + 1 directly, instead of read-modify-write on the Python
        attribute — safe under concurrent requests.
        Caller is still responsible for db.session.commit().
        """
        db.session.execute(
            update(BlogPost)
            .where(BlogPost.id == self.id)
            .values(view_count=BlogPost.view_count + 1)
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'title': self.title,
            'slug': self.slug,
            'excerpt': self.excerpt,
            'content': self.content,
            'featured_image': self.featured_image_url,
            'category': self.category,
            'tags': self.tag_list,
            'status': self.status,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'is_featured': self.is_featured,
            'view_count': self.view_count,
            'read_time': self.estimated_read_time,
            'author': self.author.username if self.author else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<BlogPost {self.title}>"


class BlogComment(db.Model, TimestampMixin):
    __tablename__ = 'blog_comments'
    __table_args__ = (
        Index('idx_blog_comments_post_status', 'post_id', 'status'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'},
    )

    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey('blog_posts.id', ondelete='CASCADE'), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey('blog_comments.id', ondelete='CASCADE'), nullable=True)

    author_name = Column(String(100), nullable=False)
    author_email = Column(String(120), nullable=False)
    author_website = Column(String(255), nullable=True)
    author_ip = Column(String(45), nullable=True)

    content = Column(Text, nullable=False)
    # Single source of truth for moderation state — is_approved is now
    # derived below, not a separately-maintained column.
    status = Column(String(20), default='pending', nullable=False, index=True)  # pending, approved, spam, rejected
    approved_at = Column(DateTime, nullable=True)

    # created_at / updated_at inherited from TimestampMixin — not redeclared here.

    post = relationship('BlogPost', back_populates='comments')
    replies = relationship(
        'BlogComment',
        backref=backref('parent', remote_side=[id]),
        lazy='dynamic',
    )

    @validates('author_email')
    def validate_email(self, key: str, email: str) -> str:
        if not is_valid_email(email):
            raise ValueError(f'Invalid email format: {email}')
        return email.lower()

    @property
    def is_approved(self) -> bool:
        """Derived from status — never drifts out of sync."""
        return self.status == 'approved'

    @property
    def approved_replies(self) -> List['BlogComment']:
        return (
            self.replies
            .filter(BlogComment.status == 'approved')
            .order_by(BlogComment.created_at.asc())
            .all()
        )

    def approve(self) -> None:
        self.status = 'approved'
        self.approved_at = datetime.utcnow()

    def reject(self) -> None:
        self.status = 'rejected'

    def mark_spam(self) -> None:
        self.status = 'spam'

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'post_id': self.post_id,
            'author_name': self.author_name,
            'author_email': self.author_email,
            'author_website': self.author_website,
            'content': self.content,
            'status': self.status,
            'is_approved': self.is_approved,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'replies': [reply.to_dict() for reply in self.approved_replies],
        }

    def __repr__(self) -> str:
        return f"<BlogComment by {self.author_name}>"
