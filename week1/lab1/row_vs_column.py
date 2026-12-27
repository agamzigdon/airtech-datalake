"""Week 1 Lab: see why columnar storage is faster for analytics.

Exports the same fact table as CSV (row-based text) and Parquet
(columnar, compressed), then compares file size and query speed.
"""
import os
import time
import duckdb

con = duckdb.connect("airtech.duckdb")

con.execute("COPY fact_flights TO 'flights.csv' (HEADER)")
con.execute("COPY fact_flights TO 'flights.parquet' (FORMAT parquet)")

csv_mb = os.path.getsize("flights.csv") / 1_000_000
pq_mb = os.path.getsize("flights.parquet") / 1_000_000
print(f"CSV size:     {csv_mb:8.1f} MB")
print(f"Parquet size: {pq_mb:8.1f} MB   ({csv_mb / pq_mb:.1f}x smaller)\n")

query = "SELECT AVG(delay_minutes) FROM {}"


def timed(source: str) -> float:
    fresh = duckdb.connect()            # new connection = no caching
    start = time.perf_counter()
    result = fresh.execute(query.format(source)).fetchone()[0]
    elapsed = time.perf_counter() - start
    fresh.close()
    print(f"{source:<32} avg delay = {result:6.2f} min   {elapsed * 1000:7.0f} ms")
    return elapsed


t_csv = timed("read_csv('flights.csv')")
t_pq = timed("read_parquet('flights.parquet')")
print(f"\nParquet was {t_csv / t_pq:.1f}x faster for this query.")

con.close()
