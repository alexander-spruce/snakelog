from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.photos import UPLOAD_DIR

import logging
import time

from fastapi import Request

from app.logging_config import setup_logging
from app.security import decode_token

from app.routers import (
    admin, alerts, auth, carelog, forum, knowledge, moderation, products,
    reminders, reports, snakes, vet,
)

setup_logging()
http_log = logging.getLogger("snakelog.http")

app = FastAPI(title="SnakeLog API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _who(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return "gość"
    try:
        return str(decode_token(auth[7:]).get("sub", "?"))[:8]
    except Exception:
        return "zły-token"


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    path = request.url.path
    try:
        response = await call_next(request)
    except Exception:
        http_log.exception("%s %s %s -> BŁĄD 500", _who(request), request.method, path)
        raise
    if path != "/health" and not path.startswith("/api/uploads"):
        ms = (time.perf_counter() - start) * 1000
        level = logging.WARNING if response.status_code >= 400 else logging.INFO
        http_log.log(
            level, "%s %s %s -> %s %.0fms",
            _who(request), request.method, path, response.status_code, ms,
        )
    return response

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/api/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

app.include_router(auth.router)
app.include_router(snakes.router)
app.include_router(carelog.router)
app.include_router(reminders.router)
app.include_router(alerts.router)
app.include_router(admin.router)
app.include_router(vet.router)
app.include_router(knowledge.router)
app.include_router(moderation.router)
app.include_router(forum.router)
app.include_router(reports.router)
app.include_router(products.router)
@app.get("/health")
def health():
    return {"status": "ok"}