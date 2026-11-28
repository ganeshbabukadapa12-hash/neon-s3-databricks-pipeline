"""Unit tests for Pydantic schemas and FastAPI validation endpoint."""

from validate_migrate.main import validate_endpoint
from validate_migrate.schemas import ValidationRequest, validate_records

SAMPLE_5_TRANSFORMED = [
    {
        "note_id": 1,
        "clean_text": "URGENT: API gateway 502 error in prod! check logs #ops #p1",
        "category": "ops",
        "priority": 1,
        "tags": ["ops", "p1"],
        "word_count": 11,
    },
    {
        "note_id": 13,
        "clean_text": "[HOTFIX] webhook signature verification failing #eng #p1",
        "category": "engineering",
        "priority": 1,
        "tags": ["eng", "p1"],
        "word_count": 7,
    },
    {
        "note_id": 16,
        "clean_text": "ALERT: SSL cert for api.example.com expires in 7 days!! #sec #p1",
        "category": "security",
        "priority": 1,
        "tags": ["sec", "p1"],
        "word_count": 11,
    },
    {
        "note_id": 20,
        "clean_text": "CRITICAL!! Database connection pool exhausted on checkout #ops #p1",
        "category": "ops",
        "priority": 1,
        "tags": ["ops", "p1"],
        "word_count": 9,
    },
    {
        "note_id": 19,
        "clean_text": "need to bump postgres minor version & test failover #db #ops #p2",
        "category": "ops",
        "priority": 2,
        "tags": ["db", "ops", "p2"],
        "word_count": 12,
    },
]


def test_five_needed_rows_pass_pydantic():
    result = validate_records(SAMPLE_5_TRANSFORMED)
    assert result.total_received == 5
    assert result.valid_count == 5
    assert result.invalid_count == 0


def test_invalid_priority_is_rejected():
    bad_record = {**SAMPLE_5_TRANSFORMED[0], "priority": 4}
    result = validate_records([*SAMPLE_5_TRANSFORMED, bad_record])
    assert result.valid_count == 5
    assert result.invalid_count == 1


def test_fastapi_validate_endpoint():
    resp = validate_endpoint(ValidationRequest(records=SAMPLE_5_TRANSFORMED))
    assert resp.valid_count == 5
    assert resp.invalid_count == 0
