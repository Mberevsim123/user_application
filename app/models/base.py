from datetime import datetime
from typing import Optional, Any, Dict
from sqlalchemy import Column, DateTime, Integer, func
from sqlalchemy.ext.declarative import declared_attr
from app.database.db import db


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps"""

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class SoftDeleteMixin:
    """Mixin for soft delete functionality"""

    is_deleted = Column(db.Boolean, default=False, nullable=False, index=True)
    deleted_at = Column(DateTime, nullable=True)


class BaseModel(db.Model):
    """Base model with common configurations"""
    __abstract__ = True

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary"""
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}

    def update(self, data: Dict[str, Any]) -> None:
        """Update model attributes from dictionary"""
        for key, value in data.items():
            if hasattr(self, key) and value is not None:
                setattr(self, key, value)