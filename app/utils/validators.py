import re
from typing import Optional, Any, List
from urllib.parse import urlparse


def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_phone(phone: str) -> bool:
    """Validate phone number format"""
    if not phone:
        return True
    pattern = r'^\+?[\d\s-]{10,20}$'
    return bool(re.match(pattern, phone))


def validate_url(url: str) -> bool:
    """Validate URL format"""
    if not url:
        return True
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False


def validate_slug(slug: str) -> bool:
    """Validate slug format (lowercase alphanumeric with hyphens)"""
    pattern = r'^[a-z0-9]+(?:-[a-z0-9]+)*$'
    return bool(re.match(pattern, slug))


def validate_hex_color(color: str) -> bool:
    """Validate hex color code"""
    if not color:
        return True
    pattern = r'^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$'
    return bool(re.match(pattern, color))


def validate_file_extension(filename: str, allowed_extensions: List[str]) -> bool:
    """Validate file extension"""
    if not filename:
        return False
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


def validate_password_strength(password: str) -> dict:
    """Validate password strength and return score"""
    score = 0
    feedback = []

    if len(password) < 8:
        feedback.append("Password must be at least 8 characters")
    else:
        score += 1

    if any(c.isupper() for c in password):
        score += 1
    else:
        feedback.append("Include at least one uppercase letter")

    if any(c.islower() for c in password):
        score += 1
    else:
        feedback.append("Include at least one lowercase letter")

    if any(c.isdigit() for c in password):
        score += 1
    else:
        feedback.append("Include at least one number")

    if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
        score += 1
    else:
        feedback.append("Include at least one special character")

    strength = {
        0: "Very Weak",
        1: "Weak",
        2: "Fair",
        3: "Good",
        4: "Strong",
        5: "Very Strong"
    }

    return {
        'score': score,
        'strength': strength.get(score, "Unknown"),
        'feedback': feedback,
        'is_valid': score >= 3
    }


def sanitize_html(text: str) -> str:
    """Basic HTML sanitization"""
    import html
    return html.escape(text)


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate text to specified length"""
    if not text or len(text) <= max_length:
        return text
    return text[:max_length].rsplit(' ', 1)[0] + suffix


def is_valid_date(date_str: str, format: str = "%Y-%m-%d") -> bool:
    """Validate date string format"""
    from datetime import datetime
    try:
        datetime.strptime(date_str, format)
        return True
    except ValueError:
        return False


class Validator:
    """Validator class with caching for performance"""
    _email_regex = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    _slug_regex = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
    _phone_regex = re.compile(r'^\+?[\d\s-]{10,20}$')

    @classmethod
    def is_valid_email(cls, email: str) -> bool:
        return bool(cls._email_regex.match(email))

    @classmethod
    def is_valid_slug(cls, slug: str) -> bool:
        return bool(cls._slug_regex.match(slug))

    @classmethod
    def is_valid_phone(cls, phone: str) -> bool:
        if not phone:
            return True
        return bool(cls._phone_regex.match(phone))

    @classmethod
    def is_valid_password(cls, password: str) -> bool:
        """Check if password meets minimum requirements"""
        return validate_password_strength(password)['is_valid']