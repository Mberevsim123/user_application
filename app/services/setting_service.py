from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from app.models.setting_model import SiteSetting
from app.core.exceptions import NotFoundError
from .base_service import BaseService


class SettingService(BaseService[SiteSetting]):
    model = SiteSetting

    @classmethod
    def get_by_key(cls, db: Session, key: str) -> Optional[SiteSetting]:
        return db.query(SiteSetting).filter(SiteSetting.key == key).first()

    @classmethod
    def get_value(cls, db: Session, key: str, default: Any = None) -> Any:
        setting = cls.get_by_key(db, key)
        if not setting:
            return default
        return setting.get_value()

    @classmethod
    def set_value(cls, db: Session, key: str, value: Any,
                  value_type: str = 'string', category: str = None) -> SiteSetting:
        setting = cls.get_by_key(db, key)
        if not setting:
            setting = SiteSetting(key=key, value_type=value_type)
            if category:
                setting.category = category
            db.add(setting)

        setting.set_value(value)
        db.commit()
        db.refresh(setting)
        return setting

    @classmethod
    def get_by_category(cls, db: Session, category: str) -> Dict[str, Any]:
        settings = db.query(SiteSetting).filter(SiteSetting.category == category).all()
        return {s.key: s.get_value() for s in settings}

    @classmethod
    def get_public(cls, db: Session) -> Dict[str, Any]:
        settings = db.query(SiteSetting).filter(SiteSetting.is_public == True).all()
        return {s.key: s.get_value() for s in settings}

    @classmethod
    def delete_by_key(cls, db: Session, key: str) -> bool:
        setting = cls.get_by_key(db, key)
        if not setting:
            raise NotFoundError('SiteSetting', key)
        db.delete(setting)
        db.commit()
        return True

    @classmethod
    def get_all_grouped(cls, db: Session) -> Dict[str, Dict[str, Any]]:
        settings = db.query(SiteSetting).all()
        grouped = {}
        for s in settings:
            category = s.category or 'general'
            if category not in grouped:
                grouped[category] = {}
            grouped[category][s.key] = s.get_value()
        return grouped