"""Pydantic-схемы входных данных. Ответы собираются сериализаторами (см. serializers.py)."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Lang = Literal["uz", "uz_cyrl", "ru", "en"]


class OrderItemIn(BaseModel):
    ticket_type_id: int
    qty: int = Field(ge=1, le=20)


class OrderIn(BaseModel):
    event_id: int
    items: list[OrderItemIn] = Field(min_length=1, max_length=10)
    promo_code: str | None = Field(default=None, max_length=40)
    provider: Literal["click", "payme", "manual", "telegram"] = "manual"


class ScanIn(BaseModel):
    token: str = Field(min_length=8, max_length=400)


class SupportIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class Translations(BaseModel):
    uz: str = ""
    uz_cyrl: str = ""
    ru: str = ""
    en: str = ""


class TicketTypeIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int | None = None
    title: Translations = Translations()
    price: int = Field(default=0, ge=0)
    early_price: int | None = Field(default=None, ge=0)
    early_until: datetime | None = None
    currency: str = "UZS"
    quantity: int = Field(default=0, ge=0)
    max_per_user: int = Field(default=6, ge=1, le=100)
    sale_start: datetime | None = None
    sale_end: datetime | None = None
    is_active: bool = True
    sort_order: int = 0


class EventIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    slug: str | None = None
    title: Translations
    description: Translations = Translations()
    program: Translations = Translations()
    category: str = "festival"
    venue_name: str | None = None
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    starts_at: datetime
    ends_at: datetime | None = None
    status: Literal["draft", "published", "hidden"] = "draft"
    cover_url: str | None = None
    gallery: list[str] = []
    video_url: str | None = None
    currency: str = "UZS"
    is_featured: bool = False
    sort_order: int = 0
    ticket_types: list[TicketTypeIn] | None = None

    @field_validator("gallery")
    @classmethod
    def _limit_gallery(cls, value: list[str]) -> list[str]:
        return value[:20]


class EventStatusIn(BaseModel):
    status: Literal["draft", "published", "hidden"]


class PromoIn(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    event_id: int | None = None
    percent: int = Field(default=0, ge=0, le=100)
    amount: int = Field(default=0, ge=0)
    usage_limit: int = Field(default=0, ge=0)
    valid_until: datetime | None = None
    is_active: bool = True


class BroadcastIn(BaseModel):
    text: str = Field(min_length=1, max_length=3500)
    photo_url: str | None = None
    button_text: str | None = Field(default=None, max_length=40)
    button_url: str | None = None
    segment: Literal["all", "buyers", "no_tickets"] = "all"


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    brand_name: str | None = None
    accent_color: str | None = None
    logo_url: str | None = None
    support_contact: str | None = None
    support_url: str | None = None
    payments_note: str | None = None
    card_number: str | None = None
    card_holder: str | None = None
    enabled_providers: list[str] | None = None
    welcome_text: Translations | None = None
    terms_url: str | None = None


class RoleIn(BaseModel):
    role: Literal["owner", "manager", "scanner", "user"]


class ConfirmIn(BaseModel):
    note: str | None = Field(default=None, max_length=300)


class VenueIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    city: str | None = None
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    cover_url: str | None = None
    description: Translations = Field(default_factory=Translations)
    is_pinned: bool = False
    sort_order: int = 0
