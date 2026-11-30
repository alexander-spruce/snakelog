import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User, VetConsultation
from app.routers.snakes import get_own_snake
from app.schemas import ConsultationCreate, ConsultationOut, SymptomQuestion
from app.vet_engine import get_assessor
from app.vet_service import build_context
from app.vet_symptoms import SYMPTOMS

router = APIRouter(prefix="/api", tags=["virtualvet"])


def _out(row: VetConsultation) -> ConsultationOut:
    d = row.symptoms
    return ConsultationOut(
        id=row.id, snake_id=row.snake_id, created_at=row.created_at,
        severity=row.severity, recommendation=row.recommendation,
        findings=d.get("findings", []), topics=d.get("topics", []),
        symptoms=d.get("selected", []), conditions_ok=d.get("conditions_ok"),
        duration_days=d.get("duration_days"),
    )


@router.get("/vet/questions", response_model=list[SymptomQuestion])
def questions(_: User = Depends(get_current_user)):
    return [SymptomQuestion(id=s["id"], label=s["label"]) for s in SYMPTOMS]


@router.post(
    "/snakes/{snake_id}/consultations",
    response_model=ConsultationOut,
    status_code=status.HTTP_201_CREATED,
)
def create_consultation(
    snake_id: uuid.UUID,
    data: ConsultationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    snake = get_own_snake(db, snake_id, user)
    result = get_assessor().assess(build_context(db, snake, data))
    row = VetConsultation(
        snake_id=snake.id,
        severity=result.severity,
        recommendation=result.recommendation,
        symptoms={
            "selected": data.symptoms,
            "conditions_ok": data.conditions_ok,
            "duration_days": data.duration_days,
            "findings": result.findings,
            "topics": result.topics,
        },
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _out(row)


@router.get("/snakes/{snake_id}/consultations", response_model=list[ConsultationOut])
def list_consultations(
    snake_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_own_snake(db, snake_id, user)
    rows = db.scalars(
        select(VetConsultation)
        .where(VetConsultation.snake_id == snake_id)
        .order_by(VetConsultation.created_at.desc())
    ).all()
    return [_out(r) for r in rows]


@router.get("/snakes/{snake_id}/consultations/{consultation_id}", response_model=ConsultationOut)
def get_consultation(
    snake_id: uuid.UUID,
    consultation_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_own_snake(db, snake_id, user)
    row = db.get(VetConsultation, consultation_id)
    if row is None or row.snake_id != snake_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono konsultacji")
    return _out(row)