import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Article, ArticleVersion, User
from app.schemas import ArticleOut


def is_staff(user: User | None) -> bool:
    return user is not None and user.role in ("moderator", "admin")


def escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def latest_version(db: Session, article_id: uuid.UUID) -> ArticleVersion | None:
    return db.scalar(
        select(ArticleVersion)
        .where(ArticleVersion.article_id == article_id)
        .order_by(ArticleVersion.created_at.desc())
        .limit(1)
    )


def get_visible(db: Session, article_id: uuid.UUID, user: User | None) -> Article:
    """Opublikowany widzą wszyscy, resztę tylko autor i moderatorzy (inaczej 404)."""
    article = db.get(Article, article_id)
    visible = article is not None and (
        article.status == "published"
        or (user is not None and (article.author_id == user.id or is_staff(user)))
    )
    if not visible:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono artykułu")
    return article


def build_out(db: Session, article: Article, user: User | None) -> ArticleOut:
    version = latest_version(db, article.id)
    count = db.scalar(
        select(func.count()).select_from(ArticleVersion).where(ArticleVersion.article_id == article.id)
    )
    return ArticleOut(
        id=article.id, title=article.title, species_id=article.species_id,
        topic=article.topic, status=article.status, created_at=article.created_at,
        updated_at=version.created_at, body=version.body,
        is_author=user is not None and article.author_id == user.id,
        version_count=count or 0,
    )


def moderate(db: Session, article_id: uuid.UUID, new_status: str) -> Article:
    """Wywoływane przez moduł moderation (zmiana statusu treści)."""
    article = db.get(Article, article_id)
    if article is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono artykułu")
    if article.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "Artykuł nie oczekuje na moderację")
    article.status = new_status
    db.commit()
    db.refresh(article)
    return article