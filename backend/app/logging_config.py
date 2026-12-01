import logging

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.config import settings

db_log = logging.getLogger("snakelog.db")


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-5s %(name)-14s %(message)s",
        datefmt="%H:%M:%S",
        force=True,
    )
    level = logging.INFO if settings.sql_log else logging.WARNING
    logging.getLogger("sqlalchemy.engine").setLevel(level)


def _ident(obj) -> str:
    value = getattr(obj, "id", None) or getattr(obj, "post_id", None)
    return str(value) if value else "-"


@event.listens_for(Session, "after_flush")
def log_db_operations(session, flush_context) -> None:
    """Loguje każdą zmianę w bazie (bez treści pól, więc bez haszy haseł)."""
    changed = [o for o in session.dirty if session.is_modified(o)]
    for label, objs in (("INSERT", session.new), ("UPDATE", changed), ("DELETE", session.deleted)):
        for obj in objs:
            db_log.info("%s %s id=%s", label, type(obj).__name__, _ident(obj))