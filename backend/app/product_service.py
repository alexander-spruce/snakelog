import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.forum_service import author_label
from app.knowledge_service import is_staff
from app.models import Product, ProductReview, User
from app.schemas import ProductDetail, ProductOut, ReviewOut


def rating_stats(db: Session, ids: list[uuid.UUID]) -> dict:
    if not ids:
        return {}
    rows = db.execute(
        select(ProductReview.product_id, func.avg(ProductReview.rating), func.count())
        .where(ProductReview.product_id.in_(ids))
        .group_by(ProductReview.product_id)
    ).all()
    return {pid: (round(float(avg), 1), cnt) for pid, avg, cnt in rows}


def product_out(p: Product, user: User | None, stats: dict) -> ProductOut:
    avg, count = stats.get(p.id, (None, 0))
    return ProductOut(
        id=p.id, name=p.name, category=p.category, url=p.url, status=p.status,
        avg_rating=avg, review_count=count,
        is_mine=user is not None and p.submitter_id == user.id,
        created_at=p.created_at,
    )


def get_visible(db: Session, product_id: uuid.UUID, user: User | None) -> Product:
    """Zatwierdzony widzą wszyscy, resztę tylko zgłaszający i moderatorzy (inaczej 404)."""
    product = db.get(Product, product_id)
    visible = product is not None and (
        product.status == "approved"
        or (user is not None and (product.submitter_id == user.id or is_staff(user)))
    )
    if not visible:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono produktu")
    return product


def build_detail(db: Session, product: Product, user: User | None) -> ProductDetail:
    stats = rating_stats(db, [product.id])
    reviews = db.scalars(
        select(ProductReview)
        .where(ProductReview.product_id == product.id)
        .order_by(ProductReview.created_at.desc())
    ).all()
    staff = is_staff(user)
    items = [
        ReviewOut(
            id=r.id, author_label=author_label(r.user_id), rating=r.rating,
            comment=r.comment, created_at=r.created_at,
            is_mine=user is not None and r.user_id == user.id,
            can_delete=user is not None and (r.user_id == user.id or staff),
        )
        for r in reviews
    ]
    return ProductDetail(
        **product_out(product, user, stats).model_dump(),
        reviews=items,
        can_review=user is not None and product.status == "approved",
    )


def moderate_product(db: Session, product_id: uuid.UUID, new_status: str) -> Product:
    """Wywoływane przez moduł moderation (zatwierdzenie lub odrzucenie produktu)."""
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono produktu")
    if product.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "Produkt nie oczekuje na zatwierdzenie")
    product.status = new_status
    db.commit()
    db.refresh(product)
    return product