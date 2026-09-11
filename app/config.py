from typing import Optional, List, Any
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings
from functools import lru_cache


def parse_bool(value: Any) -> Any:
    """Accept common bool aliases used in local and hosted env files."""
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"release", "prod", "production", "false", "0", "no", "off"}:
            return False
        if normalized in {"dev", "development", "true", "1", "yes", "on"}:
            return True
    return value


class EnvSettings(BaseSettings):
    """Shared environment loading for nested settings groups."""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


class SecuritySettings(EnvSettings):
    """Security-specific settings"""
    SECRET_KEY: str = "dev-change-me-portfolio-secret-key"
    JWT_SECRET_KEY: str = "dev-change-me-portfolio-jwt-secret-key"
    JWT_ACCESS_TOKEN_EXPIRES: int = 3600
    JWT_REFRESH_TOKEN_EXPIRES: int = 604800
    BCRYPT_ROUNDS: int = 12
    SESSION_COOKIE_SECURE: bool = False
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    CSRF_ENABLED: bool = True
    CSRF_TIME_LIMIT: int = 3600

    @field_validator("SESSION_COOKIE_SECURE", "SESSION_COOKIE_HTTPONLY", "CSRF_ENABLED", mode="before")
    @classmethod
    def coerce_security_bool(cls, value: Any) -> Any:
        return parse_bool(value)


