"""FastAPI validation & migration service (runs locally with Uvicorn or on AWS Lambda via Mangum)."""

from fastapi import FastAPI
from mangum import Mangum

try:
    from .db import upsert_migrated_notes
    from .schemas import ValidationRequest, ValidationResponse, validate_records
except ImportError:
    from db import upsert_migrated_notes
    from schemas import ValidationRequest, ValidationResponse, validate_records

app = FastAPI(title="Notes Validation & Neon Migration API", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/validate", response_model=ValidationResponse)
def validate_endpoint(payload: ValidationRequest) -> ValidationResponse:
    """Validate transformed S3 records with Pydantic."""
    return validate_records(payload.records)


@app.post("/migrate")
def migrate_endpoint(payload: ValidationRequest) -> dict[str, object]:
    """Validate records with Pydantic and upsert valid rows into Neon."""
    result = validate_records(payload.records)
    migrated_count = upsert_migrated_notes(result.valid_notes)
    return {
        "total_received": result.total_received,
        "migrated_count": migrated_count,
        "invalid_count": result.invalid_count,
        "invalid_notes": [item.model_dump() for item in result.invalid_notes],
    }


# AWS Lambda handler when exposing FastAPI via API Gateway or Lambda Function URL
handler = Mangum(app)
