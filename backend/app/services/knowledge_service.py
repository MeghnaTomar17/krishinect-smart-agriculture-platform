"""Cited full-text search over documents the operator has approved.

Ingest with ``python -m app.services.knowledge_service --help``. The reviewed
starter manifest is not indexed automatically; an empty index reports insufficient evidence.
"""

import argparse
import asyncio
import hashlib
import re
from datetime import date
import uuid
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_session_maker
from app.models.governance import AdminAuditEvent, KnowledgeChunk, KnowledgeDocument
from app.schemas.admin import KnowledgeDocumentRead, KnowledgePassage, KnowledgeResourceRead, KnowledgeSearchResult
from app.schemas.common import PaginatedResponse
from app.utils.pagination import build_paginated_response
from fastapi import HTTPException

CHUNK_CHARACTERS = 1200
MAX_PASSAGES = 5


def split_document(text: str) -> list[tuple[str | None, str]]:
    """Split on Markdown headings, then on paragraphs, keeping each section title."""

    chunks: list[tuple[str | None, str]] = []
    section: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            chunks.append((section, "\n\n".join(buffer)))
            buffer.clear()

    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        block = block.strip()
        if not block:
            continue
        heading = re.match(r"#{1,6}\s+(.*)", block)
        if heading:
            flush()
            section = heading.group(1).split("\n")[0].strip()[:255]
            block = block[heading.end(1):].strip() if "\n" in block else ""
            if not block:
                continue
        # Split very long unbroken paragraphs too, without unbounded chunks.
        while len(block) > CHUNK_CHARACTERS:
            flush()
            split_at = block.rfind(" ", 0, CHUNK_CHARACTERS + 1)
            split_at = split_at if split_at > 0 else CHUNK_CHARACTERS
            chunks.append((section, block[:split_at]))
            block = block[split_at:].lstrip()
        if buffer and sum(map(len, buffer)) + 2 * len(buffer) + len(block) > CHUNK_CHARACTERS:
            flush()
        if block:
            buffer.append(block)
    flush()
    return chunks


async def ingest(db: AsyncSession, text: str, *, source_key: str, title: str, publisher: str, licence: str,
                 url: str | None = None, region: str | None = None, crop: str | None = None,
                 category: str = "general", published_on: date | None = None, verified_on: date | None = None,
                 actor_id: uuid.UUID | None = None, reason: str | None = None) -> int:
    """Index one document. The same content is a no-op; changed content replaces it."""

    if not all(value.strip() for value in (source_key, title, publisher, licence)):
        raise ValueError("source_key, title, publisher and licence are required")
    chunks = split_document(text)
    if not chunks:
        raise ValueError("The document has no text")
    digest = hashlib.sha256(text.encode()).hexdigest()
    await db.execute(select(func.pg_advisory_xact_lock(func.hashtext("knowledge:" + source_key))))
    document = (
        await db.execute(select(KnowledgeDocument).where(KnowledgeDocument.source_key == source_key))
    ).scalar_one_or_none()
    if document is None:
        document = KnowledgeDocument(source_key=source_key, content_sha256="")
        db.add(document)
    unchanged = document.content_sha256 == digest
    document.title, document.publisher, document.licence = title, publisher, licence
    document.url, document.region, document.crop = url, region, crop
    document.category, document.published_on, document.verified_on = category, published_on, verified_on
    document.content_sha256 = digest
    await db.flush()
    if not unchanged:
        await db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document.id))
        db.add_all(
            KnowledgeChunk(document_id=document.id, position=index, section=section, content=content)
            for index, (section, content) in enumerate(chunks)
        )
    if actor_id is not None:
        db.add(AdminAuditEvent(actor_id=actor_id, action="knowledge_upsert", target_type="knowledge_document", target_id=document.id, reason=reason or "Approved source import"))
    await db.commit()
    return len(chunks)


