import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_moderator
from app.knowledge_service import build_out, moderate
from app.models import Article, User
from app.schemas import ArticleOut, ModerationItem

router = APIRouter(prefix="/api/moderation", tags=["moderation"])


@router.get("/articles", response_model=list[ModerationItem])
def pending_articles(db: Session = Depends(get_db), _: User = Depends(require_moderator)):
    rows = db.execute(
        select(Article, User.email)
        .join(User, Article.author_id == User.id)
        .where(Article.status == "pending")
        .order_by(Article.created_at)
    ).all()
    return [
        ModerationItem(**build_out(db, a, None).model_dump(), author_email=email)
        for a, email in rows
    ]


@router.post("/articles/{article_id}/approve", response_model=ArticleOut)
def approve(article_id: uuid.UUID, db: Session = Depends(get_db), _: User = Depends(require_moderator)):
    return build_out(db, moderate(db, article_id, "published"), None)


@router.post("/articles/{article_id}/reject", response_model=ArticleOut)
def reject(article_id: uuid.UUID, db: Session = Depends(get_db), _: User = Depends(require_moderator)):
    return build_out(db, moderate(db, article_id, "rejected"), None)