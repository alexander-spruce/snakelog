import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_moderator
from app.knowledge_service import build_out, moderate
from app.models import Article, Product, Report, User
from app.moderation_service import remove_target, target_info
from app.product_service import moderate_product, product_out
from app.schemas import ArticleOut, ModerationItem, ProductModerationItem, ReportOut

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

def _open_report(db: Session, report_id: uuid.UUID) -> Report:
    report = db.get(Report, report_id)
    if report is None or report.status != "open":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono otwartego zgłoszenia")
    return report


@router.get("/reports", response_model=list[ReportOut])
def open_reports(db: Session = Depends(get_db), _: User = Depends(require_moderator)):
    rows = db.execute(
        select(Report, User.email)
        .join(User, Report.reporter_id == User.id)
        .where(Report.status == "open")
        .order_by(Report.created_at)
    ).all()
    result = []
    for report, email in rows:
        info = target_info(db, report)
        result.append(
            ReportOut(
                id=report.id, target_type=report.target_type, target_id=report.target_id,
                reason=report.reason, status=report.status, created_at=report.created_at,
                reporter_email=email, target_exists=info is not None,
                target_title=info["title"] if info else None,
                target_excerpt=info["excerpt"] if info else None,
                target_link=info["link"] if info else None,
            )
        )
    return result


@router.post("/reports/{report_id}/remove", status_code=status.HTTP_204_NO_CONTENT)
def remove_reported(
    report_id: uuid.UUID, db: Session = Depends(get_db), _: User = Depends(require_moderator)
):
    remove_target(db, _open_report(db, report_id))


@router.post("/reports/{report_id}/dismiss", status_code=status.HTTP_204_NO_CONTENT)
def dismiss_report(
    report_id: uuid.UUID, db: Session = Depends(get_db), _: User = Depends(require_moderator)
):
    report = _open_report(db, report_id)
    report.status = "dismissed"
    db.commit()

@router.get("/products", response_model=list[ProductModerationItem])
def pending_products(db: Session = Depends(get_db), _: User = Depends(require_moderator)):
    rows = db.execute(
        select(Product, User.email)
        .outerjoin(User, Product.submitter_id == User.id)
        .where(Product.status == "pending")
        .order_by(Product.created_at)
    ).all()
    return [
        ProductModerationItem(**product_out(p, None, {}).model_dump(), submitter_email=email)
        for p, email in rows
    ]


@router.post("/products/{product_id}/approve", status_code=status.HTTP_204_NO_CONTENT)
def approve_product(
    product_id: uuid.UUID, db: Session = Depends(get_db), _: User = Depends(require_moderator)
):
    moderate_product(db, product_id, "approved")


@router.post("/products/{product_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
def reject_product(
    product_id: uuid.UUID, db: Session = Depends(get_db), _: User = Depends(require_moderator)
):
    moderate_product(db, product_id, "rejected")