"""Pydantic v2 validation schemas matching Neon `processed_notes`."""

from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError


class TransformedNote(BaseModel):
    """Strict schema for each of the 5 needed transformed rows before Neon migration."""

    note_id: int = Field(gt=0)
    clean_text: str = Field(min_length=5, max_length=2000)
    category: Literal["ops", "security", "finance", "engineering", "docs", "general"]
    priority: int = Field(ge=1, le=2, description="Only P1 and P2 rows are migrated")
    tags: list[str] = Field(default_factory=list)
    word_count: int = Field(gt=0)


class InvalidNote(BaseModel):
    """Represents a transformed row that failed Pydantic validation."""

    raw_record: dict[str, Any]
    errors: list[str]


class ValidationRequest(BaseModel):
    records: list[dict[str, Any]]


class ValidationResponse(BaseModel):
    total_received: int
    valid_count: int
    invalid_count: int
    valid_notes: list[TransformedNote]
    invalid_notes: list[InvalidNote]


def validate_records(records: list[dict[str, Any]]) -> ValidationResponse:
    """Validate raw dicts against TransformedNote and separate valid vs. invalid rows."""
    valid_notes: list[TransformedNote] = []
    invalid_notes: list[InvalidNote] = []

    for record in records:
        try:
            valid_notes.append(TransformedNote.model_validate(record))
        except ValidationError as exc:
            errors = [f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in exc.errors()]
            invalid_notes.append(InvalidNote(raw_record=record, errors=errors))

    return ValidationResponse(
        total_received=len(records),
        valid_count=len(valid_notes),
        invalid_count=len(invalid_notes),
        valid_notes=valid_notes,
        invalid_notes=invalid_notes,
    )
