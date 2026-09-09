from datetime import datetime
from typing import Dict, Any

from sqlalchemy import (
    Column, Integer, SmallInteger, String, Text, Boolean,
    ForeignKey, Index, CheckConstraint
)
from sqlalchemy.orm import relationship, validates

from app.database.db import db
from .base import TimestampMixin


class Testimonial(db.Model, TimestampMixin):
    __tablename__ = 'testimonials'
    __table_args__ = (
        # One index per column — index=True on the Column below already
        # creates these; only keep composite/partial indexes here.
        Index('idx_testimonials_status_featured', 'status', 'is_featured'),
        CheckConstraint("status IN ('pending', 'approved', 'rejected')",
                         name='ck_testimonials_status'),
        CheckConstraint('rating >= 1 AND rating <= 5',
                         name='ck_testimonials_rating'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'},
    )

    id = Column(Integer, primary_key=True)

    client_name = Column(String(100), nullable=False)
    client_email = Column(String(120), nullable=True)
    client_company = Column(String(100), nullable=True)
    client_position = Column(String(100), nullable=True)
    client_avatar_url = Column(String(500), nullable=True)

    content = Column(Text, nullable=False)
    rating = Column(SmallInteger, nullable=False)  # no silent default of 5 — require explicit input
    status = Column(String(20), default='pending', nullable=False, index=True)
    is_featured = Column(Boolean, default=False, nullable=False, index=True)
    display_order = Column(Integer, default=0, nullable=False, index=True)

    project_id = Column(Integer, ForeignKey('projects.id', ondelete='SET NULL'), nullable=True, index=True)
    project_relation = relationship('Project', backref='testimonials')

    approved_at = Column(DateTime := db.DateTime, nullable=True)
    approved_by = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    approver = relationship('User', foreign_keys=[approved_by])

    # Let TimestampMixin own created_at/updated_at — do not redeclare here.
    # If you need a DB-side default instead of app-side, set it in the mixin:
    #   created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    #   updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    @validates('client_name')
    def validate_name(self, key: str, name: str) -> str:
        if not name or len(name.strip()) < 2:
            raise ValueError('Client name must be at least 2 characters')
        return name.strip()

    @validates('rating')
    def validate_rating(self, key: str, rating: int) -> int:
        if rating is None or not (1 <= rating <= 5):
            raise ValueError('Rating must be between 1 and 5')
        return rating

    @validates('content')
    def validate_content(self, key: str, content: str) -> str:
        if not content or len(content.strip()) < 10:
            raise ValueError('Testimonial content must be at least 10 characters')
        return content.strip()

    @property
    def is_approved(self) -> bool:
        return self.status == 'approved'

    @property
    def rating_stars(self) -> str:
        return '★' * self.rating + '☆' * (5 - self.rating)

    def approve(self, admin_id: int = None) -> None:
        self.status = 'approved'
        self.approved_at = datetime.utcnow()
        if admin_id:
            self.approved_by = admin_id

    def reject(self) -> None:
        self.status = 'rejected'

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'client_name': self.client_name,
            'client_company': self.client_company,
            'client_position': self.client_position,
            'client_avatar': self.client_avatar_url,
            'content': self.content,
            'rating': self.rating,
            'rating_stars': self.rating_stars,
            'is_featured': self.is_featured,
            'display_order': self.display_order,
            'project': self.project_relation.title if self.project_relation else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Testimonial from {self.client_name}>"