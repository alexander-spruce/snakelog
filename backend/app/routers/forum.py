import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_optional_user, require_moderator
from app.forum_service import (
    build_thread, category_out, get_category, get_thread, list_categories, thread_items,
)
from app.knowledge_service import is_staff
from app.models import ForumPost, ForumReaction, ForumThread, User
from app.moderation_service import close_reports
from app.schemas import (
    CategoryOut, LockUpdate, PostCreate, PostOut, ReactionOut, ThreadCreate,
    ThreadListOut, ThreadOut,
)

router = APIRouter(prefix="/api/forum", tags=["forum"])


@router.get("/categories", response_model=list[CategoryOut])
def categories(db: Session = Depends(get_db)):
    return list_categories(db)


@router.get("/categories/{category_id}/threads", response_model=ThreadListOut)
def threads_in_category(category_id: int, db: Session = Depends(get_db)):
    category = get_category(db, category_id)
    items = thread_items(db, category_id)
    return ThreadListOut(category=category_out(category, len(items)), threads=items)


@router.post(
    "/categories/{category_id}/threads",
    response_model=ThreadOut,
    status_code=status.HTTP_201_CREATED,
)
def create_thread(
    category_id: int,
    data: ThreadCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_category(db, category_id)
    thread = ForumThread(category_id=category_id, author_id=user.id, title=data.title)
    db.add(thread)
    db.flush()
    db.add(ForumPost(thread_id=thread.id, author_id=user.id, body=data.body))
    db.commit()
    db.refresh(thread)
    return build_thread(db, thread, user)


@router.get("/threads/{thread_id}", response_model=ThreadOut)
def read_thread(
    thread_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    return build_thread(db, get_thread(db, thread_id), user)


@router.post("/threads/{thread_id}/posts", response_model=PostOut, status_code=status.HTTP_201_CREATED)
def create_post(
    thread_id: uuid.UUID,
    data: PostCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    thread = get_thread(db, thread_id)
    if thread.is_locked and not is_staff(user):
        raise HTTPException(status.HTTP_409_CONFLICT, "Wątek jest zamknięty")
    post = ForumPost(thread_id=thread.id, author_id=user.id, body=data.body)
    db.add(post)
    db.commit()
    return build_thread(db, thread, user).posts[-1]


@router.post("/posts/{post_id}/react", response_model=ReactionOut)
def react(
    post_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    if db.get(ForumPost, post_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono posta")
    existing = db.get(ForumReaction, (post_id, user.id))
    if existing:
        db.delete(existing)
        reacted = False
    else:
        db.add(ForumReaction(post_id=post_id, user_id=user.id))
        reacted = True
    db.commit()
    count = db.scalar(
        select(func.count()).select_from(ForumReaction).where(ForumReaction.post_id == post_id)
    )
    return ReactionOut(reactions=count or 0, reacted=reacted)


@router.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    post = db.get(ForumPost, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono posta")
    if post.author_id != user.id and not is_staff(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Możesz usuwać tylko własne posty")
    db.delete(post)
    db.flush()
    close_reports(db, "post", post_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/threads/{thread_id}/lock", response_model=ThreadOut)
def lock_thread(
    thread_id: uuid.UUID,
    data: LockUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_moderator),
):
    thread = get_thread(db, thread_id)
    thread.is_locked = data.locked
    db.commit()
    return build_thread(db, thread, user)


@router.delete("/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_thread(
    thread_id: uuid.UUID, db: Session = Depends(get_db), _: User = Depends(require_moderator)
):
    thread = get_thread(db, thread_id)
    db.delete(thread)
    db.flush()
    close_reports(db, "thread", thread_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)