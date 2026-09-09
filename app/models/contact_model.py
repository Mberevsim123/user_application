from typing import Dict, Any
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Index, CheckConstraint
from sqlalchemy.orm import validates
from app.database.db import db
from app.utils.helpers import is_valid_email
from .base import TimestampMixin


class ContactMessage(db.Model, TimestampMixin):
    __tablename__ = 'contact_messages'
    __table_args__ = (
        Index('idx_contact_sender_email', 'sender_email'),
        Index('idx_contact_created_at', 'created_at'),
        Index('idx_contact_is_read', 'is_read'),
        Index('idx_contact_is_spam', 'is_spam'),
        Index('idx_contact_created_read', 'created_at', 'is_read'),
        Index('idx_contact_email_read', 'sender_email', 'is_read'),
        CheckConstraint('LENGTH(message) >= 10', name='ck_contact_message_min_length'),
        CheckConstraint('LENGTH(subject) >= 3', name='ck_contact_subject_min_length'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    sender_name = Column(String(100), nullable=False)
    sender_email = Column(String(120), nullable=False, index=True)
    subject = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    is_spam = Column(Boolean, default=False, nullable=False, index=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    referrer = Column(String(500), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @validates('sender_email')
    def validate_email(self, key: str, email: str) -> str:
        if not is_valid_email(email):
            raise ValueError(f'Invalid email format: {email}')
        return email.lower()

    @validates('sender_name')
    def validate_name(self, key: str, name: str) -> str:
        if not name or len(name.strip()) < 2:
            raise ValueError('Name must be at least 2 characters')
        return name.strip()

    @property
    def is_urgent(self) -> bool:
        keywords = ['urgent', 'asap', 'immediately', 'critical', 'emergency']
        text = (self.subject + ' ' + self.message).lower()
        return any(word in text for word in keywords)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.sender_name,
            'email': self.sender_email,
            'subject': self.subject,
            'message': self.message,
            'is_read': self.is_read,
            'is_spam': self.is_spam,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self) -> str:
        return f"<ContactMessage from {self.sender_email}>"