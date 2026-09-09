from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, Date, DateTime, Index, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import validates
from app.database.db import db
from app.utils.helpers import is_valid_url
from .base import TimestampMixin


class Certification(db.Model, TimestampMixin):
    __tablename__ = 'certifications'
    __table_args__ = (
        Index('idx_certifications_name', 'name'),
        Index('idx_certifications_issuer', 'issuer'),
        Index('idx_certifications_issue_date', 'issue_date'),
        Index('idx_certifications_expiry_date', 'expiry_date'),
        Index('idx_certifications_is_active', 'is_active'),
        Index('idx_certifications_is_verified', 'is_verified'),
        Index('idx_certifications_display_order', 'display_order'),
        Index('idx_certifications_name_issuer', 'name', 'issuer'),
        UniqueConstraint('credential_id', 'issuer', name='uq_certification_credential'),
        CheckConstraint('expiry_date IS NULL OR expiry_date >= issue_date',
                        name='ck_certification_expiry_valid'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False, index=True)
    issuer = Column(String(150), nullable=False, index=True)
    credential_id = Column(String(100), nullable=True)
    credential_url = Column(String(500), nullable=True)
    logo_url = Column(String(500), nullable=True)

    issue_date = Column(Date, nullable=False, index=True)
    expiry_date = Column(Date, nullable=True, index=True)
    is_lifetime = Column(Boolean, default=False, nullable=False)

    description = Column(Text, nullable=True)
    skills_acquired = Column(Text, nullable=True)  # JSON encoded list

    is_active = Column(Boolean, default=True, nullable=False, index=True)
    is_verified = Column(Boolean, default=False, nullable=False, index=True)
    verified_at = Column(DateTime, nullable=True)
    display_order = Column(Integer, default=0, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @validates('name')
    def validate_name(self, key: str, name: str) -> str:
        if not name or len(name.strip()) < 2:
            raise ValueError('Certification name must be at least 2 characters')
        return name.strip()

    @validates('issuer')
    def validate_issuer(self, key: str, issuer: str) -> str:
        if not issuer or len(issuer.strip()) < 2:
            raise ValueError('Issuer name must be at least 2 characters')
        return issuer.strip()

    @validates('credential_url', 'logo_url')
    def validate_urls(self, key: str, url: str) -> str:
        if url and not is_valid_url(url):
            raise ValueError(f'Invalid URL format for {key}: {url}')
        return url

    @validates('issue_date', 'expiry_date')
    def validate_dates(self, key: str, value: Date) -> Date:
        if key == 'expiry_date' and value and self.issue_date and value < self.issue_date:
            raise ValueError('Expiry date cannot be before issue date')
        return value

    @property
    def is_expired(self) -> bool:
        if self.is_lifetime or not self.expiry_date:
            return False
        return self.expiry_date < datetime.now().date()

    @property
    def is_valid(self) -> bool:
        return self.is_active and not self.is_expired

    @property
    def days_until_expiry(self) -> Optional[int]:
        if self.is_lifetime or not self.expiry_date:
            return None
        delta = self.expiry_date - datetime.now().date()
        return delta.days if delta.days >= 0 else 0

    @property
    def expiry_status(self) -> str:
        if self.is_lifetime:
            return 'lifetime'
        if not self.expiry_date:
            return 'no_expiry'
        if self.is_expired:
            return 'expired'
        days = self.days_until_expiry
        if days and days <= 30:
            return 'expiring_soon'
        return 'valid'

    @property
    def credential_display(self) -> str:
        if self.credential_id:
            return f"{self.issuer} #{self.credential_id}"
        return self.issuer

    @property
    def date_range_display(self) -> str:
        issued = self.issue_date.strftime('%B %Y') if self.issue_date else ''
        if self.is_lifetime:
            return f"{issued} - Lifetime"
        if self.expiry_date:
            return f"{issued} - {self.expiry_date.strftime('%B %Y')}"
        return issued

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'issuer': self.issuer,
            'credential_id': self.credential_id,
            'credential_url': self.credential_url,
            'logo_url': self.logo_url,
            'issue_date': self.issue_date.isoformat() if self.issue_date else None,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'is_lifetime': self.is_lifetime,
            'description': self.description,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'is_valid': self.is_valid,
            'is_expired': self.is_expired,
            'expiry_status': self.expiry_status,
            'days_until_expiry': self.days_until_expiry,
            'date_range': self.date_range_display
        }

    def __repr__(self) -> str:
        return f"<Certification {self.name} - {self.issuer}>"