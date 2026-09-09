from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, Date, DateTime, Index, CheckConstraint
from sqlalchemy.orm import validates
from app.database.db import db
from .base import TimestampMixin


class Education(db.Model, TimestampMixin):
    __tablename__ = 'education'
    __table_args__ = (
        Index('idx_education_institution', 'institution'),
        Index('idx_education_start_date', 'start_date'),
        Index('idx_education_display_order', 'display_order'),
        Index('idx_education_created_at', 'created_at'),
        CheckConstraint('start_date <= COALESCE(end_date, CURRENT_DATE)',
                        name='ck_education_date_valid'),
        CheckConstraint("degree_level IN ('certificate', 'associate', 'bachelor', 'master', 'doctorate', 'other')",
                        name='ck_education_degree_level'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    institution = Column(String(150), nullable=False, index=True)
    institution_logo_url = Column(String(500), nullable=True)
    institution_website = Column(String(500), nullable=True)
    degree = Column(String(100), nullable=False)
    degree_level = Column(String(20), nullable=True)
    field_of_study = Column(String(100), nullable=True)

    start_date = Column(Date, nullable=False, index=True)
    end_date = Column(Date, nullable=True)
    is_current = Column(Boolean, default=False, nullable=False, index=True)

    grade = Column(String(20), nullable=True)
    grade_scale = Column(String(10), nullable=True)
    description = Column(Text, nullable=True)
    achievements = Column(Text, nullable=True)  # JSON encoded list

    display_order = Column(Integer, default=0, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @validates('start_date', 'end_date')
    def validate_dates(self, key: str, value: Date) -> Date:
        if key == 'end_date' and value and self.start_date and value < self.start_date:
            raise ValueError('End date cannot be before start date')
        return value

    @validates('institution')
    def validate_institution(self, key: str, institution: str) -> str:
        if not institution or len(institution.strip()) < 2:
            raise ValueError('Institution name must be at least 2 characters')
        return institution.strip()

    @property
    def is_completed(self) -> bool:
        return self.end_date is not None

    @property
    def date_range_display(self) -> str:
        start = self.start_date.strftime('%B %Y') if self.start_date else ''
        end = 'Present' if self.is_current else (self.end_date.strftime('%B %Y') if self.end_date else '')
        return f"{start} - {end}"

    @property
    def grade_display(self) -> str:
        if not self.grade:
            return ''
        if self.grade_scale:
            return f"{self.grade} / {self.grade_scale}"
        return self.grade

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'institution': self.institution,
            'degree': self.degree,
            'field': self.field_of_study,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'is_current': self.is_current,
            'grade': self.grade_display,
            'date_range': self.date_range_display
        }

    def __repr__(self) -> str:
        return f"<Education {self.degree} - {self.institution}>"