from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.contact_model import ContactMessage
from app.core.exceptions import ValidationError
from app.utils.helpers import is_valid_email
from .base_service import BaseService


class ContactService(BaseService[ContactMessage]):
    model = ContactMessage

    @classmethod
    def create(cls, db: Session, data: Dict[str, Any]) -> ContactMessage:
        if 'sender_email' in data:
            if not is_valid_email(data['sender_email']):
                raise ValidationError('Invalid email', {'email': 'Please provide a valid email'})
            data['sender_email'] = data['sender_email'].lower()

        if 'sender_name' in data and len(data['sender_name'].strip()) < 2:
            raise ValidationError('Invalid name', {'name': 'Name must be at least 2 characters'})

        return super().create(db, data)

    @classmethod
    def get_unread(cls, db: Session, is_spam: bool = False) -> List[ContactMessage]:
        return db.query(ContactMessage).filter(
            ContactMessage.is_read == False,
            ContactMessage.is_spam == is_spam
        ).order_by(desc(ContactMessage.created_at)).all()

    @classmethod
    def get_spam(cls, db: Session) -> List[ContactMessage]:
        return db.query(ContactMessage).filter(
            ContactMessage.is_spam == True
        ).order_by(desc(ContactMessage.created_at)).all()

    @classmethod
    def get_inbox(cls, db: Session, is_spam: bool = False) -> List[ContactMessage]:
        return db.query(ContactMessage).filter(
            ContactMessage.is_spam == is_spam
        ).order_by(desc(ContactMessage.created_at)).all()

    @classmethod
    def mark_read(cls, db: Session, id: int) -> ContactMessage:
        message = cls.get_by_id(db, id)
        message.is_read = True
        db.commit()
        db.refresh(message)
        return message

    @classmethod
    def mark_spam(cls, db: Session, id: int) -> ContactMessage:
        message = cls.get_by_id(db, id)
        message.is_spam = True
        db.commit()
        db.refresh(message)
        return message

    @classmethod
    def mark_not_spam(cls, db: Session, id: int) -> ContactMessage:
        message = cls.get_by_id(db, id)
        message.is_spam = False
        db.commit()
        db.refresh(message)
        return message

    @classmethod
    def get_unread_count(cls, db: Session) -> int:
        return db.query(ContactMessage).filter(
            ContactMessage.is_read == False,
            ContactMessage.is_spam == False
        ).count()

    @classmethod
    def get_stats(cls, db: Session) -> Dict[str, int]:
        return {
            'total': db.query(ContactMessage).count(),
            'unread': cls.get_unread_count(db),
            'spam': db.query(ContactMessage).filter(ContactMessage.is_spam == True).count(),
            'read': db.query(ContactMessage).filter(
                ContactMessage.is_read == True,
                ContactMessage.is_spam == False
            ).count()
        }