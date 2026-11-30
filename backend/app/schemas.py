import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.vet_symptoms import SYMPTOM_BY_ID, TOPICS
from app.product_catalog import PRODUCT_CATEGORIES

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class SpeciesOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    feed_interval_days: int
    care_notes: str | None = None


SnakeStatus = Literal["active", "quarantine", "rest"]


class SnakeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    species_id: int
    birth_date: date | None = None
    status: SnakeStatus = "active"


class SnakeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    species_id: int | None = None
    birth_date: date | None = None
    status: SnakeStatus | None = None


class SnakeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    species_id: int
    birth_date: date | None
    photo_url: str | None
    status: str

EventType = Literal["weighing", "feeding", "shed", "other"]
SHED_CATEGORIES = {"complete", "incomplete"}
OTHER_CATEGORIES = {"equipment", "cleaning", "medication", "rest", "quarantine"}


class CareEventCreate(BaseModel):
    type: EventType
    event_date: date
    weight_g: float | None = Field(default=None, gt=0)
    food_type: str | None = Field(default=None, max_length=80)
    eaten: bool | None = None
    note_category: str | None = Field(default=None, max_length=32)
    note: str | None = None

    @model_validator(mode="after")
    def check_by_type(self):
        if self.event_date > date.today():
            raise ValueError("Data nie może być z przyszłości")
        if self.type == "weighing" and self.weight_g is None:
            raise ValueError("Ważenie wymaga wagi w gramach")
        if self.type == "feeding" and self.eaten is None:
            raise ValueError("Karmienie wymaga informacji, czy wąż zjadł")
        if self.type == "shed" and self.note_category not in SHED_CATEGORIES:
            raise ValueError("Wylinka: note_category to 'complete' lub 'incomplete'")
        if self.type == "other" and self.note_category not in OTHER_CATEGORIES:
            raise ValueError(f"Inne: note_category to jedno z {sorted(OTHER_CATEGORIES)}")
        return self


class CareEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    snake_id: uuid.UUID
    type: str
    event_date: date
    weight_g: float | None
    food_type: str | None
    eaten: bool | None
    note_category: str | None
    note: str | None


class SnakeCard(BaseModel):
    snake: SnakeOut
    last_weighing_date: date | None = None
    last_weight_g: float | None = None
    weight_change_g: float | None = None  # różnica względem poprzedniego ważenia
    last_feeding_date: date | None = None
    last_feeding_eaten: bool | None = None
    last_shed_date: date | None = None


class WeightPoint(BaseModel):
    date: date
    weight_g: float

ReminderType = Literal["feeding", "weighing", "cleaning"]
ReminderStatus = Literal["active", "paused"]


class ReminderCreate(BaseModel):
    type: ReminderType
    interval_days: int = Field(ge=1, le=365)
    next_due: date | None = None  # puste = ostatni wpis + interwał


class ReminderUpdate(BaseModel):
    interval_days: int | None = Field(default=None, ge=1, le=365)
    next_due: date | None = None
    status: ReminderStatus | None = None


class ReminderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    snake_id: uuid.UUID
    type: str
    next_due: date
    interval_days: int
    channel: str
    status: str

class AlertOut(BaseModel):
    id: uuid.UUID
    snake_id: uuid.UUID
    snake_name: str
    type: str
    message: str
    is_read: bool
    created_at: datetime


class UnreadCount(BaseModel):
    count: int


class AlertRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: str
    threshold: float
    window_days: int
    enabled: bool


class AlertRuleUpdate(BaseModel):
    threshold: float | None = Field(default=None, gt=0)
    window_days: int | None = Field(default=None, ge=1, le=365)
    enabled: bool | None = None

class ForgotPassword(BaseModel):
    email: EmailStr


