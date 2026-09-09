from typing import Optional, Any
from functools import lru_cache
from app.config import settings


class SettingsHelper:
    """Helper class for accessing settings with caching"""

    @staticmethod
    @lru_cache(maxsize=100)
    def get_setting(key: str, default: Optional[Any] = None) -> Any:
        """Get a setting by key with dot notation support"""
        keys = key.split('.')
        current = settings

        for k in keys:
            if isinstance(current, dict):
                current = current.get(k)
            else:
                current = getattr(current, k, None)

            if current is None:
                return default

        return current

    @staticmethod
    def is_development() -> bool:
        """Check if in development environment"""
        return settings.ENVIRONMENT == "development"

    @staticmethod
    def is_production() -> bool:
        """Check if in production environment"""
        return settings.ENVIRONMENT == "production"

    @staticmethod
    def is_debug() -> bool:
        """Check if debug mode is enabled"""
        return settings.DEBUG

    @staticmethod
    def get_database_url() -> str:
        """Get database URL with proper formatting"""
        return settings.DATABASE.DATABASE_URL

    @staticmethod
    def get_upload_folder() -> str:
        """Get upload folder path"""
        return settings.UPLOAD.UPLOAD_FOLDER

    @staticmethod
    def get_site_url() -> str:
        """Get site URL"""
        return str(settings.SEO.SITE_URL)


@lru_cache()
def get_settings_helper() -> SettingsHelper:
    """Get cached settings helper instance"""
    return SettingsHelper()


is_development = SettingsHelper.is_development
is_production = SettingsHelper.is_production
is_debug = SettingsHelper.is_debug
get_upload_folder = SettingsHelper.get_upload_folder
get_site_url = SettingsHelper.get_site_url