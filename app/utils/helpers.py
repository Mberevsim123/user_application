"""
Helper utilities for common operations across the application.
Provides reusable helper functions for various tasks.
"""

import os
import re
import json
import hashlib
import secrets
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from decimal import Decimal, ROUND_HALF_UP
import random
import string

from flask import request, url_for, flash, session, current_app
from werkzeug.security import generate_password_hash, check_password_hash


# ============================================================================
# String Helpers
# ============================================================================

def generate_slug(text: str, max_length: int = 150) -> str:
    """
    Generate a URL-friendly slug from text.

    Args:
        text: The text to convert to slug
        max_length: Maximum length of the slug

    Returns:
        URL-friendly slug string
    """
    if not text:
        return ""

    # Convert to lowercase, replace spaces and special chars with hyphens
    slug = re.sub(r'[^a-zA-Z0-9]+', '-', text.lower())
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    # Limit length
    return slug[:max_length]


def truncate_text(text: str, max_length: int = 200, suffix: str = "...") -> str:
    """
    Truncate text to specified length with suffix.

    Args:
        text: The text to truncate
        max_length: Maximum length before truncation
        suffix: String to append when truncated

    Returns:
        Truncated text
    """
    if not text:
        return ""

    if len(text) <= max_length:
        return text

    # Truncate at word boundary
    truncated = text[:max_length].rsplit(' ', 1)[0]
    return truncated + suffix


def generate_random_string(length: int = 32, include_special: bool = False) -> str:
    """
    Generate a random string.

    Args:
        length: Length of the random string
        include_special: Whether to include special characters

    Returns:
        Random string
    """
    chars = string.ascii_letters + string.digits
    if include_special:
        chars += "!@#$%^&*()_+-="

    return ''.join(secrets.choice(chars) for _ in range(length))


def generate_token(length: int = 32) -> str:
    """
    Generate a secure random token.

    Args:
        length: Length of the token (bytes)

    Returns:
        URL-safe token string
    """
    return secrets.token_urlsafe(length)


def hash_string(text: str, algorithm: str = 'sha256') -> str:
    """
    Create a hash of a string.

    Args:
        text: The text to hash
        algorithm: Hash algorithm (sha256, md5, etc.)

    Returns:
        Hashed string
    """
    hash_func = hashlib.new(algorithm)
    hash_func.update(text.encode('utf-8'))
    return hash_func.hexdigest()


def generate_short_id(length: int = 8) -> str:
    """
    Generate a short unique ID.

    Args:
        length: Length of the ID

    Returns:
        Short ID string
    """
    return secrets.token_hex(length)


