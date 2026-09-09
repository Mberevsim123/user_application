from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from app.models.profile_model import Profile
from app.core.exceptions import NotFoundError, ValidationError
from app.utils.helpers import is_valid_email, is_valid_phone, is_valid_url


SOCIAL_URL_FIELDS = [
    'github_url', 'linkedin_url', 'twitter_url', 'facebook_url',
    'whatsapp_url', 'instagram_url', 'youtube_url', 'website_url'
]
LOCAL_URL_FIELDS = ['avatar_url', 'resume_url']


def _is_valid_optional_url(value: str, *, allow_local: bool = False) -> bool:
    if not value:
        return True
    if allow_local and value.startswith('/'):
        return True
    return is_valid_url(value)


class ProfileService:

    @staticmethod
    def get_profile(db: Session) -> Optional[Profile]:
        return db.query(Profile).first()

    @staticmethod
    def get_or_create(db: Session) -> Profile:
        profile = db.query(Profile).first()
        if not profile:
            profile = Profile(
                full_name="Your Name",
                headline="Professional Title",
                bio="Tell your story...",
                email="admin@example.com"
            )
            db.add(profile)
            db.commit()
            db.refresh(profile)
        return profile

    @staticmethod
    def update_profile(db: Session, data: Dict[str, Any]) -> Profile:
        profile = db.query(Profile).first()
        if not profile:
            raise NotFoundError('Profile', 'No profile exists')

        if 'email' in data and data['email']:
            if not is_valid_email(data['email']):
                raise ValidationError('Invalid email format', {'email': 'Please provide a valid email'})
            data['email'] = data['email'].lower()

        if 'phone' in data and data['phone']:
            if not is_valid_phone(data['phone']):
                raise ValidationError('Invalid phone format', {'phone': 'Please provide a valid phone number'})

        url_fields = SOCIAL_URL_FIELDS + LOCAL_URL_FIELDS
        for field in SOCIAL_URL_FIELDS:
            if field in data and data[field] == '':
                data[field] = None

        for field in url_fields:
            if field in data and not _is_valid_optional_url(data[field], allow_local=field in LOCAL_URL_FIELDS):
                raise ValidationError(f'Invalid URL format for {field}', {field: 'Please provide a valid URL'})

        for key, value in data.items():
            if hasattr(profile, key) and (value is not None or key in SOCIAL_URL_FIELDS):
                setattr(profile, key, value)

        db.commit()
        db.refresh(profile)
        return profile

    @staticmethod
    def get_social_links(db: Session) -> Dict[str, Optional[str]]:
        profile = db.query(Profile).first()
        if not profile:
            return {}
        return {
            'github': profile.github_url,
            'linkedin': profile.linkedin_url,
            'twitter': profile.twitter_url,
            'facebook': profile.facebook_url,
            'whatsapp': profile.whatsapp_url,
            'instagram': profile.instagram_url,
            'youtube': profile.youtube_url,
            'website': profile.website_url
        }

    @staticmethod
    def update_social_links(db: Session, links: Dict[str, str]) -> Profile:
        profile = db.query(Profile).first()
        if not profile:
            raise NotFoundError('Profile', 'No profile exists')

        for field in SOCIAL_URL_FIELDS:
            key = field.replace('_url', '')
            if key in links:
                value = links[key].strip() if links[key] else None
                if value and not is_valid_url(value):
                    raise ValidationError(f'Invalid URL for {key}', {key: 'Please provide a valid URL'})
                setattr(profile, field, value)

        db.commit()
        db.refresh(profile)
        return profile

    @staticmethod
    def get_contact_info(db: Session) -> Dict[str, Optional[str]]:
        profile = db.query(Profile).first()
        if not profile:
            return {}
        return {
            'email': profile.email,
            'phone': profile.phone,
            'location': profile.location
        }
