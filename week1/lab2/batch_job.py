"""Week 1 Lab 2 - BATCH processing + object storage (the data lake).

Run it once, the way a nightly scheduled job would:
  1. Upload the raw events file to the lake's RAW zone, as-is
  2. Read ALL events collected so far, in one go
  3. Summarise them per flight
  4. Save the summary as Parquet in the lake's CURATED zone
  5. List what is now in the lake

The lake is MinIO (S3-compatible object storage) running in Docker.
"""
import os
import sys
from datetime import date

import boto3
import duckdb
from botocore.exceptions import EndpointConnectionError

ENDPOINT = os.getenv("S3_ENDPOINT", "http://localhost:9000")
BUCKET = "airtech-lake"
RAW_FILE = "landing/events.jsonl"
TODAY = date.today().isoformat()

s3 = boto3.client(
    "s3",
    endpoint_url=ENDPOINT,
    aws_access_key_id=os.getenv("S3_USER", "admin"),
    aws_secret_access_key=os.getenv("S3_PASSWORD", "password123"),
    region_name="us-east-1",
)

if not os.path.exists(RAW_FILE):
    sys.exit(f"No {RAW_FILE} yet - run producer.py first.")

try:
    existing = [b["Name"] for b in s3.list_buckets()["Buckets"]]
except EndpointConnectionError:
    sys.exit(f"Can't reach object storage at {ENDPOINT}. Is the MinIO container running?")

if BUCKET not in existing:
    s3.create_bucket(Bucket=BUCKET)
    print(f"Created bucket {BUCKET}")

# 1. RAW zone: keep the original data exactly as it arrived
raw_key = f"raw/sensor_events/date={TODAY}/events.jsonl"
s3.upload_file(RAW_FILE, BUCKET, raw_key)
print(f"1. Uploaded raw events   -> s3://{BUCKET}/{raw_key}")

# 2-3. Process the whole batch at once
con = duckdb.connect()
summary = con.sql(f"""
    SELECT
        flight_id,
        COUNT(*)                                   AS readings,
        MIN(event_time)                            AS first_reading,
        MAX(event_time)                            AS last_reading,
        ROUND(AVG(speed_kts), 1)                   AS avg_speed_kts,
        ROUND(MAX(engine_temp_c), 1)               AS max_engine_temp_c,
        SUM(CASE WHEN engine_temp_c > 105 THEN 1 ELSE 0 END) AS overheat_readings,
        ROUND(MAX(fuel_kg) - MIN(fuel_kg), 1)      AS fuel_burned_kg
    FROM read_json_auto('{RAW_FILE}')
    GROUP BY flight_id
    ORDER BY flight_id
""")
print("2. Processed the batch:\n")
summary.show(max_width=250)

# 4. CURATED zone: cleaned, summarised, columnar
local_parquet = "flight_summary.parquet"
summary.write_parquet(local_parquet)
curated_key = f"curated/flight_summary/date={TODAY}/flight_summary.parquet"
s3.upload_file(local_parquet, BUCKET, curated_key)
print(f"3. Uploaded summary      -> s3://{BUCKET}/{curated_key}")

# 5. What's in the lake now?
print(f"\n4. Contents of s3://{BUCKET}:")
for obj in s3.list_objects_v2(Bucket=BUCKET).get("Contents", []):
    print(f"   {obj['Key']:<70} {obj['Size']:>9,} bytes")
