from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import AlertRule, ForumCategory, ForumThread, User
from app.schemas import AlertRuleOut, AlertRuleUpdate, CategoryOut, CategoryWrite
router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/alert-rules", response_model=list[AlertRuleOut])
def list_rules(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return db.scalars(select(AlertRule).order_by(AlertRule.id)).all()


@router.patch("/alert-rules/{rule_id}", response_model=AlertRuleOut)
def update_rule(
    rule_id: int,
    data: AlertRuleUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    rule = db.get(AlertRule, rule_id)
    if rule is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono reguły")
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(rule, field, value)
    db.commit()
    db.refresh(rule)
    return rule

def _category_or_404(db: Session, category_id: int) -> ForumCategory:
    category = db.get(ForumCategory, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono kategorii")
    return category


def _name_taken(db: Session, name: str, except_id: int | None = None) -> bool:
    query = select(ForumCategory.id).where(ForumCategory.name == name)
    if except_id is not None:
        query = query.where(ForumCategory.id != except_id)
    return db.scalar(query.limit(1)) is not None


@router.post("/forum-categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    data: CategoryWrite, db: Session = Depends(get_db), _: User = Depends(require_admin)
):
    name = data.name.strip()
    if _name_taken(db, name):
        raise HTTPException(status.HTTP_409_CONFLICT, "Kategoria o tej nazwie już istnieje")
    category = ForumCategory(name=name, description=data.description, sort_order=data.sort_order)
    db.add(category)
    db.commit()
    db.refresh(category)
    return CategoryOut(
        id=category.id, name=category.name, description=category.description,
        sort_order=category.sort_order, thread_count=0,
    )

@router.put("/forum-categories/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: int,
    data: CategoryWrite,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    category = _category_or_404(db, category_id)
    name = data.name.strip()
    if _name_taken(db, name, except_id=category_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Kategoria o tej nazwie już istnieje")
    category.name = name
    category.description = data.description
    category.sort_order = data.sort_order
    db.commit()
    db.refresh(category)
    count = db.scalar(
        select(func.count()).select_from(ForumThread).where(ForumThread.category_id == category_id)
    )
    return CategoryOut(
        id=category.id, name=category.name, description=category.description,
        sort_order=category.sort_order, thread_count=count or 0,
    )


@router.delete("/forum-categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)
):
    category = _category_or_404(db, category_id)
    has_threads = db.scalar(
        select(ForumThread.id).where(ForumThread.category_id == category_id).limit(1)
    )
    if has_threads:
        raise HTTPException(status.HTTP_409_CONFLICT, "Kategoria ma wątki, najpierw je usuń")
    db.delete(category)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)