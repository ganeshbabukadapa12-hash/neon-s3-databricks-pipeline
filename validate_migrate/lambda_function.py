"""AWS Lambda function triggered by S3 processed/ uploads.

Validates transformed records via FastAPI (/validate) or local Pydantic schemas,
migrates valid rows into Neon `migrated_notes`, and quarantines invalid rows in S3.
"""

import json
import os
from datetime import datetime, timezone
from typing import Any
from urllib.parse import unquote_plus

import boto3
import requests

try:
    from .db import upsert_migrated_notes
    from .schemas import TransformedNote, validate_records
except ImportError:
    from db import upsert_migrated_notes
    from schemas import TransformedNote, validate_records


def _validate_via_api_or_local(records: list[dict[str, Any]]) -> tuple[list[TransformedNote], list[dict[str, Any]]]:
    """Use remote FastAPI /validate when FASTAPI_VALIDATE_URL is set, else local Pydantic validation."""
    api_url = os.getenv("FASTAPI_VALIDATE_URL", "").strip()
    if api_url:
        response = requests.post(f"{api_url.rstrip('/')}/validate", json={"records": records}, timeout=15)
        response.raise_for_status()
        body = response.json()
        valid = [TransformedNote.model_validate(item) for item in body["valid_notes"]]
        return valid, body["invalid_notes"]

    result = validate_records(records)
    return result.valid_notes, [item.model_dump() for item in result.invalid_notes]


def _read_s3_ndjson(s3_client, bucket: str, key: str) -> list[dict[str, Any]]:
    obj = s3_client.get_object(Bucket=bucket, Key=key)
    content = obj["Body"].read().decode("utf-8")
    return [json.loads(line) for line in content.splitlines() if line.strip()]


def _write_quarantine(s3_client, bucket: str, invalid_notes: list[dict[str, Any]]) -> str | None:
    if not invalid_notes:
        return None
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    quarantine_key = f"quarantine/invalid_{ts}.json"
    s3_client.put_object(
        Bucket=bucket,
        Key=quarantine_key,
        Body=json.dumps(invalid_notes, indent=2, default=str).encode("utf-8"),
        ContentType="application/json",
    )
    return quarantine_key


def lambda_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Handle S3 ObjectCreated events (or direct test payloads with bucket/key)."""
    s3_client = boto3.client("s3", region_name=os.getenv("AWS_REGION", "us-east-1"))

    targets: list[tuple[str, str]] = []
    if "Records" in event:
        for rec in event["Records"]:
            bucket = rec["s3"]["bucket"]["name"]
            key = unquote_plus(rec["s3"]["object"]["key"])
            if key.endswith(".json"):
                targets.append((bucket, key))
    elif "bucket" in event and "key" in event:
        targets.append((event["bucket"], event["key"]))
    else:
        raise ValueError("Unsupported Lambda event format. Provide S3 Records or {'bucket', 'key'}.")

    total_migrated = 0
    total_invalid = 0
    quarantine_keys: list[str] = []

    for bucket, key in targets:
        records = _read_s3_ndjson(s3_client, bucket, key)
        valid_notes, invalid_notes = _validate_via_api_or_local(records)
        total_migrated += upsert_migrated_notes(valid_notes)
        total_invalid += len(invalid_notes)
        q_key = _write_quarantine(s3_client, bucket, invalid_notes)
        if q_key:
            quarantine_keys.append(q_key)

    summary = {
        "processed_files": [f"s3://{b}/{k}" for b, k in targets],
        "migrated_rows": total_migrated,
        "invalid_rows": total_invalid,
        "quarantine_keys": quarantine_keys,
    }
    print(json.dumps(summary))
    return summary
