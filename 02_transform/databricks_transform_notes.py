# Databricks notebook source
# COMMAND ----------
# MAGIC %md
# MAGIC # Transform 20 Unstructured Notes -> 5 Needed Rows (PySpark + Spark SQL)
# MAGIC Reads `raw_notes.json` from S3 `raw/` (Serverless-compatible via `boto3`),
# MAGIC filters and transforms to the top 5 priority needed rows with Spark SQL,
# MAGIC and writes NDJSON to S3 `processed/needed_notes.json`.

# COMMAND ----------
import json
import boto3

# Replace locally or load from Databricks Secrets (never commit real keys to GitHub)
AWS_ACCESS_KEY_ID = "<YOUR_AWS_ACCESS_KEY_ID>"
AWS_SECRET_ACCESS_KEY = "<YOUR_AWS_SECRET_ACCESS_KEY>"
AWS_REGION = "ap-southeast-2"
S3_BUCKET = "databricks-pipeline-bucket-ganesh"

s3 = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION,
)

# COMMAND ----------
# 1. Read 20 raw rows from S3 raw/
obj = s3.get_object(Bucket=S3_BUCKET, Key="raw/raw_notes.json")
raw_rows = [json.loads(line) for line in obj["Body"].read().decode("utf-8").splitlines() if line.strip()]
print(f"Total raw rows read from S3: {len(raw_rows)}")

# COMMAND ----------
# 2. Load into PySpark & transform using Spark SQL -> 5 needed rows
raw_df = spark.createDataFrame(raw_rows)
raw_df.createOrReplaceTempView("raw_notes_view")

needed_df = spark.sql("""
    WITH cleaned AS (
        SELECT
            CAST(note_id AS INT) AS note_id,
            TRIM(REGEXP_REPLACE(raw_text, '\\\\s+', ' ')) AS clean_text,
            CASE
                WHEN LOWER(raw_text) RLIKE '#ops|#db|502|postgres|database|worker' THEN 'ops'
                WHEN LOWER(raw_text) RLIKE '#sec|security|ssl|credentials' THEN 'security'
                WHEN LOWER(raw_text) RLIKE '#finance|billing|invoice|refund' THEN 'finance'
                WHEN LOWER(raw_text) RLIKE 'hotfix|webhook|bug|#eng' THEN 'engineering'
                WHEN LOWER(raw_text) RLIKE '#docs|readme' THEN 'docs'
                ELSE 'general'
            END AS category,
            CASE
                WHEN LOWER(raw_text) RLIKE '#p1|urgent|critical|alert:|\\\\[hotfix\\\\]' THEN 1
                WHEN LOWER(raw_text) RLIKE '#p2|warn:|todo:' THEN 2
                WHEN LOWER(raw_text) RLIKE 'low priority|minor|fyi|draft' THEN 4
                ELSE 3
            END AS priority,
            REGEXP_EXTRACT_ALL(LOWER(raw_text), '#([a-z][a-z0-9_]*)', 1) AS tags,
            SIZE(SPLIT(TRIM(REGEXP_REPLACE(raw_text, '\\\\s+', ' ')), ' ')) AS word_count
        FROM raw_notes_view
        WHERE raw_text IS NOT NULL
          AND LENGTH(TRIM(raw_text)) > 0
    )
    SELECT note_id, clean_text, category, priority, tags, word_count
    FROM cleaned
    WHERE priority IN (1, 2)
    ORDER BY priority ASC, note_id ASC
    LIMIT 5
""")

display(needed_df)

# COMMAND ----------
# 3. Write the 5 needed rows back to S3 processed/
needed_rows = [row.asDict() for row in needed_df.collect()]
ndjson_out = "\n".join(json.dumps(r) for r in needed_rows)

s3.put_object(
    Bucket=S3_BUCKET,
    Key="processed/needed_notes.json",
    Body=ndjson_out.encode("utf-8"),
    ContentType="application/x-ndjson",
)
print(f"Wrote {len(needed_rows)} rows to s3://{S3_BUCKET}/processed/needed_notes.json")
