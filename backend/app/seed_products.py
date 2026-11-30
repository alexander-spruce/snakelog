from sqlalchemy import select

from app.database import SessionLocal
from app.models import Product

# Pozycje przykładowe na demo. Zastąp je prawdziwymi polecanymi produktami.
PRODUCTS = [
    ("Termometr z sondą do terrarium (przykład)", "heating"),
    ("Higrometr cyfrowy (przykład)", "heating"),
    ("Terrarium z drewna 120x60x60 (przykład)", "terrarium"),
    ("Kryjówka wilgotna z mchem (przykład)", "equipment"),
    ("Mrożone myszy, różne rozmiary (przykład)", "food"),
    ("Wapń z witaminą D3 dla gadów (przykład)", "supplements"),
]


def run():
    with SessionLocal() as db:
        for name, category in PRODUCTS:
            exists = db.scalar(
                select(Product.id).where(Product.name == name, Product.category == category)
            )
            if not exists:
                db.add(Product(name=name, category=category, status="approved"))
        db.commit()
        print(f"Produkty gotowe ({len(PRODUCTS)} pozycji).")


if __name__ == "__main__":
    run()