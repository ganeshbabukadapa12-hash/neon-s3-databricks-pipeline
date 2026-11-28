"""Step 1: Seed (optional) and extract 20 unstructured rows from Neon into AWS S3 (raw/)."""

import argparse
import json
import os
from pathlib import Path

import boto3
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def seed_neon_from_sql(conn, sql_path: Path) -> None:
    """Execute the setup SQL file to create tables and insert 20 unstructured notes."""
    sql_text = sql_path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql_text)
    conn.commit()
    print(f"Seeded Neon database using {sql_path}")


def extract_raw_notes_to_s3() -> str:
    """Read all rows from Neon raw_notes and upload as NDJSON to S3 raw/."""
    neon_url = os.environ["NEON_DATABASE_URL"]
    bucket = os.environ["S3_BUCKET"]
    region = os.getenv("AWS_REGION", "us-east-1")
    s3_key = "raw/raw_notes.json"

    conn = psycopg2.connect(neon_url)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, raw_text, source_system, created_at
                FROM raw_notes
                ORDER BY id;
                """
            )
            records = [
                {
                    "note_id": row[0],
                    "raw_text": row[1],
                    "source_system": row[2],
                    "created_at": row[3].isoformat() if row[3] else None,
                }
                for row in cur.fetchall()
            ]
    finally:
        conn.close()

    if not records:
        raise RuntimeError("No rows found in Neon table raw_notes. Run sql/01_setup_neon.sql or pass --seed.")

    ndjson_body = "\n".join(json.dumps(rec) for rec in records)

    s3 = boto3.client("s3", region_name=region)
    s3.put_object(
        Bucket=bucket,
        Key=s3_key,
        Body=ndjson_body.encode("utf-8"),
        ContentType="application/x-ndjson",
    )

    print(f"Extracted {len(records)} rows from Neon and uploaded to s3://{bucket}/{s3_key}")
    return f"s3://{bucket}/{s3_key}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract 20 raw notes from Neon to AWS S3.")
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Run sql/01_setup_neon.sql first to create tables and insert 20 rows.",
    )
    args = parser.parse_args()

    if args.seed:
        sql_file = Path(__file__).resolve().parent.parent / "sql" / "01_setup_neon.sql"
        db_conn = psycopg2.connect(os.environ["NEON_DATABASE_URL"])
        try:
            seed_neon_from_sql(db_conn, sql_file)
        finally:
            db_conn.close()

    extract_raw_notes_to_s3()