class ResetPassword(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class ProfileUpdate(BaseModel):
    email: EmailStr
    current_password: str

class ConsultationCreate(BaseModel):
    symptoms: list[str] = Field(default_factory=list)
    conditions_ok: bool | None = None  # None = nie wiem
    duration_days: int | None = Field(default=None, ge=0, le=365)

    @field_validator("symptoms")
    @classmethod
    def known_symptoms(cls, value: list[str]) -> list[str]:
        unknown = [s for s in value if s not in SYMPTOM_BY_ID]
        if unknown:
            raise ValueError(f"Nieznane objawy: {unknown}")
        return list(dict.fromkeys(value))


class ConsultationOut(BaseModel):
    id: uuid.UUID
    snake_id: uuid.UUID
    created_at: datetime
    severity: str
    recommendation: str
    findings: list[str]
    topics: list[str]
    symptoms: list[str]
    conditions_ok: bool | None
    duration_days: int | None


class SymptomQuestion(BaseModel):
    id: str
    label: str

ArticleStatus = Literal["draft", "pending", "published", "rejected"]


class ArticleWrite(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=20, max_length=20000)
    species_id: int | None = None
    topic: str | None = None
    submit: bool = True  # true = do moderacji, false = szkic

    @field_validator("title", "body")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("topic")
    @classmethod
    def known_topic(cls, value: str | None) -> str | None:
        if value is not None and value not in TOPICS:
            raise ValueError("Nieznany temat")
        return value


class ArticleListItem(BaseModel):
    id: uuid.UUID
    title: str
    species_id: int | None
    topic: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class ArticleOut(ArticleListItem):
    body: str
    is_author: bool
    version_count: int


class ArticleVersionOut(BaseModel):
    id: uuid.UUID
    created_at: datetime
    body: str


class ModerationItem(ArticleOut):
    author_email: str


class ArticleLink(BaseModel):
    id: uuid.UUID
    title: str
    topic: str | None


class ConsultationFull(ConsultationOut):
    articles: list[ArticleLink] = Field(default_factory=list)

class CategoryOut(BaseModel):
    id: int
    name: str
    description: str | None
    sort_order: int
    thread_count: int = 0


class CategoryWrite(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    sort_order: int = Field(default=0, ge=0, le=1000)


def _clean(value: str) -> str:
    value = value.strip()
    if len(value) < 3:
        raise ValueError("Tekst jest za krótki")
    return value


class ThreadCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=3, max_length=5000)

    @field_validator("title", "body")
    @classmethod
    def clean(cls, value: str) -> str:
        return _clean(value)


class PostCreate(BaseModel):
    body: str = Field(min_length=3, max_length=5000)

    @field_validator("body")
    @classmethod
    def clean(cls, value: str) -> str:
        return _clean(value)


class LockUpdate(BaseModel):
    locked: bool


class ThreadListItem(BaseModel):
    id: uuid.UUID
    title: str
    author_label: str
    author_is_staff: bool
    created_at: datetime
    last_activity: datetime
    post_count: int
    is_locked: bool


class ThreadListOut(BaseModel):
    category: CategoryOut
    threads: list[ThreadListItem]


class PostOut(BaseModel):
    id: uuid.UUID
    author_label: str
    author_is_staff: bool
    body: str
    created_at: datetime
    reactions: int
    reacted_by_me: bool
    can_delete: bool


class ThreadOut(BaseModel):
    id: uuid.UUID
    title: str
    category_id: int
    category_name: str
    author_label: str
    is_locked: bool
    created_at: datetime
    can_post: bool
    can_moderate: bool
    posts: list[PostOut]


class ReactionOut(BaseModel):
    reactions: int
    reacted: bool


class ReportCreate(BaseModel):
    target_type: Literal["article", "thread", "post", "review", "product"]
    target_id: uuid.UUID
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        return _clean(value)


class ReportOut(BaseModel):
    id: uuid.UUID
    target_type: str
    target_id: uuid.UUID
    reason: str
    status: str
    created_at: datetime
    reporter_email: str
    target_exists: bool
    target_title: str | None = None
    target_excerpt: str | None = None
    target_link: str | None = None

class ProductCategoryOut(BaseModel):
    id: str
    label: str


class ProductCreate(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    category: str
    url: str | None = Field(default=None, max_length=500)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _clean(value)

    @field_validator("category")
    @classmethod
    def known_category(cls, value: str) -> str:
        if value not in PRODUCT_CATEGORIES:
            raise ValueError("Nieznana kategoria")
        return value

    @field_validator("url")
    @classmethod
    def check_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        if not value.lower().startswith(("http://", "https://")):
            raise ValueError("Adres musi zaczynać się od http:// lub https://")
        return value


class ReviewWrite(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=3, max_length=2000)

    @field_validator("comment")
    @classmethod
    def clean_comment(cls, value: str) -> str:
        return _clean(value)


class ProductOut(BaseModel):
    id: uuid.UUID
    name: str
    category: str
    url: str | None
    status: str
    avg_rating: float | None
    review_count: int
    is_mine: bool
    created_at: datetime


class ReviewOut(BaseModel):
    id: uuid.UUID
    author_label: str
    rating: int
    comment: str
    created_at: datetime
    is_mine: bool
    can_delete: bool


class ProductDetail(ProductOut):
    reviews: list[ReviewOut]
    can_review: bool


class ProductModerationItem(ProductOut):
    submitter_email: str | None = None

class AdminUserOut(BaseModel):
    id: uuid.UUID
    email: str
    role: str
    is_blocked: bool
    created_at: datetime
    snake_count: int
    is_me: bool


class AdminUserUpdate(BaseModel):
    role: Literal["user", "moderator", "admin"] | None = None
    is_blocked: bool | None = None


class SpeciesWrite(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    feed_interval_days: int = Field(ge=1, le=90)
    care_notes: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        return value.strip()