"""Validate and index reviewed reference-note manifests using the existing store."""

import argparse
import asyncio
import json
from pathlib import Path

from app.database.session import get_session_maker
from app.schemas.admin import KnowledgeDocumentWrite
from app.services.knowledge_service import ingest


def load_bundle(path: Path) -> list[KnowledgeDocumentWrite]:
    if path.stat().st_size > 1_000_000:
        raise ValueError("Manifest exceeds 1 MB")
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list) or not 1 <= len(records) <= 100:
        raise ValueError("Manifest must contain 1–100 sources")
    documents = [KnowledgeDocumentWrite(**record, permissions_confirmed=True, reason="Operator-reviewed source manifest") for record in records]
    if len({document.source_key for document in documents}) != len(documents):
        raise ValueError("Duplicate source keys in manifest")
    return documents


async def run(documents: list[KnowledgeDocumentWrite]) -> None:
    async with get_session_maker()() as db:
        for document in documents:
            count = await ingest(db, **document.model_dump(exclude={"permissions_confirmed", "reason"}))
            print(f"{document.source_key}: {count} passages")


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate or index an operator-reviewed knowledge manifest")
    parser.add_argument("--file", required=True)
    parser.add_argument("--approve", action="store_true", help="Confirm source accuracy and permission, then write to the configured database")
    args = parser.parse_args()
    documents = load_bundle(Path(args.file))
    if args.approve:
        asyncio.run(run(documents))
    else:
        print(f"Validated {len(documents)} source records; no database writes (review and use --approve to index)")


if __name__ == "__main__":
    main()
