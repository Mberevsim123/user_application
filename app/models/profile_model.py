from typing import Optional, List, Dict
from sqlalchemy import Column, Integer, String, Text, DateTime, Index, UniqueConstraint
from sqlalchemy.orm import validates
from app.database.db import db
from app.utils.helpers import is_valid_email, is_valid_phone, is_valid_url
from .base import TimestampMixin
from datetime import datetime


class Profile(db.Model, TimestampMixin):
    __tablename__ = 'profiles'
    __table_args__ = (
        Index('idx_profiles_email', 'email'),
        Index('idx_profiles_full_name', 'full_name'),
        Index('idx_profiles_updated_at', 'updated_at'),
        UniqueConstraint('email', name='uq_profiles_email'),
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    )

    id = Column(Integer, primary_key=True)
    full_name = Column(String(100), nullable=False)
    headline = Column(String(150), nullable=False)
    bio = Column(Text, nullable=False)
    email = Column(String(120), nullable=False, index=True)
    phone = Column(String(20), nullable=True)
    location = Column(String(100), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    resume_url = Column(String(500), nullable=True)

    # Social Links - Extended
    github_url = Column(String(500), nullable=True)
    linkedin_url = Column(String(500), nullable=True)
    twitter_url = Column(String(500), nullable=True)
    facebook_url = Column(String(500), nullable=True)
    whatsapp_url = Column(String(500), nullable=True)
    instagram_url = Column(String(500), nullable=True)
    youtube_url = Column(String(500), nullable=True)
    website_url = Column(String(500), nullable=True)

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, index=True)

    @validates('email')
    def validate_email(self, key: str, email: str) -> str:
        if not is_valid_email(email):
            raise ValueError(f'Invalid email format: {email}')
        return email.lower()

    @validates('phone')
    def validate_phone(self, key: str, phone: str) -> str:
        if phone and not is_valid_phone(phone):
            raise ValueError(f'Invalid phone format: {phone}')
        return phone

    @validates('github_url', 'linkedin_url', 'twitter_url', 'facebook_url',
               'whatsapp_url', 'instagram_url', 'youtube_url', 'website_url')
    def validate_url(self, key: str, url: str) -> str:
        if url and not is_valid_url(url):
            raise ValueError(f'Invalid URL format for {key}: {url}')
        return url

    @property
    def social_links(self) -> List[Dict[str, str]]:
        links = []
        social_config = [
            ('github', self.github_url, 'fab fa-github'),
            ('linkedin', self.linkedin_url, 'fab fa-linkedin'),
            ('twitter', self.twitter_url, 'fab fa-twitter'),
            ('facebook', self.facebook_url, 'fab fa-facebook'),
            ('whatsapp', self.whatsapp_url, 'fab fa-whatsapp'),
            ('instagram', self.instagram_url, 'fab fa-instagram'),
            ('youtube', self.youtube_url, 'fab fa-youtube'),
            ('website', self.website_url, 'fas fa-globe')
        ]

        for platform, url, icon in social_config:
            if url:
                links.append({
                    'platform': platform,
                    'url': url,
                    'icon': icon,
                    'label': platform.capitalize()
                })
        return links

    @property
    def has_social_links(self) -> bool:
        return len(self.social_links) > 0

    def __repr__(self) -> str:
        return f"<Profile {self.full_name}>"