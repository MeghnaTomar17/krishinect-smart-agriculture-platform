"""Admin, report and knowledge search DTOs. No private field or message content."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator
from urllib.parse import urlsplit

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
    source_key: str
    document_title: str
    publisher: str
    licence: str
    url: str | None
    region: str | None
    crop: str | None
    category: str
    published_on: date | None
    verified_on: date | None
    section: str | None
    excerpt: str


class KnowledgeSearchResult(BaseModel):
    """Cited retrieval only. Nothing here is generated text."""

    query: str
    mode: Literal["cited_search"] = "cited_search"
    corpus_documents: int
    sufficient_evidence: bool
    passages: list[KnowledgePassage]


class KnowledgeDocumentWrite(StrictModel):
    source_key: str = Field(min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9_.-]+$")
    title: str = Field(min_length=1, max_length=255)
    publisher: str = Field(min_length=1, max_length=255)
    licence: str = Field(min_length=1, max_length=255)
    url: str | None = Field(default=None, max_length=512)
    region: str | None = Field(default=None, max_length=128)
    crop: str | None = Field(default=None, max_length=128)
    category: str = Field(default="general", min_length=1, max_length=64, pattern=r"^[a-z0-9-]+$")
    published_on: date | None = None
    verified_on: date
    text: str = Field(min_length=1, max_length=100_000)
    permissions_confirmed: Literal[True]
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("url")
    @classmethod
    def safe_source_url(cls, value: str | None) -> str | None:
        if value is not None:
            parts = urlsplit(value)
            if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
                raise ValueError("Source URL must be HTTPS without credentials")
        return value


class KnowledgeDocumentRead(BaseModel):
    id: uuid.UUID
    source_key: str
    title: str
    publisher: str
    licence: str
    url: str | None
    region: str | None
    crop: str | None
    category: str
    published_on: date | None
    verified_on: date | None
    content_sha256: str
    model_config = {"from_attributes": True}


class KnowledgeResourceRead(KnowledgeDocumentRead):
    text: str


class MandiExportImport(StrictModel):
    csv_text: str = Field(min_length=1, max_length=500_000)
    unit: Literal["kg", "quintal", "tonne"]
    permissions_confirmed: Literal[True]
    reason: str = Field(min_length=3, max_length=500)


class MandiImportSummary(BaseModel):
    inserted_count: int
    updated_count: int
    unchanged_count: int
    rejected_count: int
    latest_observation: date | None
    rejections: list[dict]
    model_config = {"from_attributes": True}


class CategoryCreate(StrictModel):
    name: str = Field(min_length=1, max_length=128)
    slug: str = Field(min_length=1, max_length=128, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    reason: str = Field(min_length=3, max_length=500)
