"""Shared Neon PostgreSQL migration helper for `processed_notes`."""

import os

import psycopg2
from psycopg2.extras import execute_values

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    from .schemas import TransformedNote
except ImportError:
    from schemas import TransformedNote


UPSERT_SQL = """
INSERT INTO processed_notes (
    note_id, clean_text, category, priority, tags, word_count
)
VALUES %s
ON CONFLICT (note_id) DO UPDATE SET
    clean_text = EXCLUDED.clean_text,
    category = EXCLUDED.category,
    priority = EXCLUDED.priority,
    tags = EXCLUDED.tags,
    word_count = EXCLUDED.word_count,
    processed_at = NOW();
"""


def upsert_migrated_notes(notes: list[TransformedNote], database_url: str | None = None) -> int:
    """Upsert validated notes into Neon processed_notes and return row count."""
    if not notes:
        return 0

    conn_str = database_url or os.environ["NEON_DATABASE_URL"]
    values = [
        (
            note.note_id,
            note.clean_text,
            note.category,
            note.priority,
            note.tags,
            note.word_count,
        )
        for note in notes
    ]

    conn = psycopg2.connect(conn_str)
    try:
        with conn.cursor() as cur:
            execute_values(cur, UPSERT_SQL, values)
        conn.commit()
    finally:
        conn.close()

    return len(notes)
