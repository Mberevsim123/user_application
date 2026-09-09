# app/services/blog_service.py
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from app.models.blog_model import BlogPost, BlogComment
from app.utils.helpers import generate_slug


class BlogPostService:
    """Service layer for BlogPost. Every method takes an explicit db.session
    (matching ProjectService / SkillService conventions) and commits its own
    writes — callers handle rollback on exception."""

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    @staticmethod
    def get_all(
        session: Session,
        *,
        status: str | None = None,
        category: str | None = None,
        order_by: str = "published_at",
        order_desc: bool = True,
        limit: int | None = None,
        offset: int | None = None,
        with_author: bool = True,
    ) -> list[BlogPost]:
        """List posts with optional status/category filters.

        Filters run against status/category — both indexed columns — so
        this stays index-only even with a large table. with_author uses
        selectinload so listing N posts costs 2 queries total, not 1+N.
        """
        stmt = select(BlogPost)

        if status:
            stmt = stmt.where(BlogPost.status == status)
        if category:
            stmt = stmt.where(BlogPost.category == category)

        if with_author:
            stmt = stmt.options(selectinload(BlogPost.author))

        col = getattr(BlogPost, order_by, BlogPost.published_at)
        stmt = stmt.order_by(col.desc() if order_desc else col.asc())

        if offset:
            stmt = stmt.offset(offset)
        if limit:
            stmt = stmt.limit(limit)

        return session.scalars(stmt).all()

    @staticmethod
    def get_published(
        session: Session,
        *,
        category: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[BlogPost]:
        """Public-facing feed — published posts only, newest first."""
        return BlogPostService.get_all(
            session,
            status="published",
            category=category,
            order_by="published_at",
            order_desc=True,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    def get_featured(session: Session, limit: int = 3) -> list[BlogPost]:
        stmt = (
            select(BlogPost)
            .where(BlogPost.status == "published", BlogPost.is_featured.is_(True))
            .options(selectinload(BlogPost.author))
            .order_by(BlogPost.published_at.desc())
            .limit(limit)
        )
        return session.scalars(stmt).all()

    @staticmethod
    def get_by_id(session: Session, post_id: int) -> BlogPost | None:
        return session.get(BlogPost, post_id)

    @staticmethod
    def get_by_slug(session: Session, slug: str, *, published_only: bool = False) -> BlogPost | None:
        stmt = select(BlogPost).where(BlogPost.slug == slug)
        if published_only:
            stmt = stmt.where(BlogPost.status == "published")
        stmt = stmt.options(selectinload(BlogPost.author))
        return session.scalars(stmt).first()

    @staticmethod
    def search(session: Session, query: str, *, limit: int = 10) -> list[BlogPost]:
        """Lightweight title/excerpt search. For anything beyond a small
        admin search box, this should move to a real full-text index
        (Postgres tsvector / MySQL FULLTEXT) — ILIKE on Text doesn't scale
        and can't use a btree index."""
        pattern = f"%{query}%"
        stmt = (
            select(BlogPost)
            .where(
                BlogPost.status == "published",
                (BlogPost.title.ilike(pattern) | BlogPost.excerpt.ilike(pattern)),
            )
            .order_by(BlogPost.published_at.desc())
            .limit(limit)
        )
        return session.scalars(stmt).all()

    @staticmethod
    def count(session: Session, *, status: str | None = None) -> int:
        """COUNT(*) pushed to the DB — never len(get_all(...))."""
        stmt = select(func.count(BlogPost.id))
        if status:
            stmt = stmt.where(BlogPost.status == status)
        return session.scalar(stmt) or 0

    @staticmethod
    def get_stats(session: Session) -> dict[str, int]:
        """Single grouped query instead of one COUNT per status."""
        rows = session.execute(
            select(BlogPost.status, func.count(BlogPost.id)).group_by(BlogPost.status)
        ).all()
        counts = {status: count for status, count in rows}
        return {
            "total": sum(counts.values()),
            "draft": counts.get("draft", 0),
            "published": counts.get("published", 0),
            "archived": counts.get("archived", 0),
        }

    @staticmethod
    def slug_exists(session: Session, slug: str, *, exclude_id: int | None = None) -> bool:
        stmt = select(BlogPost.id).where(BlogPost.slug == slug)
        if exclude_id:
            stmt = stmt.where(BlogPost.id != exclude_id)
        return session.scalars(stmt.limit(1)).first() is not None

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    @staticmethod
    def _unique_slug(session: Session, title: str, requested_slug: str | None, *, exclude_id: int | None = None) -> str:
        base = requested_slug or generate_slug(title)
        slug = base
        suffix = 2
        while BlogPostService.slug_exists(session, slug, exclude_id=exclude_id):
            slug = f"{base}-{suffix}"
            suffix += 1
        return slug

    @staticmethod
    def create(session: Session, data: dict[str, Any]) -> BlogPost:
        data = dict(data)
        data["slug"] = BlogPostService._unique_slug(session, data.get("title", ""), data.get("slug"))

        if data.get("status") == "published" and not data.get("published_at"):
            data["published_at"] = datetime.utcnow()

        post = BlogPost(**data)
        session.add(post)
        session.commit()
        session.refresh(post)
        return post

    @staticmethod
    def update(session: Session, post_id: int, data: dict[str, Any]) -> BlogPost:
        post = session.get(BlogPost, post_id)
        if post is None:
            raise ValueError(f"BlogPost {post_id} not found")

        data = dict(data)
        if "slug" in data or "title" in data:
            data["slug"] = BlogPostService._unique_slug(
                session, data.get("title", post.title), data.get("slug"), exclude_id=post_id
            )

        was_published = post.status == "published"
        for key, value in data.items():
            setattr(post, key, value)

        if post.status == "published" and not was_published and not post.published_at:
            post.published_at = datetime.utcnow()

        session.commit()
        session.refresh(post)
        return post

    @staticmethod
    def delete(session: Session, post_id: int) -> None:
        post = session.get(BlogPost, post_id)
        if post is None:
            raise ValueError(f"BlogPost {post_id} not found")
        session.delete(post)  # cascades to comments via model's cascade='all, delete-orphan'
        session.commit()

    @staticmethod
    def publish(session: Session, post_id: int) -> BlogPost:
        post = session.get(BlogPost, post_id)
        if post is None:
            raise ValueError(f"BlogPost {post_id} not found")
        post.status = "published"
        if not post.published_at:
            post.published_at = datetime.utcnow()
        session.commit()
        return post

    @staticmethod
    def archive(session: Session, post_id: int) -> BlogPost:
        post = session.get(BlogPost, post_id)
        if post is None:
            raise ValueError(f"BlogPost {post_id} not found")
        post.status = "archived"
        session.commit()
        return post

    @staticmethod
    def toggle_featured(session: Session, post_id: int) -> BlogPost:
        post = session.get(BlogPost, post_id)
        if post is None:
            raise ValueError(f"BlogPost {post_id} not found")
        post.is_featured = not post.is_featured
        session.commit()
        return post

    @staticmethod
    def record_view(session: Session, post_id: int) -> None:
        """Atomic increment — uses BlogPost.increment_view_count(), which
        issues UPDATE ... SET view_count = view_count + 1 directly rather
        than a read-modify-write, so concurrent page views never lose an
        increment. This is the one place the service needs the actual
        row-level UPDATE statement rather than the ORM attribute path."""
        session.execute(
            update(BlogPost)
            .where(BlogPost.id == post_id)
            .values(view_count=BlogPost.view_count + 1)
        )
        session.commit()


class BlogCommentService:
    """Service layer for BlogComment."""

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    @staticmethod
    def get_for_post(
        session: Session,
        post_id: int,
        *,
        approved_only: bool = True,
        top_level_only: bool = True,
    ) -> list[BlogComment]:
        """Comments for a single post. Uses the composite
        idx_blog_comments_post_status index — filters on post_id + status
        together, no separate lookups."""
        stmt = select(BlogComment).where(BlogComment.post_id == post_id)
        if approved_only:
            stmt = stmt.where(BlogComment.status == "approved")
        if top_level_only:
            stmt = stmt.where(BlogComment.parent_id.is_(None))
        stmt = stmt.order_by(BlogComment.created_at.asc())
        return session.scalars(stmt).all()

    @staticmethod
    def get_pending(session: Session, *, limit: int | None = None) -> list[BlogComment]:
        """Moderation queue — indexed on status, newest first."""
        stmt = (
            select(BlogComment)
            .where(BlogComment.status == "pending")
            .options(selectinload(BlogComment.post))
            .order_by(BlogComment.created_at.desc())
        )
        if limit:
            stmt = stmt.limit(limit)
        return session.scalars(stmt).all()

    @staticmethod
    def get_by_id(session: Session, comment_id: int) -> BlogComment | None:
        return session.get(BlogComment, comment_id)

    @staticmethod
    def get_stats(session: Session) -> dict[str, int]:
        rows = session.execute(
            select(BlogComment.status, func.count(BlogComment.id)).group_by(BlogComment.status)
        ).all()
        counts = {status: count for status, count in rows}
        return {
            "total": sum(counts.values()),
            "pending": counts.get("pending", 0),
            "approved": counts.get("approved", 0),
            "rejected": counts.get("rejected", 0),
            "spam": counts.get("spam", 0),
        }

    @staticmethod
    def count_for_post(session: Session, post_id: int, *, approved_only: bool = True) -> int:
        stmt = select(func.count(BlogComment.id)).where(BlogComment.post_id == post_id)
        if approved_only:
            stmt = stmt.where(BlogComment.status == "approved")
        return session.scalar(stmt) or 0

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    @staticmethod
    def create(session: Session, data: dict[str, Any]) -> BlogComment:
        comment = BlogComment(**data)
        session.add(comment)
        session.commit()
        session.refresh(comment)
        return comment

    @staticmethod
    def approve(session: Session, comment_id: int) -> BlogComment:
        comment = session.get(BlogComment, comment_id)
        if comment is None:
            raise ValueError(f"BlogComment {comment_id} not found")
        comment.approve()
        session.commit()
        return comment

    @staticmethod
    def reject(session: Session, comment_id: int) -> BlogComment:
        comment = session.get(BlogComment, comment_id)
        if comment is None:
            raise ValueError(f"BlogComment {comment_id} not found")
        comment.reject()
        session.commit()
        return comment

    @staticmethod
    def mark_spam(session: Session, comment_id: int) -> BlogComment:
        comment = session.get(BlogComment, comment_id)
        if comment is None:
            raise ValueError(f"BlogComment {comment_id} not found")
        comment.mark_spam()
        session.commit()
        return comment

    @staticmethod
    def delete(session: Session, comment_id: int) -> None:
        comment = session.get(BlogComment, comment_id)
        if comment is None:
            raise ValueError(f"BlogComment {comment_id} not found")
        session.delete(comment)  # cascades to replies via ondelete='CASCADE'
        session.commit()

    @staticmethod
    def bulk_moderate(session: Session, comment_ids: list[int], action: str) -> int:
        """Single-commit bulk moderation — matches the pattern your
        admin_routes.py already uses for skills_bulk_action /
        messages_bulk_action (commit moved out of the loop)."""
        action_map = {"approve": "approved", "reject": "rejected", "spam": "spam"}
        if action not in action_map:
            raise ValueError(f"Invalid bulk action: {action}")

        new_status = action_map[action]
        stmt = update(BlogComment).where(BlogComment.id.in_(comment_ids)).values(status=new_status)
        if action == "approve":
            stmt = stmt.values(status=new_status, approved_at=datetime.utcnow())

        result = session.execute(stmt)
        session.commit()
        return result.rowcount
