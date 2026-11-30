from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

import uuid

from app.database import get_db
from app.deps import require_admin
from app.knowledge_service import escape_like
from app.models import (
    AlertRule, Article, ForumCategory, ForumThread, Snake, Species, User,
)
from app.schemas import (
    AdminUserOut, AdminUserUpdate, AlertRuleOut, AlertRuleUpdate, CategoryOut,
    CategoryWrite, SpeciesOut, SpeciesWrite,
)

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

@router.get("/users", response_model=list[AdminUserOut])
def list_users(
    q: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    counts = (
        select(Snake.user_id.label("uid"), func.count().label("cnt"))
        .group_by(Snake.user_id)
        .subquery()
    )
    query = select(User, counts.c.cnt).outerjoin(counts, counts.c.uid == User.id)
    if q and q.strip():
        query = query.where(User.email.ilike(f"%{escape_like(q.strip())}%", escape="\\"))
    rows = db.execute(query.order_by(User.created_at.desc()).limit(200)).all()
    return [
        AdminUserOut(
            id=u.id, email=u.email, role=u.role, is_blocked=u.is_blocked,
            created_at=u.created_at, snake_count=cnt or 0, is_me=u.id == admin.id,
        )
        for u, cnt in rows
    ]


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(
    user_id: uuid.UUID,
    data: AdminUserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono konta")
    changes = data.model_dump(exclude_unset=True)
    if user.id == admin.id and (
        changes.get("is_blocked") or ("role" in changes and changes["role"] != "admin")
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Nie możesz zablokować ani zdegradować własnego konta"
        )
    if "role" in changes and changes["role"] is not None:
        user.role = changes["role"]
    if "is_blocked" in changes and changes["is_blocked"] is not None:
        user.is_blocked = changes["is_blocked"]
    db.commit()
    db.refresh(user)
    count = db.scalar(select(func.count()).select_from(Snake).where(Snake.user_id == user.id))
    return AdminUserOut(
        id=user.id, email=user.email, role=user.role, is_blocked=user.is_blocked,
        created_at=user.created_at, snake_count=count or 0, is_me=user.id == admin.id,
    )


def _species_or_404(db: Session, species_id: int) -> Species:
    species = db.get(Species, species_id)
    if species is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono gatunku")
    return species


def _species_name_taken(db: Session, name: str, except_id: int | None = None) -> bool:
    query = select(Species.id).where(func.lower(Species.name) == name.lower())
    if except_id is not None:
        query = query.where(Species.id != except_id)
    return db.scalar(query.limit(1)) is not None


@router.post("/species", response_model=SpeciesOut, status_code=status.HTTP_201_CREATED)
def create_species(
    data: SpeciesWrite, db: Session = Depends(get_db), _: User = Depends(require_admin)
):
    if _species_name_taken(db, data.name):
        raise HTTPException(status.HTTP_409_CONFLICT, "Gatunek o tej nazwie już istnieje")
    species = Species(
        name=data.name, feed_interval_days=data.feed_interval_days, care_notes=data.care_notes
    )
    db.add(species)
    db.commit()
    db.refresh(species)
    return species

@router.put("/species/{species_id}", response_model=SpeciesOut)
def update_species(
    species_id: int,
    data: SpeciesWrite,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    species = _species_or_404(db, species_id)
    if _species_name_taken(db, data.name, except_id=species_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Gatunek o tej nazwie już istnieje")
    species.name = data.name
    species.feed_interval_days = data.feed_interval_days
    species.care_notes = data.care_notes
    db.commit()
    db.refresh(species)
    return species


@router.delete("/species/{species_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_species(
    species_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)
):
    species = _species_or_404(db, species_id)
    used = db.scalar(select(Snake.id).where(Snake.species_id == species_id).limit(1)) or db.scalar(
        select(Article.id).where(Article.species_id == species_id).limit(1)
    )
    if used:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Gatunek jest używany przez węże lub artykuły"
        )
    db.delete(species)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)