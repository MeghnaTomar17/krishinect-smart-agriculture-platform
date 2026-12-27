"""Cited full-text search over documents the operator has approved.

Ingest with ``python -m app.services.knowledge_service --help``. The repository
ships no corpus: an empty index reports insufficient evidence.
"""

import argparse
import asyncio
import hashlib
import re
from datetime import date
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_session_maker
from app.models.governance import KnowledgeChunk, KnowledgeDocument
from app.schemas.admin import KnowledgePassage, KnowledgeSearchResult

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
        if buffer and sum(map(len, buffer)) + len(block) > CHUNK_CHARACTERS:
            flush()
        buffer.append(block)
    flush()
    return chunks


async def ingest(db: AsyncSession, text: str, *, source_key: str, title: str, publisher: str, licence: str,
                 url: str | None = None, region: str | None = None, crop: str | None = None,
                 published_on: date | None = None) -> int:
    """Index one document. The same content is a no-op; changed content replaces it."""

    if not all(value.strip() for value in (source_key, title, publisher, licence)):
        raise ValueError("source_key, title, publisher and licence are required")
    chunks = split_document(text)
    if not chunks:
        raise ValueError("The document has no text")
    digest = hashlib.sha256(text.encode()).hexdigest()
    document = (
        await db.execute(select(KnowledgeDocument).where(KnowledgeDocument.source_key == source_key))
    ).scalar_one_or_none()
    if document is None:
        document = KnowledgeDocument(source_key=source_key, content_sha256="")
        db.add(document)
    unchanged = document.content_sha256 == digest
    document.title, document.publisher, document.licence = title, publisher, licence
    document.url, document.region, document.crop, document.published_on = url, region, crop, published_on
    document.content_sha256 = digest
    await db.flush()
    if not unchanged:
        await db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document.id))
        db.add_all(
            KnowledgeChunk(document_id=document.id, position=index, section=section, content=content)
            for index, (section, content) in enumerate(chunks)
        )
    await db.commit()
    return len(chunks)


async def search(db: AsyncSession, query: str, crop: str | None) -> KnowledgeSearchResult:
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
    rows = (await db.execute(statement)).all()
    passages = [
        KnowledgePassage(
            document_title=document.title, publisher=document.publisher, licence=document.licence,
            url=document.url, region=document.region, crop=document.crop,
            published_on=document.published_on, section=chunk.section, excerpt=excerpt,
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
              ("source_key", "title", "publisher", "licence", "url", "region", "crop", "published_on")}
    async with get_session_maker()() as session:
        print(f"chunks={await ingest(session, text, **values)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Index an approved agriculture document")
    parser.add_argument("--file", required=True, help="UTF-8 text or Markdown")
    for name in ("source-key", "title", "publisher", "licence"):
        parser.add_argument(f"--{name}", required=True)
    for name in ("url", "region", "crop"):
        parser.add_argument(f"--{name}")
    parser.add_argument("--published-on", type=date.fromisoformat)
    asyncio.run(_run(parser.parse_args()))


if __name__ == "__main__":
    main()
