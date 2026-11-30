import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_optional_user
from app.knowledge_service import escape_like, is_staff
from app.models import Product, ProductReview, User
from app.moderation_service import close_reports
from app.product_catalog import PRODUCT_CATEGORIES
from app.product_service import build_detail, get_visible, product_out, rating_stats
from app.schemas import (
    ProductCategoryOut, ProductCreate, ProductDetail, ProductOut, ReviewWrite,
)

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("/categories", response_model=list[ProductCategoryOut])
def categories():
    return [ProductCategoryOut(id=k, label=v) for k, v in PRODUCT_CATEGORIES.items()]


@router.get("", response_model=list[ProductOut])
def list_products(
    category: str | None = None,
    q: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
):
    """Publiczny katalog zatwierdzonych produktów (gość też może przeglądać)."""
    query = select(Product).where(Product.status == "approved")
    if category:
        query = query.where(Product.category == category)
    if q and q.strip():
        query = query.where(Product.name.ilike(f"%{escape_like(q.strip())}%", escape="\\"))
    rows = db.scalars(query.order_by(Product.name)).all()
    stats = rating_stats(db, [p.id for p in rows])
    return [product_out(p, None, stats) for p in rows]


# "mine" i "reviews" muszą być przed "/{product_id}"
@router.get("/mine", response_model=list[ProductOut])
def my_products(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.scalars(
        select(Product).where(Product.submitter_id == user.id).order_by(Product.created_at.desc())
    ).all()
    stats = rating_stats(db, [p.id for p in rows])
    return [product_out(p, user, stats) for p in rows]


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def submit_product(
    data: ProductCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    duplicate = db.scalar(
        select(Product.id)
        .where(func.lower(Product.name) == data.name.lower(), Product.category == data.category)
        .limit(1)
    )
    if duplicate:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Taki produkt jest już w katalogu albo został zgłoszony",
        )
    product = Product(
        name=data.name, category=data.category, url=data.url,
        status="pending", submitter_id=user.id,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product_out(product, user, {})


@router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    review_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    review = db.get(ProductReview, review_id)
    if review is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono opinii")
    if review.user_id != user.id and not is_staff(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Możesz usuwać tylko własne opinie")
    db.delete(review)
    db.flush()
    close_reports(db, "review", review_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{product_id}", response_model=ProductDetail)
def read_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    return build_detail(db, get_visible(db, product_id, user), user)


@router.put("/{product_id}/review", response_model=ProductDetail)
def write_review(
    product_id: uuid.UUID,
    data: ReviewWrite,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Jedna opinia na użytkownika: ponowny zapis ją aktualizuje."""
    product = get_visible(db, product_id, user)
    if product.status != "approved":
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Opinie można dodawać tylko do zatwierdzonych produktów"
        )
    review = db.scalar(
        select(ProductReview).where(
            ProductReview.product_id == product.id, ProductReview.user_id == user.id
        )
    )
    if review:
        review.rating = data.rating
        review.comment = data.comment
    else:
        db.add(ProductReview(
            product_id=product.id, user_id=user.id, rating=data.rating, comment=data.comment
        ))
    db.commit()
    return build_detail(db, product, user)