from typing import Any, Optional, Callable
from functools import wraps
from datetime import datetime, timedelta
import hashlib
from app.config import settings


class CacheService:
    """In-memory cache with TTL"""

    def __init__(self):
        self._cache = {}
        self._ttl = {}
        self._hits = 0
        self._misses = 0

    def get(self, key: str, default: Any = None) -> Any:
        if key in self._cache:
            if key in self._ttl and datetime.utcnow() > self._ttl[key]:
                self.delete(key)
                self._misses += 1
                return default
            self._hits += 1
            return self._cache[key]
        self._misses += 1
        return default

    def set(self, key: str, value: Any, timeout: int = None) -> None:
        self._cache[key] = value
        if timeout:
            self._ttl[key] = datetime.utcnow() + timedelta(seconds=timeout)
        elif settings.CACHE.CACHE_DEFAULT_TIMEOUT:
            self._ttl[key] = datetime.utcnow() + timedelta(seconds=settings.CACHE.CACHE_DEFAULT_TIMEOUT)

    def delete(self, key: str) -> None:
        self._cache.pop(key, None)
        self._ttl.pop(key, None)

    def clear(self) -> None:
        self._cache.clear()
        self._ttl.clear()
        self._hits = 0
        self._misses = 0

    def get_or_set(self, key: str, func: Callable, timeout: int = None) -> Any:
        value = self.get(key)
        if value is not None:
            return value
        value = func()
        if value is not None:
            self.set(key, value, timeout)
        return value

    def cache_key(self, *args, **kwargs) -> str:
        parts = [str(arg) for arg in args]
        parts.extend([f"{k}:{v}" for k, v in sorted(kwargs.items())])
        key = ':'.join(parts) if parts else 'default'
        return hashlib.md5(key.encode()).hexdigest()

    def get_stats(self) -> dict:
        total = self._hits + self._misses
        return {
            'hits': self._hits,
            'misses': self._misses,
            'total': total,
            'hit_rate': round(self._hits / total * 100, 2) if total > 0 else 0,
            'size': len(self._cache)
        }

    def invalidate_pattern(self, pattern: str) -> int:
        keys_to_delete = [k for k in self._cache.keys() if pattern in k]
        for key in keys_to_delete:
            self.delete(key)
        return len(keys_to_delete)


def cached(timeout: int = None, key_prefix: str = ''):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache = CacheService()
            key_parts = [key_prefix, func.__name__]
            if args:
                key_parts.extend([str(a) for a in args])
            if kwargs:
                key_parts.extend([f"{k}:{v}" for k, v in sorted(kwargs.items())])
            key = hashlib.md5(':'.join(key_parts).encode()).hexdigest()
            return cache.get_or_set(key, lambda: func(*args, **kwargs), timeout)

        return wrapper

    return decorator


def cache_clear(pattern: str = None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            cache = CacheService()
            if pattern:
                cache.invalidate_pattern(pattern)
            else:
                cache.clear()
            return result

        return wrapper

    return decorator