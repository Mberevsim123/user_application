
from __future__ import annotations

from typing import Any, Dict, Generic, List, Optional, Type, TypeVar

from sqlalchemy import asc, desc
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError

# ---------------------------------------------------------------------------
# Type variable — no runtime bound needed; subclasses constrain via `model`
# ---------------------------------------------------------------------------
T = TypeVar("T")


# ============================================================================
# INTERNAL HELPERS
# ============================================================================

def _safe_commit(db_session: Session) -> None:
    """Commit the session, rolling back automatically on any exception."""
    try:
        db_session.commit()
    except Exception:
        db_session.rollback()
        raise


def _order_query(query, model: Type[T], order_by: Optional[str], order_desc: bool = True):
    """Apply an order-by clause if the attribute exists on the model."""
    if order_by and hasattr(model, order_by):
        order_func = desc if order_desc else asc
        query = query.order_by(order_func(getattr(model, order_by)))
    return query


def _apply_filters(query, model: Type[T], **filters):
    """Apply equality filters for every kwarg that matches a model column."""
    for key, value in filters.items():
        if hasattr(model, key):
            query = query.filter(getattr(model, key) == value)
    return query


# ============================================================================
# BASE SERVICE
# ============================================================================

class BaseService(Generic[T]):
    """Generic base service providing common CRUD operations.

    Subclasses **must** set the class attribute ``model`` to a SQLAlchemy
    mapped class, e.g.::

        class UserService(BaseService[User]):
            model = User
    """

    model: Type[T]

    # ====================================================================
    # READ
    # ====================================================================

    @classmethod
    def get_all(
        cls,
        db_session: Session,
        *,
        order_by: Optional[str] = "created_at",
        order_desc: bool = True,
        limit: Optional[int] = None,
    ) -> List[T]:
        """Return all rows, optionally ordered and limited."""
        query = _order_query(db_session.query(cls.model), cls.model, order_by, order_desc)
        if limit is not None:
            query = query.limit(limit)
        return query.all()

    @classmethod
    def get_by_id(cls, db_session: Session, ident: int) -> T:
        """Fetch a single row by primary key or raise ``NotFoundError``."""
        item = db_session.get(cls.model, ident)
        if item is None:
            raise NotFoundError(cls.model.__name__, ident)
        return item

    @classmethod
    def exists(cls, db_session: Session, **filters) -> bool:
        """Return ``True`` if at least one row matches the supplied filters."""
        query = _apply_filters(db_session.query(cls.model), cls.model, **filters)
        return query.first() is not None

    @classmethod
    def count(cls, db_session: Session, **filters) -> int:
        """Return the number of rows matching the supplied filters."""
        query = _apply_filters(db_session.query(cls.model), cls.model, **filters)
        return query.count()

    # ====================================================================
    # WRITE
    # ====================================================================

    @classmethod
    def create(cls, db_session: Session, data: Dict[str, Any]) -> T:
        """Create and persist a new instance."""
        item = cls.model(**data)
        db_session.add(item)
        _safe_commit(db_session)
        db_session.refresh(item)
        return item

    @classmethod
    def update(cls, db_session: Session, ident: int, data: Dict[str, Any]) -> T:
        """Update an existing instance, skipping ``None`` values."""
        item = cls.get_by_id(db_session, ident)
        for key, value in data.items():
            if hasattr(item, key) and value is not None:
                setattr(item, key, value)
        _safe_commit(db_session)
        db_session.refresh(item)
        return item

    @classmethod
    def delete(cls, db_session: Session, ident: int) -> None:
        """Delete an instance by primary key."""
        item = cls.get_by_id(db_session, ident)
        db_session.delete(item)
        _safe_commit(db_session)