def generate_uuid() -> str:
    """
    Generate a UUID v4.

    Returns:
        UUID string
    """
    return str(uuid.uuid4())


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename for safe storage.

    Args:
        filename: Original filename

    Returns:
        Sanitized filename
    """
    # Remove any path components
    filename = os.path.basename(filename)
    # Remove dangerous characters
    filename = re.sub(r'[^\w\-_.]', '', filename)
    # Ensure it's not empty
    if not filename:
        filename = "file"
    return filename


def generate_secure_filename(original_filename: str) -> str:
    """
    Generate a secure unique filename.

    Args:
        original_filename: Original filename

    Returns:
        Secure filename with original extension
    """
    # Get extension
    ext = ''
    if '.' in original_filename:
        ext = original_filename.rsplit('.', 1)[1].lower()

    # Generate unique name
    unique_name = generate_uuid()

    if ext:
        return f"{unique_name}.{ext}"
    return unique_name


# ============================================================================
# Date/Time Helpers
# ============================================================================

def format_date(date: Any, format_str: str = "%B %d, %Y") -> str:
    """
    Format a date for display.

    Args:
        date: Date object or string
        format_str: Format string for datetime.strftime

    Returns:
        Formatted date string
    """
    if not date:
        return ""

    # If it's a string, try to parse it
    if isinstance(date, str):
        try:
            date = datetime.fromisoformat(date)
        except ValueError:
            try:
                # Try common formats
                for fmt in ["%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%m/%d/%Y"]:
                    try:
                        date = datetime.strptime(date, fmt)
                        break
                    except ValueError:
                        continue
            except:
                return date

    # If it's a datetime object
    if hasattr(date, 'strftime'):
        return date.strftime(format_str)

    return str(date)


def format_datetime(date: Any, format_str: str = "%B %d, %Y at %I:%M %p") -> str:
    """
    Format a datetime for display.

    Args:
        date: Datetime object or string
        format_str: Format string for datetime.strftime

    Returns:
        Formatted datetime string
    """
    if not date:
        return ""

    # If it's a string, try to parse it
    if isinstance(date, str):
        try:
            date = datetime.fromisoformat(date)
        except ValueError:
            try:
                # Try common formats
                for fmt in ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"]:
                    try:
                        date = datetime.strptime(date, fmt)
                        break
                    except ValueError:
                        continue
            except:
                return date

    # If it's a datetime object
    if hasattr(date, 'strftime'):
        return date.strftime(format_str)

    return str(date)


def get_current_year() -> int:
    """Get the current year."""
    return datetime.now().year


def get_current_datetime() -> datetime:
    """Get the current UTC datetime."""
    return datetime.utcnow()


def get_date_from_string(date_str: str, format_str: str = "%Y-%m-%d") -> Optional[datetime]:
    """
    Parse a date from a string.

    Args:
        date_str: Date string
        format_str: Format string for datetime.strptime

    Returns:
        datetime object or None if parsing fails
    """
    try:
        return datetime.strptime(date_str, format_str)
    except (ValueError, TypeError):
        return None


def time_ago(date: datetime) -> str:
    """
    Get a human-readable time ago string.

    Args:
        date: The date to compare to now

    Returns:
        Time ago string (e.g., "2 hours ago")
    """
    if not date:
        return ""

    now = datetime.utcnow()
    diff = now - date

    # Convert to seconds
    seconds = diff.total_seconds()

    if seconds < 60:
        return "just now"
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f"{days} day{'s' if days != 1 else ''} ago"
    elif seconds < 2592000:
        weeks = int(seconds / 604800)
        return f"{weeks} week{'s' if weeks != 1 else ''} ago"
    elif seconds < 31536000:
        months = int(seconds / 2592000)
        return f"{months} month{'s' if months != 1 else ''} ago"
    else:
        years = int(seconds / 31536000)
        return f"{years} year{'s' if years != 1 else ''} ago"


# ============================================================================
# JSON Helpers
# ============================================================================

def parse_json_safe(data: Any) -> Any:
    """
    Safely parse JSON data.

    Args:
        data: Data to parse (string, dict, list, etc.)

    Returns:
        Parsed data or None if parsing fails
    """
    if data is None:
        return None

    # If it's already a dict or list, return as-is
    if isinstance(data, (dict, list)):
        return data

    # If it's a string, try to parse as JSON
    if isinstance(data, str):
        try:
            return json.loads(data)
        except (json.JSONDecodeError, TypeError):
            return None

    return data


def to_json_safe(obj: Any) -> Any:
    """
    Convert an object to a JSON-safe format.

    Args:
        obj: Object to convert

    Returns:
        JSON-safe representation
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, (list, tuple)):
        return [to_json_safe(item) for item in obj]
    elif isinstance(obj, dict):
        return {key: to_json_safe(value) for key, value in obj.items()}
    elif hasattr(obj, '__dict__'):
        return to_json_safe(obj.__dict__)
    else:
        return obj


def json_serialize(obj: Any, indent: int = None) -> str:
    """
    Serialize an object to JSON string.

    Args:
        obj: Object to serialize
        indent: Indentation level for pretty printing

    Returns:
        JSON string
    """
    return json.dumps(to_json_safe(obj), indent=indent, default=str)


