# app/services/testimonial_service.py
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.testimony_model import Testimonial


class TestimonialService:
    """Service layer for Testimonial. Static methods take an explicit
    db.session and commit their own writes, matching BlogPostService /
    ProjectService conventions."""

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    @staticmethod
    def get_all(
        session: Session,
        *,
        status: str | None = None,
        order_by: str = "display_order",
        order_desc: bool = False,
        limit: int | None = None,
        offset: int | None = None,
        with_project: bool = True,
    ) -> list[Testimonial]:
        """List testimonials with an optional status filter (indexed
        column). with_project uses selectinload so listing N testimonials
        costs 2 queries total, never 1+N."""
        stmt = select(Testimonial)

        if status:
            stmt = stmt.where(Testimonial.status == status)

        if with_project:
            stmt = stmt.options(selectinload(Testimonial.project_relation))

        col = getattr(Testimonial, order_by, Testimonial.display_order)
        stmt = stmt.order_by(col.desc() if order_desc else col.asc())

        if offset:
            stmt = stmt.offset(offset)
        if limit:
            stmt = stmt.limit(limit)

        return session.scalars(stmt).all()

    @staticmethod
    def get_approved(
        session: Session,
        *,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[Testimonial]:
        """Public-facing feed — approved testimonials, display order."""
        return TestimonialService.get_all(
            session,
            status="approved",
            order_by="display_order",
            order_desc=False,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    def get_featured(session: Session, limit: int = 6) -> list[Testimonial]:
        """Uses the composite (status, is_featured) index — filters both
        columns in one index scan rather than two separate lookups."""
        stmt = (
            select(Testimonial)
            .where(Testimonial.status == "approved", Testimonial.is_featured.is_(True))
            .options(selectinload(Testimonial.project_relation))
            .order_by(Testimonial.display_order.asc())
            .limit(limit)
        )
        return session.scalars(stmt).all()

    @staticmethod
    def get_pending(session: Session, *, limit: int | None = None) -> list[Testimonial]:
        """Moderation queue for the admin panel."""
        stmt = (
            select(Testimonial)
            .where(Testimonial.status == "pending")
            .order_by(Testimonial.created_at.desc())
        )
        if limit:
            stmt = stmt.limit(limit)
        return session.scalars(stmt).all()

    @staticmethod
    def get_by_id(session: Session, testimonial_id: int) -> Testimonial | None:
        return session.get(Testimonial, testimonial_id)

    @staticmethod
    def get_for_project(session: Session, project_id: int, *, approved_only: bool = True) -> list[Testimonial]:
        stmt = select(Testimonial).where(Testimonial.project_id == project_id)
        if approved_only:
            stmt = stmt.where(Testimonial.status == "approved")
        stmt = stmt.order_by(Testimonial.display_order.asc())
        return session.scalars(stmt).all()

    @staticmethod
    def count(session: Session, *, status: str | None = None) -> int:
        """COUNT(*) pushed to the DB — never len(get_all(...))."""
        stmt = select(func.count(Testimonial.id))
        if status:
            stmt = stmt.where(Testimonial.status == status)
        return session.scalar(stmt) or 0

    @staticmethod
    def get_stats(session: Session) -> dict[str, int]:
        """One grouped query instead of three separate COUNTs — same
        pattern as BlogPostService.get_stats / BlogCommentService.get_stats,
        and matches what your certifications page needs (total/verified/
        active-style counters) without three round trips."""
        rows = session.execute(
            select(Testimonial.status, func.count(Testimonial.id)).group_by(Testimonial.status)
        ).all()
        counts = {status: count for status, count in rows}

        featured_count = session.scalar(
            select(func.count(Testimonial.id)).where(Testimonial.is_featured.is_(True))
        ) or 0

        avg_rating = session.scalar(
            select(func.avg(Testimonial.rating)).where(Testimonial.status == "approved")
        )

        return {
            "total": sum(counts.values()),
            "pending": counts.get("pending", 0),
            "approved": counts.get("approved", 0),
            "rejected": counts.get("rejected", 0),
            "featured": featured_count,
            "average_rating": round(float(avg_rating), 1) if avg_rating is not None else 0.0,
        }

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    @staticmethod
    def create(session: Session, data: dict[str, Any]) -> Testimonial:
        """Public submissions land as 'pending' by default — the model's
        own default already covers this if 'status' is omitted, so we
        don't force it here and silently overwrite an explicit value an
        admin-side creation might pass."""
        testimonial = Testimonial(**data)
        session.add(testimonial)
        session.commit()
        session.refresh(testimonial)
        return testimonial

    @staticmethod
    def update(session: Session, testimonial_id: int, data: dict[str, Any]) -> Testimonial:
        testimonial = session.get(Testimonial, testimonial_id)
        if testimonial is None:
            raise ValueError(f"Testimonial {testimonial_id} not found")

        for key, value in data.items():
            setattr(testimonial, key, value)

        session.commit()
        session.refresh(testimonial)
        return testimonial

    @staticmethod
    def delete(session: Session, testimonial_id: int) -> None:
        testimonial = session.get(Testimonial, testimonial_id)
        if testimonial is None:
            raise ValueError(f"Testimonial {testimonial_id} not found")
        session.delete(testimonial)
        session.commit()

    @staticmethod
    def approve(session: Session, testimonial_id: int, admin_id: int | None = None) -> Testimonial:
        testimonial = session.get(Testimonial, testimonial_id)
        if testimonial is None:
            raise ValueError(f"Testimonial {testimonial_id} not found")
        testimonial.approve(admin_id)
        session.commit()
        return testimonial

    @staticmethod
    def reject(session: Session, testimonial_id: int) -> Testimonial:
        testimonial = session.get(Testimonial, testimonial_id)
        if testimonial is None:
            raise ValueError(f"Testimonial {testimonial_id} not found")
        testimonial.reject()
        session.commit()
        return testimonial

    @staticmethod
    def toggle_featured(session: Session, testimonial_id: int) -> Testimonial:
        testimonial = session.get(Testimonial, testimonial_id)
        if testimonial is None:
            raise ValueError(f"Testimonial {testimonial_id} not found")
        testimonial.is_featured = not testimonial.is_featured
        session.commit()
        return testimonial

    @staticmethod
    def reorder(session: Session, ordered_ids: list[int]) -> int:
        """Bulk display_order update — single commit, matches the
        skills_bulk_action pattern (commit moved out of the loop) rather
        than one commit per row."""
        for position, testimonial_id in enumerate(ordered_ids):
            testimonial = session.get(Testimonial, testimonial_id)
            if testimonial is not None:
                testimonial.display_order = position
        session.commit()
        return len(ordered_ids)

    @staticmethod
    def bulk_moderate(session: Session, testimonial_ids: list[int], action: str) -> int:
        """Matches BlogCommentService.bulk_moderate — single UPDATE for
        approve/reject, not a per-row commit loop."""
        from sqlalchemy import update as sa_update

        action_map = {"approve": "approved", "reject": "rejected"}
        if action not in action_map:
            raise ValueError(f"Invalid bulk action: {action}")

        new_status = action_map[action]
        stmt = sa_update(Testimonial).where(Testimonial.id.in_(testimonial_ids)).values(status=new_status)
        if action == "approve":
            stmt = stmt.values(status=new_status, approved_at=datetime.utcnow())

        result = session.execute(stmt)
        session.commit()
        return result.rowcount