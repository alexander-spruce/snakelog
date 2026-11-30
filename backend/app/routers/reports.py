from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.moderation_service import create_report
from app.schemas import ReportCreate

router = APIRouter(prefix="/api/reports", tags=["moderation"])


@router.post("", status_code=status.HTTP_201_CREATED)
def report_content(
    data: ReportCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    create_report(db, user, data)
    return {"detail": "Zgłoszenie przyjęte. Dziękujemy."}