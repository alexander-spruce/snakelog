import uuid

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.knowledge_service import latest_version
from app.models import (
    Article, ForumPost, ForumThread, Product, ProductReview, Report, User,
)
from app.schemas import ReportCreate


def close_reports(db: Session, target_type: str, target_id: uuid.UUID, new_status: str = "resolved") -> None:
    db.execute(
        update(Report)
        .where(Report.target_type == target_type, Report.target_id == target_id, Report.status == "open")
        .values(status=new_status)
    )


def create_report(db: Session, user: User, data: ReportCreate) -> Report:
    not_found = HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zgłaszanej treści")
    if data.target_type == "article":
        article = db.get(Article, data.target_id)
        if article is None or article.status != "published":
            raise not_found
    elif data.target_type == "thread":
        if db.get(ForumThread, data.target_id) is None:
            raise not_found
    elif data.target_type == "post":
        if db.get(ForumPost, data.target_id) is None:
            raise not_found
    elif data.target_type == "review":
        if db.get(ProductReview, data.target_id) is None:
            raise not_found
    else:  # product
        product = db.get(Product, data.target_id)
        if product is None or product.status != "approved":
            raise not_found

    duplicate = db.scalar(
        select(Report.id).where(
            Report.reporter_id == user.id,
            Report.target_type == data.target_type,
            Report.target_id == data.target_id,
            Report.status == "open",
        ).limit(1)
    )
    if duplicate:
        raise HTTPException(status.HTTP_409_CONFLICT, "Już zgłosiłeś tę treść")
    report = Report(
        reporter_id=user.id, target_type=data.target_type,
        target_id=data.target_id, reason=data.reason,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def target_info(db: Session, report: Report) -> dict | None:
    """Podgląd zgłoszonej treści dla moderatora; None, gdy treść już nie istnieje."""
    if report.target_type == "post":
        post = db.get(ForumPost, report.target_id)
        if post is None:
            return None
        thread = db.get(ForumThread, post.thread_id)
        return {
            "title": thread.title if thread else None,
            "excerpt": post.body[:300],
            "link": f"/forum/threads/{post.thread_id}",
        }
    if report.target_type == "thread":
        thread = db.get(ForumThread, report.target_id)
        if thread is None:
            return None
        return {"title": thread.title, "excerpt": None, "link": f"/forum/threads/{thread.id}"}
    if report.target_type == "review":
        review = db.get(ProductReview, report.target_id)
        if review is None:
            return None
        product = db.get(Product, review.product_id)
        return {
            "title": product.name if product else None,
            "excerpt": f"{review.rating}/5: {review.comment[:300]}",
            "link": f"/products/{review.product_id}",
        }
    if report.target_type == "product":
        product = db.get(Product, report.target_id)
        if product is None:
            return None
        return {"title": product.name, "excerpt": product.url, "link": f"/products/{product.id}"}
    article = db.get(Article, report.target_id)
    if article is None:
        return None
    version = latest_version(db, article.id)
    return {
        "title": article.title,
        "excerpt": version.body[:300] if version else None,
        "link": f"/knowledge/{article.id}",
    }


def remove_target(db: Session, report: Report) -> None:
    """Usuwa (post, wątek, opinia) lub odrzuca (artykuł, produkt) zgłoszoną treść i zamyka jej zgłoszenia."""
    if report.target_type == "post":
        obj = db.get(ForumPost, report.target_id)
        if obj:
            db.delete(obj)
    elif report.target_type == "thread":
        obj = db.get(ForumThread, report.target_id)
        if obj:
            db.delete(obj)
    elif report.target_type == "review":
        obj = db.get(ProductReview, report.target_id)
        if obj:
            db.delete(obj)
    elif report.target_type == "product":
        product = db.get(Product, report.target_id)
        if product:
            product.status = "rejected"
    else:
        article = db.get(Article, report.target_id)
        if article:
            article.status = "rejected"
    db.flush()
    close_reports(db, report.target_type, report.target_id)
    db.commit()