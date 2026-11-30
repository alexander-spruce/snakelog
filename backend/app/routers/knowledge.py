import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_optional_user
from app.knowledge_service import build_out, escape_like, get_visible, is_staff, latest_version
from app.models import Article, ArticleVersion, Species, User
from app.schemas import ArticleListItem, ArticleOut, ArticleVersionOut, ArticleWrite

router = APIRouter(prefix="/api/articles", tags=["knowledge"])


def _item(a: Article, updated_at) -> ArticleListItem:
    return ArticleListItem(
        id=a.id, title=a.title, species_id=a.species_id, topic=a.topic,
        status=a.status, created_at=a.created_at, updated_at=updated_at,
    )


def _check_species(db: Session, species_id: int | None) -> None:
    if species_id is not None and db.get(Species, species_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Nieznany gatunek")


def _own_article(db: Session, article_id: uuid.UUID, user: User) -> Article:
    article = db.get(Article, article_id)
    if article is None or article.author_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono artykułu")
    return article


@router.get("", response_model=list[ArticleListItem])
def list_articles(
    q: str | None = Query(default=None, max_length=100),
    species_id: int | None = None,
    topic: str | None = None,
    db: Session = Depends(get_db),
):
    """Publiczna lista opublikowanych artykułów (gość też może przeglądać)."""
    latest = (
        select(ArticleVersion.article_id.label("article_id"),
               func.max(ArticleVersion.created_at).label("ts"))
        .group_by(ArticleVersion.article_id)
        .subquery()
    )
    query = (
        select(Article, ArticleVersion.created_at)
        .join(latest, latest.c.article_id == Article.id)
        .join(ArticleVersion, and_(
            ArticleVersion.article_id == Article.id, ArticleVersion.created_at == latest.c.ts))
        .where(Article.status == "published")
    )
    if q and q.strip():
        pattern = f"%{escape_like(q.strip())}%"
        query = query.where(or_(
            Article.title.ilike(pattern, escape="\\"),
            ArticleVersion.body.ilike(pattern, escape="\\"),
        ))
    if species_id is not None:
        query = query.where(Article.species_id == species_id)
    if topic:
        query = query.where(Article.topic == topic)
    rows = db.execute(query.order_by(Article.title)).all()
    return [_item(a, ts) for a, ts in rows]


# "mine" musi być przed "/{article_id}", inaczej FastAPI potraktuje je jako UUID
@router.get("/mine", response_model=list[ArticleListItem])
def my_articles(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    articles = db.scalars(
        select(Article).where(Article.author_id == user.id).order_by(Article.created_at.desc())
    ).all()
    return [_item(a, latest_version(db, a.id).created_at) for a in articles]


@router.post("", response_model=ArticleOut, status_code=status.HTTP_201_CREATED)
def create_article(
    data: ArticleWrite, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    _check_species(db, data.species_id)
    article = Article(
        author_id=user.id, title=data.title, species_id=data.species_id, topic=data.topic,
        status="pending" if data.submit else "draft",
    )
    db.add(article)
    db.flush()
    db.add(ArticleVersion(article_id=article.id, editor_id=user.id, body=data.body))
    db.commit()
    db.refresh(article)
    return build_out(db, article, user)


@router.get("/{article_id}", response_model=ArticleOut)
def get_article(
    article_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    return build_out(db, get_visible(db, article_id, user), user)


@router.put("/{article_id}", response_model=ArticleOut)
def update_article(
    article_id: uuid.UUID,
    data: ArticleWrite,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    article = _own_article(db, article_id, user)
    _check_species(db, data.species_id)
    article.title = data.title
    article.species_id = data.species_id
    article.topic = data.topic
    article.status = "pending" if data.submit else "draft"  # edycja wymaga ponownej akceptacji
    current = latest_version(db, article.id)
    if current is None or current.body != data.body:
        db.add(ArticleVersion(article_id=article.id, editor_id=user.id, body=data.body))
    db.commit()
    db.refresh(article)
    return build_out(db, article, user)


@router.delete("/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_article(
    article_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    article = _own_article(db, article_id, user)
    db.delete(article)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{article_id}/versions", response_model=list[ArticleVersionOut])
def list_versions(
    article_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    article = get_visible(db, article_id, user)
    if article.author_id != user.id and not is_staff(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Historia wersji jest dla autora i moderatorów")
    rows = db.scalars(
        select(ArticleVersion)
        .where(ArticleVersion.article_id == article.id)
        .order_by(ArticleVersion.created_at.desc())
    ).all()
    return [ArticleVersionOut(id=v.id, created_at=v.created_at, body=v.body) for v in rows]


@router.post("/{article_id}/versions/{version_id}/restore", response_model=ArticleOut)
def restore_version(
    article_id: uuid.UUID,
    version_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    article = _own_article(db, article_id, user)
    old = db.get(ArticleVersion, version_id)
    if old is None or old.article_id != article.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono wersji")
    db.add(ArticleVersion(article_id=article.id, editor_id=user.id, body=old.body))
    article.status = "pending"
    db.commit()
    db.refresh(article)
    return build_out(db, article, user)