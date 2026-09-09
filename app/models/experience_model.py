from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, Date, DateTime, Index, CheckConstraint
from sqlalchemy.orm import validates
from app.database.db import db
from .base import TimestampMixin


class Experience(db.Model, TimestampMixin):
    __tablename__ = 'experiences'
    __table_args__ = (
        Index('idx_experiences_start_date', 'start_date'),
        Index('idx_experiences_is_current', 'is_current'),
        Index('idx_experiences_display_order', 'display_order'),
        Index('idx_experiences_created_at', 'created_at'),
        Index('idx_experiences_company', 'company'),
        Index('idx_experiences_current_company', 'is_current', 'company'),
        CheckConstraint('start_date <= COALESCE(end_date, CURRENT_DATE)',
                        name='ck_experiences_date_valid'),
        CheckConstraint("employment_type IN ('full-time', 'part-time', 'contract', 'internship', 'freelance')",
                        name='ck_experiences_employment_type'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    company = Column(String(100), nullable=False, index=True)
    company_logo_url = Column(String(500), nullable=True)
    company_website = Column(String(500), nullable=True)
    role = Column(String(100), nullable=False)
    location = Column(String(100), nullable=True)
    employment_type = Column(String(20), default='full-time', nullable=False)

    start_date = Column(Date, nullable=False, index=True)
    end_date = Column(Date, nullable=True)
    is_current = Column(Boolean, default=False, nullable=False, index=True)

    description = Column(Text, nullable=False)
    achievements = Column(Text, nullable=True)  # JSON encoded list
    technologies = Column(Text, nullable=True)  # JSON encoded list

    display_order = Column(Integer, default=0, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @validates('start_date', 'end_date')
    def validate_dates(self, key: str, value: Date) -> Date:
        if key == 'end_date' and value and self.start_date and value < self.start_date:
            raise ValueError('End date cannot be before start date')
        return value

    @validates('company')
    def validate_company(self, key: str, company: str) -> str:
        if not company or len(company.strip()) < 2:
            raise ValueError('Company name must be at least 2 characters')
        return company.strip()

    @property
    def duration_months(self) -> Optional[int]:
        end = self.end_date if self.end_date else datetime.now().date()
        if end and self.start_date:
            return (end.year - self.start_date.year) * 12 + (end.month - self.start_date.month)
        return None

    @property
    def duration_years(self) -> Optional[float]:
        months = self.duration_months
        return round(months / 12, 1) if months else None

    @property
    def duration_display(self) -> str:
        months = self.duration_months
        if not months:
            return 'Present'
        years = months // 12
        months_remain = months % 12
        parts = []
        if years:
            parts.append(f"{years} year{'s' if years != 1 else ''}")
        if months_remain:
            parts.append(f"{months_remain} month{'s' if months_remain != 1 else ''}")
        return ' '.join(parts) if parts else 'Present'

    @property
    def date_range_display(self) -> str:
        start = self.start_date.strftime('%B %Y') if self.start_date else ''
        end = 'Present' if self.is_current else (self.end_date.strftime('%B %Y') if self.end_date else '')
        return f"{start} - {end}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'company': self.company,
            'role': self.role,
            'location': self.location,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'is_current': self.is_current,
            'description': self.description,
            'duration': self.duration_display,
            'date_range': self.date_range_display
        }

    def __repr__(self) -> str:
        return f"<Experience {self.role} at {self.company}>"