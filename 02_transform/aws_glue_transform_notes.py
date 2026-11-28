"""AWS Glue ETL Job: Transform 20 unstructured notes in S3 raw/ into 5 needed rows in S3 processed/.

Run in AWS Glue -> ETL jobs (Spark script editor) with job parameter:
    --S3_BUCKET  databricks-pipeline-bucket-ganesh
"""

import sys
from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

args = getResolvedOptions(sys.argv, ["JOB_NAME", "S3_BUCKET"])
sc = SparkContext()
glue_context = GlueContext(sc)
spark = glue_context.spark_session
job = Job(glue_context)
job.init(args["JOB_NAME"], args)

bucket = args["S3_BUCKET"].strip()
raw_path = f"s3://{bucket}/raw/raw_notes.json"
processed_path = f"s3://{bucket}/processed/"

raw_df = spark.read.json(raw_path)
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
    SELECT
        note_id,
        clean_text,
        category,
        priority,
        tags,
        word_count
    FROM cleaned
    WHERE priority IN (1, 2)
    ORDER BY priority ASC, note_id ASC
    LIMIT 5
""")

needed_df.coalesce(1).write.mode("overwrite").json(processed_path)
print(f"AWS Glue wrote {needed_df.count()} needed rows to {processed_path}")

job.commit()