async def list_documents(db: AsyncSession, page: int, page_size: int) -> PaginatedResponse[KnowledgeDocumentRead]:
    total = await db.scalar(select(func.count(KnowledgeDocument.id))) or 0
    rows = (await db.execute(select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc(), KnowledgeDocument.id)
                             .offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return PaginatedResponse[KnowledgeDocumentRead](**build_paginated_response([KnowledgeDocumentRead.model_validate(row) for row in rows], total, page, page_size))


async def list_resources(db: AsyncSession, page: int, page_size: int, category: str | None = None) -> PaginatedResponse[KnowledgeDocumentRead]:
    statement = select(KnowledgeDocument)
    count = select(func.count(KnowledgeDocument.id))
    if category:
        statement = statement.where(KnowledgeDocument.category == category)
        count = count.where(KnowledgeDocument.category == category)
    total = await db.scalar(count) or 0
    rows = (await db.execute(statement.order_by(KnowledgeDocument.category, KnowledgeDocument.title, KnowledgeDocument.id)
                             .offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return PaginatedResponse[KnowledgeDocumentRead](**build_paginated_response([KnowledgeDocumentRead.model_validate(row) for row in rows], total, page, page_size))


async def get_resource(db: AsyncSession, source_key: str) -> KnowledgeResourceRead:
    document = (await db.execute(select(KnowledgeDocument).where(KnowledgeDocument.source_key == source_key))).scalar_one_or_none()
    if document is None:
        raise HTTPException(404, "Knowledge resource not found")
    chunks = (await db.execute(select(KnowledgeChunk).where(KnowledgeChunk.document_id == document.id)
                               .order_by(KnowledgeChunk.position))).scalars().all()
    text = "\n\n".join((f"## {chunk.section}\n\n" if chunk.section else "") + chunk.content for chunk in chunks)
    return KnowledgeResourceRead.model_validate({**KnowledgeDocumentRead.model_validate(document).model_dump(), "text": text})


async def remove_document(db: AsyncSession, document_id: uuid.UUID, actor_id: uuid.UUID, reason: str) -> None:
    document = await db.get(KnowledgeDocument, document_id)
    if document is None:
        raise HTTPException(404, "Knowledge source not found")
    await db.execute(select(func.pg_advisory_xact_lock(func.hashtext("knowledge:" + document.source_key))))
    result = await db.execute(delete(KnowledgeDocument).where(KnowledgeDocument.id == document_id))
    if not result.rowcount:
        raise HTTPException(404, "Knowledge source not found")
    db.add(AdminAuditEvent(actor_id=actor_id, action="knowledge_remove", target_type="knowledge_document", target_id=document_id, reason=reason))
    await db.commit()


async def search(db: AsyncSession, query: str, crop: str | None, category: str | None = None) -> KnowledgeSearchResult:
    vector = func.to_tsvector("english", func.coalesce(KnowledgeChunk.section, "") + " " + KnowledgeChunk.content)
    terms = func.websearch_to_tsquery("english", query)
    statement = (
        select(
            KnowledgeChunk,
            KnowledgeDocument,
            func.ts_headline("english", KnowledgeChunk.content, terms, "MaxWords=60, MinWords=25, StartSel='', StopSel=''"),
        )
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .where(vector.op("@@")(terms))
        .order_by(func.ts_rank(vector, terms).desc(), KnowledgeChunk.id)
        .limit(MAX_PASSAGES)
    )
    if crop:
        statement = statement.where(func.lower(KnowledgeDocument.crop) == crop.strip().lower())
    if category:
        statement = statement.where(KnowledgeDocument.category == category)
    rows = (await db.execute(statement)).all()
    passages = [
        KnowledgePassage(
            source_key=document.source_key, document_title=document.title, publisher=document.publisher, licence=document.licence,
            url=document.url, region=document.region, crop=document.crop,
            category=document.category, published_on=document.published_on, verified_on=document.verified_on,
            section=chunk.section, excerpt=excerpt,
        )
        for chunk, document, excerpt in rows
    ]
    return KnowledgeSearchResult(
        query=query,
        corpus_documents=await db.scalar(select(func.count(KnowledgeDocument.id))) or 0,
        sufficient_evidence=bool(passages),
        passages=passages,
    )


async def _run(arguments: argparse.Namespace) -> None:
    text = Path(arguments.file).read_text(encoding="utf-8")
    values = {name: getattr(arguments, name) for name in
              ("source_key", "title", "publisher", "licence", "url", "region", "crop", "category", "published_on", "verified_on")}
    async with get_session_maker()() as session:
        print(f"chunks={await ingest(session, text, **values)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Index an approved agriculture document")
    parser.add_argument("--file", required=True, help="UTF-8 text or Markdown")
    for name in ("source-key", "title", "publisher", "licence"):
        parser.add_argument(f"--{name}", required=True)
    for name in ("url", "region", "crop"):
        parser.add_argument(f"--{name}")
    parser.add_argument("--category", default="general")
    parser.add_argument("--published-on", type=date.fromisoformat)
    parser.add_argument("--verified-on", type=date.fromisoformat, required=True)
    asyncio.run(_run(parser.parse_args()))


if __name__ == "__main__":
    main()
