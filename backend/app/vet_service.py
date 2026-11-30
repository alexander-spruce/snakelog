from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CareEvent, HealthAlert, Snake, Species
from app.schemas import ConsultationCreate
from app.vet_engine import VetContext


def build_context(db: Session, snake: Snake, data: ConsultationCreate) -> VetContext:
    species = db.get(Species, snake.species_id)

    weighings = list(
        db.scalars(
            select(CareEvent)
            .where(CareEvent.snake_id == snake.id, CareEvent.type == "weighing")
            .order_by(CareEvent.event_date.desc())
            .limit(2)
        )
    )
    change = None
    if len(weighings) == 2 and float(weighings[1].weight_g) > 0:
        old, new = float(weighings[1].weight_g), float(weighings[0].weight_g)
        change = (new - old) / old * 100

    last_eaten = db.scalar(
        select(CareEvent.event_date)
        .where(
            CareEvent.snake_id == snake.id,
            CareEvent.type == "feeding",
            CareEvent.eaten.is_(True),
        )
        .order_by(CareEvent.event_date.desc())
        .limit(1)
    )
    since = datetime.now(timezone.utc) - timedelta(days=30)
    alert_types = list(
        db.scalars(
            select(HealthAlert.type)
            .where(HealthAlert.snake_id == snake.id, HealthAlert.created_at >= since)
            .distinct()
        )
    )
    return VetContext(
        snake_name=snake.name,
        species_name=species.name if species else "",
        status=snake.status,
        symptoms=data.symptoms,
        conditions_ok=data.conditions_ok,
        duration_days=data.duration_days,
        weight_change_pct=change,
        days_since_eaten=(date.today() - last_eaten).days if last_eaten else None,
        alert_types=alert_types,
    )