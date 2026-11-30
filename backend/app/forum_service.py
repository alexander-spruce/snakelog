import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.knowledge_service import is_staff
from app.models import ForumCategory, ForumPost, ForumReaction, ForumThread, User
from app.schemas import CategoryOut, PostOut, ThreadListItem, ThreadOut

STAFF = ("moderator", "admin")


def author_label(user_id: uuid.UUID) -> str:
    return f"opiekun-{user_id.hex[:6]}"


def category_out(c: ForumCategory, thread_count: int) -> CategoryOut:
    return CategoryOut(
        id=c.id, name=c.name, description=c.description,
        sort_order=c.sort_order, thread_count=thread_count,
    )


def list_categories(db: Session) -> list[CategoryOut]:
    counts = dict(
        db.execute(select(ForumThread.category_id, func.count()).group_by(ForumThread.category_id)).all()
    )
    cats = db.scalars(select(ForumCategory).order_by(ForumCategory.sort_order, ForumCategory.name)).all()
    return [category_out(c, counts.get(c.id, 0)) for c in cats]


def get_category(db: Session, category_id: int) -> ForumCategory:
    category = db.get(ForumCategory, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono kategorii")
    return category


def get_thread(db: Session, thread_id: uuid.UUID) -> ForumThread:
    thread = db.get(ForumThread, thread_id)
    if thread is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono wątku")
    return thread


def thread_items(db: Session, category_id: int) -> list[ThreadListItem]:
    posts = (
        select(
            ForumPost.thread_id.label("tid"),
            func.count().label("cnt"),
            func.max(ForumPost.created_at).label("last"),
        )
        .group_by(ForumPost.thread_id)
        .subquery()
    )
    rows = db.execute(
        select(ForumThread, User.role, posts.c.cnt, posts.c.last)
        .join(User, ForumThread.author_id == User.id)
        .outerjoin(posts, posts.c.tid == ForumThread.id)
        .where(ForumThread.category_id == category_id)
        .order_by(func.coalesce(posts.c.last, ForumThread.created_at).desc())
    ).all()
    return [
        ThreadListItem(
            id=t.id, title=t.title, author_label=author_label(t.author_id),
            author_is_staff=role in STAFF, created_at=t.created_at,
            last_activity=last or t.created_at, post_count=cnt or 0, is_locked=t.is_locked,
        )
        for t, role, cnt, last in rows
    ]


def build_thread(db: Session, thread: ForumThread, user: User | None) -> ThreadOut:
    category = db.get(ForumCategory, thread.category_id)
    rows = db.execute(
        select(ForumPost, User.role)
        .join(User, ForumPost.author_id == User.id)
        .where(ForumPost.thread_id == thread.id)
        .order_by(ForumPost.created_at)
    ).all()
    ids = [p.id for p, _ in rows]
    counts: dict = {}
    mine: set = set()
    if ids:
        counts = dict(
            db.execute(
                select(ForumReaction.post_id, func.count())
                .where(ForumReaction.post_id.in_(ids))
                .group_by(ForumReaction.post_id)
            ).all()
        )
        if user is not None:
            mine = set(
                db.scalars(
                    select(ForumReaction.post_id).where(
                        ForumReaction.post_id.in_(ids), ForumReaction.user_id == user.id
                    )
                )
            )
    staff = is_staff(user)
    posts = [
        PostOut(
            id=p.id, author_label=author_label(p.author_id), author_is_staff=role in STAFF,
            body=p.body, created_at=p.created_at, reactions=counts.get(p.id, 0),
            reacted_by_me=p.id in mine,
            can_delete=user is not None and (p.author_id == user.id or staff),
        )
        for p, role in rows
    ]
    return ThreadOut(
        id=thread.id, title=thread.title, category_id=thread.category_id,
        category_name=category.name if category else "", author_label=author_label(thread.author_id),
        is_locked=thread.is_locked, created_at=thread.created_at,
        can_post=user is not None and (not thread.is_locked or staff),
        can_moderate=staff, posts=posts,
    )