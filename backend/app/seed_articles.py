from sqlalchemy import select

from app.database import SessionLocal
from app.models import Article, ArticleVersion, Species, User
from app.security import hash_password

MOD_EMAIL = "moderator@snakelog.pl"
MOD_PASSWORD = "haslo1234"

NOTE = (
    "\n\nTreść poglądowa. Dokładne wartości (temperatura, wilgotność, odstępy karmienia) "
    "sprawdź w wiarygodnych źródłach dla swojego gatunku. W razie wątpliwości skontaktuj się "
    "z lekarzem weterynarii zajmującym się gadami."
)

# (tytuł, temat, gatunek lub None, treść)
ARTICLES = [
    ("Wylinka u węży: co jest normalne",
     "shedding", None,
     "Przed wylinką skóra węża matowieje, a oczy stają się mleczne lub niebieskawe. Wąż może być "
     "bardziej płochliwy i częściej odmawiać jedzenia. Po kilku dniach oczy się przejaśniają, a "
     "wylinka zwykle schodzi w całości.\n\nGdy wylinka zalega (np. na ogonie lub wokół oczu), "
     "najczęściej winna jest zbyt niska wilgotność. Zadbaj o wilgotną kryjówkę i nie zrywaj skóry "
     "na siłę. Powtarzające się problemy z wylinką lub zalegające nakładki oczne warto skonsultować "
     "z weterynarzem." + NOTE),
    ("Wilgotność w terrarium i problemy z wylinką",
     "humidity", None,
     "Wilgotność zależy od gatunku, więc zawsze sprawdź zalecenia dla swojego węża. Użyj "
     "higrometru, a nie zgadywania. Pomagają wilgotna kryjówka z mchem lub wilgotnym podłożem oraz "
     "miska z wodą.\n\nZbyt niska wilgotność sprzyja zalegającej wylince, a zbyt wysoka i stale "
     "mokre podłoże sprzyja problemom skórnym i oddechowym. Szukaj równowagi i obserwuj węża." + NOTE),
    ("Problemy z oddychaniem: kiedy iść do weterynarza",
     "respiratory", None,
     "Niepokojące objawy to oddychanie z otwartym pyskiem, świsty, rzężenie oraz bąbelki lub "
     "śluz z nosa i pyska. Mogą wskazywać na infekcję układu oddechowego, która szybko postępuje.\n\n"
     "Nie leczysz tego na własną rękę. Sprawdź warunki w terrarium (gradient temperatury, "
     "wilgotność, czystość), ale równolegle umów wizytę u lekarza weterynarii zajmującego się "
     "gadami." + NOTE),
    ("Odmowa jedzenia: najczęstsze przyczyny",
     "feeding", None,
     "Węże zdarza się odmawiać jedzenia z powodów niegroźnych: zbliżającej się wylinki, stresu po "
     "przeprowadzce, sezonowego spadku apetytu czy okresu spoczynku. Częste przyczyny to też zbyt "
     "niska temperatura lub brak kryjówek.\n\nWażna jest masa ciała. Ważąc węża regularnie, "
     "zobaczysz, czy jest stabilna. Długa odmowa połączona ze spadkiem wagi, apatią lub innymi "
     "objawami to powód do wizyty u weterynarza." + NOTE),
    ("Podstawy warunków w terrarium",
     "husbandry", None,
     "Wąż potrzebuje gradientu temperatury (ciepłe i chłodniejsze miejsce), co najmniej dwóch "
     "kryjówek, dostępu do świeżej wody i regularnego czyszczenia. Mierz temperaturę "
     "termometrem w kilku miejscach, a nie na oko.\n\nNowe zwierzę warto na początku trzymać "
     "oddzielnie w kwarantannie, zanim trafi do innych węży." + NOTE),
    ("Pyton królewski: podstawy opieki",
     "feeding", "Pyton królewski",
     "Pyton królewski to spokojny gatunek chętnie wybierany przez początkujących. Bywa wybredny "
     "w jedzeniu i miewa okresy odmowy pokarmu, co samo w sobie nie musi oznaczać choroby, ale "
     "wymaga obserwacji masy ciała.\n\nWażne są kryjówki, stabilne warunki i unikanie "
     "częstego niepokojenia po karmieniu." + NOTE),
]


def run():
    with SessionLocal() as db:
        mod = db.scalar(select(User).where(User.email == MOD_EMAIL))
        if mod is None:
            mod = User(email=MOD_EMAIL, password_hash=hash_password(MOD_PASSWORD), role="moderator")
            db.add(mod)
            db.flush()
        admin = db.scalar(select(User).where(User.email == "admin@snakelog.pl"))
        if admin is None:
            db.add(User(email="admin@snakelog.pl", password_hash=hash_password(MOD_PASSWORD), role="admin"))
        for title, topic, species_name, body in ARTICLES:
            if db.scalar(select(Article).where(Article.title == title)):
                continue
            species = (
                db.scalar(select(Species).where(Species.name == species_name))
                if species_name else None
            )
            article = Article(
                author_id=mod.id, title=title, topic=topic,
                species_id=species.id if species else None, status="published",
            )
            db.add(article)
            db.flush()
            db.add(ArticleVersion(article_id=article.id, editor_id=mod.id, body=body))
        db.commit()
        print(f"Artykuły gotowe. Moderator: {MOD_EMAIL}  Hasło: {MOD_PASSWORD}")


if __name__ == "__main__":
    run()