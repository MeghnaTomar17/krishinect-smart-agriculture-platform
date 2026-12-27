"""Admin, report and knowledge search DTOs. No private field or message content."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.field import StrictModel
from app.schemas.mandi import MandiSourceStatus


class ReportCreate(StrictModel):
    listing_id: uuid.UUID
    reason: str = Field(min_length=3, max_length=500)


class ReportResolve(StrictModel):
    status: Literal["resolved", "dismissed"]
    note: str = Field(min_length=3, max_length=500)


class ReportRead(BaseModel):
    id: uuid.UUID
    listing_id: uuid.UUID
    listing_title: str
    reason: str
    status: str
    resolution_note: str | None
    created_at: datetime
    resolved_at: datetime | None


class ModerationAction(StrictModel):
    reason: str = Field(min_length=3, max_length=500)


class AdminUserRead(BaseModel):
    id: uuid.UUID
    email: str
    role: str
    is_active: bool
    created_at: datetime


class AdminListingRead(BaseModel):
    id: uuid.UUID
    title: str
    status: str
    farmer_name: str
    hidden_at: datetime | None
    hidden_reason: str | None
    created_at: datetime


class AuditRead(BaseModel):
    id: uuid.UUID
    actor_id: uuid.UUID | None
    action: str
    target_type: str
    target_id: uuid.UUID
    reason: str
    created_at: datetime


class AdminOverview(BaseModel):
    users_by_role: dict[str, int]
    suspended_users: int
    listings_by_status: dict[str, int]
    hidden_listings: int
    open_reports: int
    market_data_rows: int
    market_sources: list[MandiSourceStatus]
    weather_provider: str


class KnowledgePassage(BaseModel):
    document_title: str
    publisher: str
    licence: str
    url: str | None
    region: str | None
    crop: str | None
    published_on: date | None
    section: str | None
    excerpt: str


class KnowledgeSearchResult(BaseModel):
    """Cited retrieval only. Nothing here is generated text."""

    query: str
    mode: Literal["cited_search"] = "cited_search"
    corpus_documents: int
    sufficient_evidence: bool
    passages: list[KnowledgePassage]
