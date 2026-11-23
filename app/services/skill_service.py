from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc, func
from app.models.skill_model import Skill
from app.core.exceptions import ValidationError
from .base_service import BaseService


class SkillService(BaseService[Skill]):
    model = Skill

    @classmethod
    def get_by_category(cls, db: Session, category: str) -> List[Skill]:
        return db.query(Skill).filter(Skill.category == category).order_by(asc(Skill.display_order)).all()

    @classmethod
    def get_featured(cls, db: Session, limit: int = None) -> List[Skill]:
        query = db.query(Skill).filter(Skill.is_featured == True).order_by(asc(Skill.display_order))
        if limit:
            query = query.limit(limit)
        return query.all()

    @classmethod
    def get_categories(cls, db: Session) -> List[str]:
        results = db.query(Skill.category).distinct().order_by(asc(Skill.category)).all()
        return [r[0] for r in results]

    @classmethod
    def get_by_name(cls, db: Session, name: str) -> Optional[Skill]:
        return db.query(Skill).filter(Skill.name == name).first()

    @classmethod
    def create(cls, db: Session, data: Dict[str, Any]) -> Skill:
        if 'name' in data:
            existing = cls.get_by_name(db, data['name'])
            if existing:
                raise ValidationError('Skill already exists', {'name': 'Skill name must be unique'})
        return super().create(db, data)

    @classmethod
    def update(cls, db: Session, id: int, data: Dict[str, Any]) -> Skill:
        if 'name' in data:
            existing = cls.get_by_name(db, data['name'])
            if existing and existing.id != id:
                raise ValidationError('Skill already exists', {'name': 'Skill name must be unique'})
        return super().update(db, id, data)

    @classmethod
    def get_proficiency_stats(cls, db: Session) -> Dict[str, Any]:
        skills = db.query(Skill).all()
        if not skills:
            return {'total': 0, 'average': 0, 'categories': {}}

        categories = {}
        total = 0
        count = 0

        for skill in skills:
            if skill.category not in categories:
                categories[skill.category] = {'count': 0, 'total_proficiency': 0}
            categories[skill.category]['count'] += 1
            if skill.proficiency_percentage:
                categories[skill.category]['total_proficiency'] += skill.proficiency_percentage
                total += skill.proficiency_percentage
                count += 1

        for cat in categories:
            if categories[cat]['count'] > 0:
                categories[cat]['average'] = round(categories[cat]['total_proficiency'] / categories[cat]['count'], 1)

        return {
            'total': len(skills),
            'average': round(total / count, 1) if count > 0 else 0,
            'categories': categories
        }

    @classmethod
    def get_skill_cloud(cls, db: Session) -> List[Dict[str, Any]]:
        skills = db.query(Skill).order_by(asc(Skill.display_order)).all()
        return [{
            'name': s.name,
            'category': s.category,
            'proficiency': s.proficiency_percentage,
            'level': s.proficiency_level,
            'years': s.years_experience,
            'icon': s.icon_class
        } for s in skills]