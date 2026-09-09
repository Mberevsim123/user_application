from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc
from app.models.education_model import Education
from app.core.exceptions import ValidationError
from .base_service import BaseService


class EducationService(BaseService[Education]):
    model = Education

    @classmethod
    def get_current(cls, db: Session) -> Optional[Education]:
        return db.query(Education).filter(Education.is_current == True).first()

    @classmethod
    def get_active(cls, db: Session) -> List[Education]:
        return db.query(Education).order_by(desc(Education.start_date)).all()

    @classmethod
    def create(cls, db: Session, data: Dict[str, Any]) -> Education:
        if data.get('is_current'):
            data['end_date'] = None

        if 'start_date' in data and 'end_date' in data and data.get('end_date'):
            if data['end_date'] < data['start_date']:
                raise ValidationError('Invalid dates', {'end_date': 'End date cannot be before start date'})

        return super().create(db, data)

    @classmethod
    def update(cls, db: Session, id: int, data: Dict[str, Any]) -> Education:
        if data.get('is_current'):
            data['end_date'] = None

        if 'start_date' in data and 'end_date' in data and data.get('end_date'):
            if data['end_date'] < data['start_date']:
                raise ValidationError('Invalid dates', {'end_date': 'End date cannot be before start date'})

        return super().update(db, id, data)

    @classmethod
    def get_education_timeline(cls, db: Session) -> List[Dict[str, Any]]:
        education = db.query(Education).order_by(desc(Education.start_date)).all()

        return [{
            'id': edu.id,
            'institution': edu.institution,
            'degree': edu.degree,
            'field': edu.field_of_study,
            'start_date': edu.start_date,
            'end_date': edu.end_date,
            'is_current': edu.is_current,
            'date_range': edu.date_range_display,
            'grade': edu.grade_display,
            'description': edu.description,
            'achievements': edu.achievements
        } for edu in education]

    @classmethod
    def get_education_summary(cls, db: Session) -> Dict[str, Any]:
        education = db.query(Education).all()
        if not education:
            return {'total': 0, 'degrees': 0, 'institutions': 0}

        institutions = set()
        degrees = set()

        for edu in education:
            institutions.add(edu.institution)
            degrees.add(edu.degree)

        return {
            'total': len(education),
            'degrees': len(degrees),
            'institutions': len(institutions),
            'current': cls.get_current(db) is not None
        }