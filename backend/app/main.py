from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.photos import UPLOAD_DIR

from app.routers import (
    admin, alerts, auth, carelog, forum, knowledge, moderation, products,
    reminders, reports, snakes, vet,
)

app = FastAPI(title="SnakeLog API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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