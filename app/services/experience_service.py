from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc
from app.models.experience_model import Experience
from app.core.exceptions import ValidationError
from .base_service import BaseService


class ExperienceService(BaseService[Experience]):
    model = Experience

    @classmethod
    def get_current(cls, db: Session) -> Optional[Experience]:
        return db.query(Experience).filter(Experience.is_current == True).first()

    @classmethod
    def get_active(cls, db: Session) -> List[Experience]:
        return db.query(Experience).order_by(desc(Experience.start_date)).all()

    @classmethod
    def create(cls, db: Session, data: Dict[str, Any]) -> Experience:
        if data.get('is_current'):
            data['end_date'] = None

        if 'start_date' in data and 'end_date' in data and data.get('end_date'):
            if data['end_date'] < data['start_date']:
                raise ValidationError('Invalid dates', {'end_date': 'End date cannot be before start date'})

        return super().create(db, data)

    @classmethod
    def update(cls, db: Session, id: int, data: Dict[str, Any]) -> Experience:
        if data.get('is_current'):
            data['end_date'] = None

        if 'start_date' in data and 'end_date' in data and data.get('end_date'):
            if data['end_date'] < data['start_date']:
                raise ValidationError('Invalid dates', {'end_date': 'End date cannot be before start date'})

        return super().update(db, id, data)

    @classmethod
    def get_timeline(cls, db: Session) -> List[Dict[str, Any]]:
        experiences = db.query(Experience).order_by(desc(Experience.start_date)).all()
        timeline = []

        for exp in experiences:
            timeline.append({
                'id': exp.id,
                'company': exp.company,
                'role': exp.role,
                'location': exp.location,
                'start_date': exp.start_date,
                'end_date': exp.end_date,
                'is_current': exp.is_current,
                'duration': exp.duration_display,
                'date_range': exp.date_range_display,
                'description': exp.description,
                'technologies': exp.technologies,
                'achievements': exp.achievements
            })

        return timeline

    @classmethod
    def get_career_summary(cls, db: Session) -> Dict[str, Any]:
        experiences = db.query(Experience).all()
        if not experiences:
            return {'total_years': 0, 'companies': 0, 'roles': 0}

        total_months = 0
        companies = set()
        roles = set()

        for exp in experiences:
            companies.add(exp.company)
            roles.add(exp.role)
            if exp.duration_months:
                total_months += exp.duration_months

        return {
            'total_years': round(total_months / 12, 1),
            'companies': len(companies),
            'roles': len(roles),
            'total_experiences': len(experiences),
            'current': cls.get_current(db) is not None
        }