# ============================================================================
# Request/Response Helpers
# ============================================================================

def get_client_ip() -> str:
    """
    Get the client IP address from the request.

    Returns:
        Client IP address
    """
    if request:
        forwarded_for = request.headers.get('X-Forwarded-For')
        if forwarded_for:
            return forwarded_for.split(',')[0].strip()
        return request.remote_addr or '0.0.0.0'
    return '0.0.0.0'


def get_user_agent() -> str:
    """Get the user agent from the request."""
    return request.headers.get('User-Agent', '') if request else ''


def get_referrer() -> str:
    """Get the referrer from the request."""
    return request.headers.get('Referer', '') if request else ''


def get_request_url() -> str:
    """Get the current request URL."""
    return request.url if request else ''


def get_base_url() -> str:
    """Get the base URL of the application."""
    if request:
        return request.url_root
    return ''


def is_ajax_request() -> bool:
    """Check if the request is an AJAX request."""
    if not request:
        return False
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


def is_secure_request() -> bool:
    """Check if the request is secure (HTTPS)."""
    if not request:
        return False
    return request.is_secure


# ============================================================================
# Number Helpers
# ============================================================================

def format_number(number: Union[int, float, Decimal], decimals: int = 2) -> str:
    """
    Format a number for display.

    Args:
        number: Number to format
        decimals: Number of decimal places

    Returns:
        Formatted number string
    """
    if number is None:
        return ""

    if isinstance(number, Decimal):
        number = number.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    format_str = f"{{:,.{decimals}f}}"
    return format_str.format(number)


def format_currency(amount: Union[int, float, Decimal], currency: str = "USD") -> str:
    """
    Format a currency amount.

    Args:
        amount: Amount to format
        currency: Currency code

    Returns:
        Formatted currency string
    """
    if amount is None:
        return ""

    if isinstance(amount, Decimal):
        amount = amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    currency_symbols = {
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
        "JPY": "¥",
        "INR": "₹",
        "CNY": "¥",
        "CAD": "C$",
    }

    symbol = currency_symbols.get(currency, "$")
    return f"{symbol}{format_number(amount, 2)}"


def format_percentage(value: Union[int, float, Decimal], decimals: int = 1) -> str:
    """
    Format a percentage value.

    Args:
        value: Percentage value (0-100)
        decimals: Number of decimal places

    Returns:
        Formatted percentage string
    """
    if value is None:
        return ""

    return f"{format_number(value, decimals)}%"


# ============================================================================
# File Helpers
# ============================================================================

def get_file_extension(filename: str) -> str:
    """
    Get the file extension from a filename.

    Args:
        filename: Filename to extract extension from

    Returns:
        File extension (lowercase, without dot)
    """
    if not filename:
        return ""

    if '.' in filename:
        return filename.rsplit('.', 1)[1].lower()
    return ""


def get_file_size_in_bytes(file_path: str) -> int:
    """
    Get the file size in bytes.

    Args:
        file_path: Path to the file

    Returns:
        File size in bytes
    """
    try:
        return os.path.getsize(file_path)
    except (OSError, FileNotFoundError):
        return 0


