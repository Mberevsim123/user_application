from typing import Any, Optional, Dict
from sqlalchemy import Column, Integer, String, Text, DateTime, Index, UniqueConstraint, Boolean
from sqlalchemy.orm import validates
from app.database.db import db
from .base import TimestampMixin
from datetime import datetime
import re



class SiteSetting(db.Model, TimestampMixin):
    __tablename__ = 'site_settings'
    __table_args__ = (
        Index('idx_settings_key', 'key'),
        Index('idx_settings_category', 'category'),
        UniqueConstraint('key', name='uq_settings_key'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    key = Column(String(100), nullable=False, index=True)
    value = Column(Text, nullable=False)
    value_type = Column(String(20), default='string', nullable=False)
    category = Column(String(50), nullable=True, index=True)
    description = Column(String(255), nullable=True)
    is_public = Column(Boolean, default=False, nullable=False, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @validates('key')
    def validate_key(self, key: str, value: str) -> str:
        if not value or len(value.strip()) < 2:
            raise ValueError('Setting key must be at least 2 characters')
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', value):
            raise ValueError('Setting key must be alphanumeric with underscores')
        return value.strip()

    def get_value(self) -> Any:
        if self.value_type == 'int':
            return int(self.value)
        elif self.value_type == 'float':
            return float(self.value)
        elif self.value_type == 'bool':
            return self.value.lower() in ('true', '1', 'yes', 'on')
        elif self.value_type == 'json':
            import json
            return json.loads(self.value)
        elif self.value_type == 'array':
            return [item.strip() for item in self.value.split(',') if item.strip()]
        return self.value

    def set_value(self, value: Any) -> None:
        if self.value_type == 'json':
            import json
            self.value = json.dumps(value)
        elif self.value_type == 'array':
            self.value = ', '.join(str(v) for v in value)
        else:
            self.value = str(value)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'key': self.key,
            'value': self.get_value(),
            'type': self.value_type,
            'category': self.category,
            'description': self.description
        }

    def __repr__(self) -> str:
        return f"<SiteSetting {self.key}={self.value[:30]}>"