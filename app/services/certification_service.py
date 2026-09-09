from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc
from app.models.certification_model import Certification
from app.core.exceptions import ValidationError
from app.utils.helpers import is_valid_url
from .base_service import BaseService


class CertificationService(BaseService[Certification]):
    model = Certification

    @classmethod
    def get_active(cls, db: Session) -> List[Certification]:
        return db.query(Certification).filter(
            Certification.is_active == True
        ).order_by(desc(Certification.issue_date)).all()

    @classmethod
    def get_by_issuer(cls, db: Session, issuer: str) -> List[Certification]:
        return db.query(Certification).filter(
            Certification.issuer == issuer
        ).order_by(desc(Certification.issue_date)).all()

    @classmethod
    def get_verified(cls, db: Session) -> List[Certification]:
        return db.query(Certification).filter(
            Certification.is_verified == True
        ).order_by(desc(Certification.issue_date)).all()

    @classmethod
    def create(cls, db: Session, data: Dict[str, Any]) -> Certification:
        if 'credential_url' in data and data['credential_url']:
            if not is_valid_url(data['credential_url']):
                raise ValidationError('Invalid URL', {'credential_url': 'Please provide a valid URL'})

        if 'logo_url' in data and data['logo_url']:
            if not is_valid_url(data['logo_url']):
                raise ValidationError('Invalid URL', {'logo_url': 'Please provide a valid URL'})

        if 'issue_date' in data and 'expiry_date' in data and data.get('expiry_date'):
            if data['expiry_date'] < data['issue_date']:
                raise ValidationError('Invalid dates', {'expiry_date': 'Expiry date cannot be before issue date'})

        return super().create(db, data)

    @classmethod
    def update(cls, db: Session, id: int, data: Dict[str, Any]) -> Certification:
        if 'credential_url' in data and data['credential_url']:
            if not is_valid_url(data['credential_url']):
                raise ValidationError('Invalid URL', {'credential_url': 'Please provide a valid URL'})

        if 'logo_url' in data and data['logo_url']:
            if not is_valid_url(data['logo_url']):
                raise ValidationError('Invalid URL', {'logo_url': 'Please provide a valid URL'})

        if 'issue_date' in data and 'expiry_date' in data and data.get('expiry_date'):
            current = cls.get_by_id(db, id)
            issue_date = data.get('issue_date') or current.issue_date
            if data['expiry_date'] < issue_date:
                raise ValidationError('Invalid dates', {'expiry_date': 'Expiry date cannot be before issue date'})

        return super().update(db, id, data)

    @classmethod
    def get_expiring_soon(cls, db: Session, days: int = 30) -> List[Certification]:
        from datetime import timedelta
        target_date = datetime.utcnow().date() + timedelta(days=days)
        return db.query(Certification).filter(
            Certification.expiry_date <= target_date,
            Certification.expiry_date >= datetime.utcnow().date(),
            Certification.is_active == True
        ).order_by(asc(Certification.expiry_date)).all()

    @classmethod
    def get_expired(cls, db: Session) -> List[Certification]:
        return db.query(Certification).filter(
            Certification.expiry_date < datetime.utcnow().date(),
            Certification.is_active == True
        ).order_by(desc(Certification.expiry_date)).all()

    @classmethod
    def get_stats(cls, db: Session) -> Dict[str, Any]:
        total = db.query(Certification).count()
        active = db.query(Certification).filter(Certification.is_active == True).count()
        verified = db.query(Certification).filter(Certification.is_verified == True).count()

        return {
            'total': total,
            'active': active,
            'verified': verified,
            'inactive': total - active
        }

    @classmethod
    def verify_certification(cls, db: Session, id: int) -> Certification:
        certification = cls.get_by_id(db, id)
        certification.is_verified = True
        certification.verified_at = datetime.utcnow()
        db.commit()
        db.refresh(certification)
        return certification

    @classmethod
    def get_timeline(cls, db: Session) -> List[Dict[str, Any]]:
        certifications = db.query(Certification).filter(
            Certification.is_active == True
        ).order_by(desc(Certification.issue_date)).all()

        return [{
            'id': c.id,
            'name': c.name,
            'issuer': c.issuer,
            'credential_id': c.credential_id,
            'issue_date': c.issue_date,
            'expiry_date': c.expiry_date,
            'is_verified': c.is_verified,
            'credential_url': c.credential_url,
            'logo_url': c.logo_url,
            'display_order': c.display_order
        } for c in certifications]