class DatabaseSettings(EnvSettings):
    """Database-specific settings"""
    DATABASE_URL: str = "sqlite:///portfolio.db"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600
    DATABASE_ECHO: bool = False
    DATABASE_QUERY_TIMEOUT: int = 30
    DATABASE_CONNECT_TIMEOUT: int = 10

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Normalize legacy Postgres URLs commonly supplied by hosting providers."""
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql://", 1)
        return value


class CacheSettings(EnvSettings):
    """Cache configuration"""
    CACHE_TYPE: str = "simple"
    CACHE_REDIS_URL: Optional[str] = None
    CACHE_MEMCACHED_SERVERS: Optional[List[str]] = None
    CACHE_DEFAULT_TIMEOUT: int = 300
    CACHE_KEY_PREFIX: str = "portfolio_"
    CACHE_THRESHOLD: int = 1000


class EmailSettings(EnvSettings):
    """Email configuration"""
    MAIL_SERVER: str = "smtp.gmail.com"
    MAIL_PORT: int = 587
    MAIL_USE_TLS: bool = True
    MAIL_USE_SSL: bool = False
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_DEFAULT_SENDER: str = "noreply@example.com"
    MAIL_MAX_EMAILS: int = 50
    MAIL_ASYNC: bool = True

    @field_validator("MAIL_USE_TLS", "MAIL_USE_SSL", "MAIL_ASYNC", mode="before")
    @classmethod
    def coerce_email_bool(cls, value: Any) -> Any:
        return parse_bool(value)


class RateLimitSettings(EnvSettings):
    """Rate limiting configuration"""
    RATELIMIT_DEFAULT: str = "100/hour"
    RATELIMIT_STORAGE_URL: Optional[str] = None
    RATELIMIT_STRATEGY: str = "fixed-window"
    RATELIMIT_HEADERS_ENABLED: bool = True
    RATELIMIT_SWALLOW_ERRORS: bool = False

    @field_validator("RATELIMIT_HEADERS_ENABLED", "RATELIMIT_SWALLOW_ERRORS", mode="before")
    @classmethod
    def coerce_rate_limit_bool(cls, value: Any) -> Any:
        return parse_bool(value)


class UploadSettings(EnvSettings):
    """File upload configuration"""
    UPLOAD_FOLDER: str = "app/static/uploads"
    MEDIA_URL: str = "/media"
    MAX_CONTENT_LENGTH: int = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS: List[str] = ["png", "jpg", "jpeg", "gif", "webp", "svg"]
    DOCUMENT_ALLOWED_EXTENSIONS: List[str] = ["pdf", "docx"]
    ALLOWED_MIME_TYPES: List[str] = [
        "image/png", "image/jpeg", "image/gif", "image/webp", "image/svg+xml",
    ]
    DOCUMENT_ALLOWED_MIME_TYPES: List[str] = [
        "application/pdf",
        "application/x-pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
        "application/zip",
    ]
    IMAGE_QUALITY: int = 85
    IMAGE_MAX_WIDTH: int = 1920
    IMAGE_MAX_HEIGHT: int = 1080
    THUMBNAIL_SIZE: tuple = (300, 300)


class SEOSettings(EnvSettings):
    """SEO configuration"""
    SITE_URL: str = "http://localhost:5000"
    SITE_NAME: str = "Portfolio"
    SITE_DESCRIPTION: str = "Professional Portfolio"
    SITE_KEYWORDS: List[str] = ["portfolio", "developer", "software engineer"]
    AUTHOR: str = "Your Name"
    SOCIAL_IMAGE: Optional[str] = None
    GOOGLE_ANALYTICS_ID: Optional[str] = None
    ROBOTS_TXT: str = "User-agent: *\nAllow: /"
    SITEMAP_ENABLED: bool = True


class LoggingSettings(EnvSettings):
    """Logging configuration"""
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/portfolio.log"
    LOG_MAX_BYTES: int = 10 * 1024 * 1024
    LOG_BACKUP_COUNT: int = 10
    LOG_FORMAT: str = "%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]"
    LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"
    LOG_JSON: bool = False
    LOG_ELASTICSEARCH_HOST: Optional[str] = None


class Settings(BaseSettings):
    """Master settings class with all defaults"""
    APP_NAME: str = "Professional Portfolio"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    TESTING: bool = False
    ENVIRONMENT: str = "development"
    DOMAIN: str = "localhost"
    CORS_ORIGINS: List[str] = []

    SECURITY: SecuritySettings = Field(default_factory=SecuritySettings)
    DATABASE: DatabaseSettings = Field(default_factory=DatabaseSettings)
    CACHE: CacheSettings = Field(default_factory=CacheSettings)
    EMAIL: EmailSettings = Field(default_factory=EmailSettings)
    RATELIMIT: RateLimitSettings = Field(default_factory=RateLimitSettings)
    UPLOAD: UploadSettings = Field(default_factory=UploadSettings)
    SEO: SEOSettings = Field(default_factory=SEOSettings)
    LOGGING: LoggingSettings = Field(default_factory=LoggingSettings)

    @field_validator("DEBUG", "TESTING", mode="before")
    @classmethod
    def coerce_settings_bool(cls, value: Any) -> Any:
        return parse_bool(value)

    @model_validator(mode="after")
    def validate_production_settings(self):
        """Fail fast when production is missing critical deployment settings."""
        if self.ENVIRONMENT.lower() != "production":
            return self

        insecure_secret_values = {
            "dev-change-me",
            "dev-jwt-change-me",
            "dev-change-me-portfolio-secret-key",
            "dev-change-me-portfolio-jwt-secret-key",
            "change-me-to-a-long-random-secret",
            "change-me-to-a-different-long-random-secret",
        }
        missing = []

        if not self.SECURITY.SECRET_KEY or self.SECURITY.SECRET_KEY in insecure_secret_values:
            missing.append("SECRET_KEY")
        if not self.SECURITY.JWT_SECRET_KEY or self.SECURITY.JWT_SECRET_KEY in insecure_secret_values:
            missing.append("JWT_SECRET_KEY")
        if not self.DATABASE.DATABASE_URL or not self.DATABASE.DATABASE_URL.startswith("postgresql://"):
            missing.append("DATABASE_URL")
        if self.DEBUG:
            missing.append("DEBUG=False")

        if missing:
            raise ValueError(
                "Invalid production configuration. Set secure values for: "
                + ", ".join(missing)
            )

        return self

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()
