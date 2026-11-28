# Neon → AWS S3 → Databricks / AWS Glue → FastAPI + Pydantic + Lambda → Neon

End-to-end data engineering pipeline that:
1. Seeds **20 unstructured rows** in **Neon PostgreSQL** (`raw_notes`).
2. Extracts all 20 rows with **Python** to **AWS S3** (`raw/raw_notes.json`).
3. Transforms & filters them via **Databricks (PySpark + Spark SQL)** or **AWS Glue** down to the **5 needed `[P1]`/`[P2]` rows**, writing them to **AWS S3** (`processed/`).
4. Validates the 5 rows with **FastAPI + Pydantic** and migrates them back into **Neon** (`migrated_notes`) using **AWS Lambda**.

## Project Structure

- `sql/01_setup_neon.sql` — Creates `raw_notes`, `migrated_notes`, and inserts 20 sample unstructured rows.
- `01_extract/extract_neon_to_s3.py` — Seeds Neon (with `--seed`) and uploads `raw/raw_notes.json` to S3.
- `02_transform/databricks_transform_notes.py` — Databricks PySpark + Spark SQL notebook to clean & filter to 5 needed rows.
- `02_transform/aws_glue_transform_notes.py` — AWS Glue PySpark + Spark SQL equivalent job script.
- `validate_migrate/schemas.py` — Pydantic v2 validation models (`TransformedNote`).
- `validate_migrate/main.py` — FastAPI service (`/health`, `/validate`, `/migrate`) + Mangum Lambda adapter.
- `validate_migrate/lambda_function.py` — S3-triggered AWS Lambda migrator into Neon.
- `tests/test_validation.py` — Pytest suite for Pydantic + FastAPI validation.

## Quick Start

1. **Copy env file & fill credentials**:
   ```bash
   cp .env.example .env
   ```
2. **Install dependencies**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Seed 20 rows in Neon & extract to S3**:
   ```bash
   python 01_extract/extract_neon_to_s3.py --seed
   ```
4. **Transform in Databricks (or AWS Glue)** to produce the 5 needed rows in `s3://<S3_BUCKET>/processed/`.
5. **Run validation tests locally**:
   ```bash
   pytest -v
   ```
6. **Deploy `validate_migrate/` to AWS Lambda** with an S3 `ObjectCreated` trigger on `processed/*.json` and `NEON_DATABASE_URL` set in Lambda environment variables.
