from typing import Optional, Dict, Any
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Index, UniqueConstraint, CheckConstraint, Text
from sqlalchemy.orm import validates
from app.database.db import db
from .base import TimestampMixin
from datetime import datetime


class Skill(db.Model, TimestampMixin):
    __tablename__ = 'skills'
    __table_args__ = (
        Index('idx_skills_name', 'name'),
        Index('idx_skills_category', 'category'),
        Index('idx_skills_is_featured', 'is_featured'),
        Index('idx_skills_display_order', 'display_order'),
        Index('idx_skills_proficiency', 'proficiency_percentage'),
        UniqueConstraint('name', name='uq_skills_name'),
        CheckConstraint('proficiency_percentage >= 0 AND proficiency_percentage <= 100',
                        name='ck_skills_proficiency_range'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    proficiency_percentage = Column(Integer, nullable=True)
    icon_class = Column(String(100), nullable=True)
    icon_svg = Column(Text, nullable=True)
    description = Column(String(255), nullable=True)
    display_order = Column(Integer, default=0, index=True)
    is_featured = Column(Boolean, default=False, nullable=False, index=True)
    years_experience = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @validates('proficiency_percentage')
    def validate_proficiency(self, key: str, value: int) -> int:
        if value is not None and not (0 <= value <= 100):
            raise ValueError('Proficiency must be between 0 and 100')
        return value

    @validates('name')
    def validate_name(self, key: str, name: str) -> str:
        if not name or len(name.strip()) < 2:
            raise ValueError('Skill name must be at least 2 characters')
        return name.strip()

    @property
    def proficiency_level(self) -> Optional[str]:
        if self.proficiency_percentage is None:
            return None
        if self.proficiency_percentage >= 90:
            return 'Expert'
        elif self.proficiency_percentage >= 70:
            return 'Advanced'
        elif self.proficiency_percentage >= 50:
            return 'Intermediate'
        elif self.proficiency_percentage >= 30:
            return 'Beginner'
        return 'Learning'

    @property
    def proficiency_color(self) -> str:
        if self.proficiency_percentage is None:
            return '#6c757d'
        if self.proficiency_percentage >= 90:
            return '#28a745'  # Green
        elif self.proficiency_percentage >= 70:
            return '#17a2b8'  # Teal
        elif self.proficiency_percentage >= 50:
            return '#ffc107'  # Yellow
        elif self.proficiency_percentage >= 30:
            return '#fd7e14'  # Orange
        return '#dc3545'  # Red

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'proficiency': self.proficiency_percentage,
            'level': self.proficiency_level,
            'icon': self.icon_class,
            'featured': self.is_featured,
            'years': self.years_experience
        }

    def __repr__(self) -> str:
        return f"<Skill {self.name} ({self.category})>"