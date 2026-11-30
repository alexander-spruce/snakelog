from sqlalchemy import select

from app.database import SessionLocal
from app.models import AlertRule, ForumCategory, Species

SPECIES = [
    ("Pyton królewski", 10),
    ("Wąż zbożowy", 7),
    ("Wąż mleczny", 7),
    ("Boa dusiciel", 14),
    ("Pyton siatkowy", 14),
]

# (typ, threshold, window_days)
RULES = [
    ("weight_drop", 5, 30),
    ("no_growth_young", 730, 60),
    ("feeding_refusal", 2, 14),
]

# (nazwa, opis, kolejność)
CATEGORIES = [
    ("Ogólne", "Rozmowy o opiece nad wężami i życiu opiekuna", 1),
    ("Zdrowie i weterynaria", "Objawy, wizyty u lekarza, doświadczenia", 2),
    ("Terraria i sprzęt", "Ogrzewanie, wilgotność, wyposażenie", 3),
    ("Karmienie", "Pokarm, odmowy jedzenia, harmonogramy", 4),
]


def run():
    with SessionLocal() as db:
        for name, interval in SPECIES:
            if not db.scalar(select(Species).where(Species.name == name)):
                db.add(Species(name=name, feed_interval_days=interval))
        for type_, threshold, window in RULES:
            if not db.scalar(select(AlertRule).where(AlertRule.type == type_)):
                db.add(AlertRule(type=type_, threshold=threshold, window_days=window, enabled=True))
        for name, description, order in CATEGORIES:
            if not db.scalar(select(ForumCategory).where(ForumCategory.name == name)):
                db.add(ForumCategory(name=name, description=description, sort_order=order))
        db.commit()


if __name__ == "__main__":
    run()