def get_readable_file_size(size_bytes: int) -> str:
    """
    Convert bytes to human-readable format.

    Args:
        size_bytes: Size in bytes

    Returns:
        Human-readable size string
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def is_valid_file_extension(filename: str, allowed_extensions: List[str]) -> bool:
    """
    Check if a file has an allowed extension.

    Args:
        filename: Filename to check
        allowed_extensions: List of allowed extensions

    Returns:
        True if valid, False otherwise
    """
    if not filename:
        return False

    ext = get_file_extension(filename)
    return ext in allowed_extensions


# ============================================================================
# FileHelper Class
# ============================================================================

class FileHelper:
    """Helper for file operations"""

    @staticmethod
    def get_file_extension(filename: str) -> str:
        """Get file extension"""
        return get_file_extension(filename)

    @staticmethod
    def generate_filename(original_filename: str) -> str:
        """Generate unique filename"""
        import uuid
        ext = get_file_extension(original_filename)
        return f"{uuid.uuid4().hex}.{ext}"

    @staticmethod
    def get_file_size(file) -> int:
        """Get file size in bytes"""
        if hasattr(file, 'content_length'):
            return file.content_length
        if hasattr(file, 'tell') and hasattr(file, 'seek'):
            pos = file.tell()
            file.seek(0, 2)
            size = file.tell()
            file.seek(pos)
            return size
        return 0

    @staticmethod
    def get_readable_size(size_bytes: int) -> str:
        """Convert bytes to human readable format"""
        return get_readable_file_size(size_bytes)


# ============================================================================
# URL Helpers
# ============================================================================

def is_relative_url(url: str) -> bool:
    """
    Check if a URL is relative.

    Args:
        url: URL to check

    Returns:
        True if relative, False if absolute
    """
    if not url:
        return False

    return not url.startswith(('http://', 'https://', '//'))


def add_query_params(url: str, params: Dict[str, str]) -> str:
    """
    Add query parameters to a URL.

    Args:
        url: Base URL
        params: Query parameters to add

    Returns:
        URL with query parameters
    """
    if not url:
        return ""

    from urllib.parse import urlparse, urlunparse, parse_qs, urlencode

    parsed = urlparse(url)
    query_dict = parse_qs(parsed.query)

    for key, value in params.items():
        if value is not None:
            query_dict[key] = [str(value)]

    new_query = urlencode(query_dict, doseq=True)
    return urlunparse(parsed._replace(query=new_query))


def get_absolute_url(path: str) -> str:
    """
    Get an absolute URL for a path.

    Args:
        path: Path to convert to absolute

    Returns:
        Absolute URL
    """
    if not path:
        return ""

    if path.startswith(('http://', 'https://')):
        return path

    return url_for('_default', _external=True) + path.lstrip('/')


# ============================================================================
# URLHelper Class
# ============================================================================

class URLHelper:
    """Helper for URL operations"""

    @staticmethod
    def get_absolute_url(path: str) -> str:
        """Get absolute URL"""
        return get_absolute_url(path)

    @staticmethod
    def is_relative_url(url: str) -> bool:
        """Check if URL is relative"""
        return is_relative_url(url)

    @staticmethod
    def add_query_params(url: str, params: Dict[str, str]) -> str:
        """Add query parameters to URL"""
        return add_query_params(url, params)


# ============================================================================
# Session Helpers
# ============================================================================

class SessionHelper:
    """Helper class for session management."""

    @staticmethod
    def flash_errors(form) -> None:
        """
        Flash form errors.

        Args:
            form: WTForm instance
        """
        if not form:
            return

        for field, errors in form.errors.items():
            for error in errors:
                flash(f"{field.capitalize()}: {error}", "danger")

    @staticmethod
    def flash_message(message: str, category: str = "info") -> None:
        """
        Flash a message.

        Args:
            message: Message to flash
            category: Message category (info, success, warning, danger)
        """
        flash(message, category)

    @staticmethod
    def flash_success(message: str) -> None:
        """Flash a success message."""
        flash(message, "success")

    @staticmethod
    def flash_error(message: str) -> None:
        """Flash an error message."""
        flash(message, "danger")

    @staticmethod
    def flash_warning(message: str) -> None:
        """Flash a warning message."""
        flash(message, "warning")

    @staticmethod
    def flash_info(message: str) -> None:
        """Flash an info message."""
        flash(message, "info")

    @staticmethod
    def get_form_data(form) -> Dict[str, Any]:
        """
        Get clean form data.

        Args:
            form: WTForm instance

        Returns:
            Dictionary of form data
        """
        data = {}
        for field in form:
            if field.name != 'csrf_token':
                data[field.name] = field.data
        return data

    @staticmethod
    def set_session_data(key: str, value: Any) -> None:
        """
        Set session data.

        Args:
            key: Session key
            value: Value to store
        """
        session[key] = value

    @staticmethod
    def get_session_data(key: str, default: Any = None) -> Any:
        """
        Get session data.

        Args:
            key: Session key
            default: Default value if not found

        Returns:
            Session value or default
        """
        return session.get(key, default)

    @staticmethod
    def clear_session() -> None:
        """Clear all session data."""
        session.clear()


# ============================================================================
# SessionManager - Alias for SessionHelper (Backward Compatibility)
# ============================================================================

class SessionManager(SessionHelper):
    """Alias for SessionHelper for backward compatibility."""
    pass


# ============================================================================
# Validation Helpers
# ============================================================================

def is_valid_email(email: str) -> bool:
    """
    Validate email format.

    Args:
        email: Email to validate

    Returns:
        True if valid, False otherwise
    """
    if not email:
        return False

    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def is_valid_phone(phone: str) -> bool:
    """
    Validate phone number format.

    Args:
        phone: Phone number to validate

    Returns:
        True if valid, False otherwise
    """
    if not phone:
        return False

    pattern = r'^\+?[\d\s-]{10,20}$'
    return bool(re.match(pattern, phone))


def is_valid_url(url: str) -> bool:
    """
    Validate URL format.

    Args:
        url: URL to validate

    Returns:
        True if valid, False otherwise
    """
    if not url:
        return False

    try:
        from urllib.parse import urlparse
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False


def is_valid_slug(slug: str) -> bool:
    """
    Validate slug format.

    Args:
        slug: Slug to validate

    Returns:
        True if valid, False otherwise
    """
    if not slug:
        return False

    pattern = r'^[a-z0-9]+(?:-[a-z0-9]+)*$'
    return bool(re.match(pattern, slug))


def is_valid_password(password: str) -> bool:
    """
    Validate password strength.

    Args:
        password: Password to validate

    Returns:
        True if valid, False otherwise
    """
    if not password or len(password) < 8:
        return False

    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)

    return has_upper and has_lower and has_digit and has_special


def password_strength_score(password: str) -> Dict[str, Any]:
    """
    Get password strength score and feedback.

    Args:
        password: Password to evaluate

    Returns:
        Dictionary with score, strength, and feedback
    """
    if not password:
        return {'score': 0, 'strength': 'Very Weak', 'feedback': ['Password is empty']}

    score = 0
    feedback = []

    if len(password) < 8:
        feedback.append("At least 8 characters")
    else:
        score += 1

    if any(c.isupper() for c in password):
        score += 1
    else:
        feedback.append("Include uppercase letter")

    if any(c.islower() for c in password):
        score += 1
    else:
        feedback.append("Include lowercase letter")

    if any(c.isdigit() for c in password):
        score += 1
    else:
        feedback.append("Include number")

    if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
        score += 1
    else:
        feedback.append("Include special character")

    strength_levels = {
        0: "Very Weak",
        1: "Weak",
        2: "Fair",
        3: "Good",
        4: "Strong",
        5: "Very Strong"
    }

    return {
        'score': score,
        'strength': strength_levels.get(score, "Unknown"),
        'feedback': feedback,
        'is_valid': score >= 3
    }


# ============================================================================
# Password Helpers (using Werkzeug)
# ============================================================================

def hash_password(password: str, method: str = 'pbkdf2:sha256') -> str:
    """
    Hash a password using Werkzeug.

    Args:
        password: Plain text password
        method: Hash method

    Returns:
        Hashed password
    """
    return generate_password_hash(password, method=method)


def verify_password(password: str, hashed_password: str) -> bool:
    """
    Verify a password against a hash.

    Args:
        password: Plain text password
        hashed_password: Hashed password to verify against

    Returns:
        True if password matches, False otherwise
    """
    return check_password_hash(hashed_password, password)


# ============================================================================
# Random/Generator Helpers
# ============================================================================

def generate_random_password(length: int = 12, include_special: bool = True) -> str:
    """
    Generate a random password.

    Args:
        length: Password length
        include_special: Whether to include special characters

    Returns:
        Random password
    """
    chars = string.ascii_letters + string.digits
    if include_special:
        chars += "!@#$%^&*()"

    return ''.join(secrets.choice(chars) for _ in range(length))


def generate_random_color() -> str:
    """
    Generate a random hex color.

    Returns:
        Hex color code
    """
    return f"#{random.randint(0, 0xFFFFFF):06x}"


def generate_otp(length: int = 6) -> str:
    """
    Generate a one-time password.

    Args:
        length: OTP length

    Returns:
        OTP string
    """
    return ''.join(secrets.choice(string.digits) for _ in range(length))


# ============================================================================
# Data Helpers
# ============================================================================

def merge_dicts(dict1: Dict, dict2: Dict, deep: bool = True) -> Dict:
    """
    Merge two dictionaries recursively.

    Args:
        dict1: First dictionary
        dict2: Second dictionary (overrides dict1)
        deep: Whether to merge nested dictionaries

    Returns:
        Merged dictionary
    """
    result = dict1.copy()

    for key, value in dict2.items():
        if deep and key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value, deep=True)
        else:
            result[key] = value

    return result


def safe_get(data: Dict, key: str, default: Any = None) -> Any:
    """
    Safely get a value from a dictionary with dot notation support.

    Args:
        data: Dictionary to get from
        key: Key with dot notation (e.g., "user.name")
        default: Default value if not found

    Returns:
        Value or default
    """
    if not data:
        return default

    keys = key.split('.')
    current = data

    for k in keys:
        if isinstance(current, dict):
            current = current.get(k)
            if current is None:
                return default
        else:
            return default

    return current


def chunk_list(items: List, chunk_size: int) -> List[List]:
    """
    Split a list into chunks.

    Args:
        items: List to split
        chunk_size: Size of each chunk

    Returns:
        List of chunks
    """
    if not items:
        return []

    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]


# ============================================================================
# Class Helper
# ============================================================================

class Helper:
    """
    Static helper class that combines all helper functions.
    """

    # String methods
    generate_slug = staticmethod(generate_slug)
    truncate_text = staticmethod(truncate_text)
    generate_random_string = staticmethod(generate_random_string)
    generate_token = staticmethod(generate_token)
    hash_string = staticmethod(hash_string)
    generate_short_id = staticmethod(generate_short_id)
    generate_uuid = staticmethod(generate_uuid)
    sanitize_filename = staticmethod(sanitize_filename)
    generate_secure_filename = staticmethod(generate_secure_filename)

    # Date/Time methods
    format_date = staticmethod(format_date)
    format_datetime = staticmethod(format_datetime)
    get_current_year = staticmethod(get_current_year)
    get_current_datetime = staticmethod(get_current_datetime)
    get_date_from_string = staticmethod(get_date_from_string)
    time_ago = staticmethod(time_ago)

    # JSON methods
    parse_json_safe = staticmethod(parse_json_safe)
    to_json_safe = staticmethod(to_json_safe)
    json_serialize = staticmethod(json_serialize)

    # Request methods
    get_client_ip = staticmethod(get_client_ip)
    get_user_agent = staticmethod(get_user_agent)
    get_referrer = staticmethod(get_referrer)
    get_request_url = staticmethod(get_request_url)
    get_base_url = staticmethod(get_base_url)
    is_ajax_request = staticmethod(is_ajax_request)
    is_secure_request = staticmethod(is_secure_request)

    # Number methods
    format_number = staticmethod(format_number)
    format_currency = staticmethod(format_currency)
    format_percentage = staticmethod(format_percentage)

    # File methods
    get_file_extension = staticmethod(get_file_extension)
    get_file_size_in_bytes = staticmethod(get_file_size_in_bytes)
    get_readable_file_size = staticmethod(get_readable_file_size)
    is_valid_file_extension = staticmethod(is_valid_file_extension)

    # URL methods
    is_relative_url = staticmethod(is_relative_url)
    add_query_params = staticmethod(add_query_params)
    get_absolute_url = staticmethod(get_absolute_url)

    # Session methods
    flash_errors = staticmethod(SessionHelper.flash_errors)
    flash_success = staticmethod(SessionHelper.flash_success)
    flash_error = staticmethod(SessionHelper.flash_error)
    flash_warning = staticmethod(SessionHelper.flash_warning)
    flash_info = staticmethod(SessionHelper.flash_info)
    get_form_data = staticmethod(SessionHelper.get_form_data)
    set_session_data = staticmethod(SessionHelper.set_session_data)
    get_session_data = staticmethod(SessionHelper.get_session_data)

    # Validation methods
    is_valid_email = staticmethod(is_valid_email)
    is_valid_phone = staticmethod(is_valid_phone)
    is_valid_url = staticmethod(is_valid_url)
    is_valid_slug = staticmethod(is_valid_slug)
    is_valid_password = staticmethod(is_valid_password)
    password_strength_score = staticmethod(password_strength_score)

    # Password methods
    hash_password = staticmethod(hash_password)
    verify_password = staticmethod(verify_password)

    # Random methods
    generate_random_password = staticmethod(generate_random_password)
    generate_random_color = staticmethod(generate_random_color)
    generate_otp = staticmethod(generate_otp)

    # Data methods
    merge_dicts = staticmethod(merge_dicts)
    safe_get = staticmethod(safe_get)
    chunk_list = staticmethod(chunk_list)


# ============================================================================
# Module Exports
# ============================================================================

__all__ = [
    # String Helpers
    'generate_slug',
    'truncate_text',
    'generate_random_string',
    'generate_token',
    'hash_string',
    'generate_short_id',
    'generate_uuid',
    'sanitize_filename',
    'generate_secure_filename',

    # Date/Time Helpers
    'format_date',
    'format_datetime',
    'get_current_year',
    'get_current_datetime',
    'get_date_from_string',
    'time_ago',

    # JSON Helpers
    'parse_json_safe',
    'to_json_safe',
    'json_serialize',

    # Request Helpers
    'get_client_ip',
    'get_user_agent',
    'get_referrer',
    'get_request_url',
    'get_base_url',
    'is_ajax_request',
    'is_secure_request',

    # Number Helpers
    'format_number',
    'format_currency',
    'format_percentage',

    # File Helpers
    'get_file_extension',
    'get_file_size_in_bytes',
    'get_readable_file_size',
    'is_valid_file_extension',

    # FileHelper Class
    'FileHelper',

    # URL Helpers
    'is_relative_url',
    'add_query_params',
    'get_absolute_url',

    # URLHelper Class
    'URLHelper',

    # Session Helpers
    'SessionHelper',
    'SessionManager',
    'flash_errors',
    'flash_success',
    'flash_error',
    'flash_warning',
    'flash_info',
    'get_form_data',
    'set_session_data',
    'get_session_data',

    # Validation Helpers
    'is_valid_email',
    'is_valid_phone',
    'is_valid_url',
    'is_valid_slug',
    'is_valid_password',
    'password_strength_score',

    # Password Helpers
    'hash_password',
    'verify_password',

    # Random Helpers
    'generate_random_password',
    'generate_random_color',
    'generate_otp',

    # Data Helpers
    'merge_dicts',
    'safe_get',
    'chunk_list',

    # Main Helper Class
    'Helper'
]