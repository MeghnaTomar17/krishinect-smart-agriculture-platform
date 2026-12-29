import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.admin import KnowledgeDocumentWrite
from app.services.knowledge_bundle import load_bundle
from app.services.knowledge_service import split_document


def test_starter_catalogue_has_attributed_categorized_and_verified_records():
    path = Path(__file__).resolve().parents[1] / "knowledge" / "starter_corpus.json"
    records = load_bundle(path)
    assert len(records) == 15
    assert sum(item.category == "government-scheme" for item in records) == 7
    assert all(item.url and item.url.startswith("https://") for item in records)
    assert all(item.publisher and item.licence and item.verified_on for item in records)
    assert {item.category for item in records} >= {
        "government-scheme", "crop-practices", "soil-nutrients", "water-management",
        "pest-management", "plant-health", "sustainable-practices", "post-harvest",
    }


def test_starter_catalogue_rejects_duplicate_source_keys(tmp_path):
    path = tmp_path / "duplicate.json"
    item = {
        "source_key": "duplicate", "title": "Test", "publisher": "Publisher", "licence": "Summary",
        "url": "https://example.gov.in", "category": "general", "verified_on": "2026-12-28",
        "text": "A short reference.",
    }
    path.write_text(json.dumps([item, item]), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate source keys"):
        load_bundle(path)


def test_additional_catalogue_preserves_starter_and_has_unique_attributed_resources():
    folder = Path(__file__).resolve().parents[1] / "knowledge"
    starter = load_bundle(folder / "starter_corpus.json")
    additional = load_bundle(folder / "additional_corpus.json")
    combined = starter + additional
    assert len(starter) == 15 and len(additional) == 20
    assert len({item.source_key for item in combined}) == 35
    assert len({item.title.casefold() for item in combined}) == 35
    assert len({item.url for item in combined}) == 35
    assert {item.category for item in additional} <= {item.category for item in starter}
    assert all(item.url.startswith("https://") and item.publisher and item.licence and item.verified_on
               for item in additional)
    assert all(split_document(item.text) for item in combined)


def test_knowledge_sources_require_https_and_category_key():
    base = {
        "source_key": "test-source", "title": "Test", "publisher": "Publisher", "licence": "Summary",
        "permissions_confirmed": True, "reason": "reviewed source", "text": "Original short summary.",
    }
    with pytest.raises(ValidationError):
        KnowledgeDocumentWrite(**base, url="http://example.gov.in")
    with pytest.raises(ValidationError):
        KnowledgeDocumentWrite(**base, category="Government Scheme")
    item = KnowledgeDocumentWrite(**base, url="https://example.gov.in", category="government-scheme", verified_on="2026-12-28")
    assert item.category == "government-scheme" and item.verified_on.isoformat() == "2026-12-28"


def test_document_split_keeps_section_and_bounds_long_paragraphs():
    chunks = split_document("# Heading\n\n" + ("word " * 1_000))
    assert len(chunks) > 1
    assert all(section == "Heading" and len(content) <= 1200 for section, content in chunks)
