"""Week 1 Lab: build a mini AirTech data warehouse (star schema) in DuckDB.

Creates one fact table and three dimension tables, fills them with
realistic fake data, and saves everything in airtech.duckdb.
"""
import duckdb

con = duckdb.connect("airtech.duckdb")

# ---------- Dimension: routes ----------
con.execute("""
CREATE OR REPLACE TABLE dim_route AS
SELECT * FROM (VALUES
    (1, 'TLV', 'JFK', 9150),
    (2, 'TLV', 'LHR', 3580),
    (3, 'TLV', 'CDG', 3290),
    (4, 'TLV', 'ATH', 1200),
    (5, 'TLV', 'BKK', 7000),
    (6, 'TLV', 'FCO', 2290)
) AS t(route_id, origin, destination, distance_km)
""")

# ---------- Dimension: aircraft ----------
con.execute("""
CREATE OR REPLACE TABLE dim_aircraft AS
SELECT * FROM (VALUES
    (1, 'Boeing 787-9',  'Widebody',   290),
    (2, 'Boeing 737-800','Narrowbody', 189),
    (3, 'Airbus A320',   'Narrowbody', 180),
    (4, 'Boeing 777-200','Widebody',   305)
) AS t(aircraft_id, model, body_type, seats)
""")

# ---------- Dimension: dates (all of 2026) ----------
con.execute("""
CREATE OR REPLACE TABLE dim_date AS
SELECT
    CAST(strftime(d, '%Y%m%d') AS INTEGER)       AS date_id,
    CAST(d AS DATE)                               AS full_date,
    year(d)                                       AS year,
    month(d)                                      AS month,
    monthname(d)                                  AS month_name,
    dayname(d)                                    AS day_name,
    isodow(d) IN (5, 6)                           AS is_weekend,   -- Fri/Sat in Israel
    strftime(d, '%m-%d') IN ('04-02','04-03','09-12','09-13','09-21','10-01')
                                                  AS is_holiday
FROM range(DATE '2026-01-01', DATE '2027-01-01', INTERVAL 1 DAY) AS r(d)
""")

# ---------- Fact: flights (2 million rows) ----------
con.execute("""
CREATE OR REPLACE TABLE fact_flights AS
WITH base AS (
    SELECT
        i                                         AS flight_id,
        CAST(1 + (hash(i)     % 6) AS INTEGER)    AS route_id,
        CAST(1 + (hash(i * 7) % 4) AS INTEGER)    AS aircraft_id,
        DATE '2026-01-01' + CAST(hash(i * 13) % 365 AS INTEGER) AS flight_date,
        random()                                  AS r
    FROM range(1, 2000001) AS t(i)
)
SELECT
    b.flight_id,
    CAST(strftime(b.flight_date, '%Y%m%d') AS INTEGER)          AS date_id,
    b.route_id,
    b.aircraft_id,
    -- most flights are on time; some are late; holidays are worse
    CASE WHEN b.r < 0.60 THEN 0
         ELSE CAST(b.r * 90
                   + (CASE WHEN d.is_holiday THEN 40 ELSE 0 END)
                   + (CASE WHEN d.is_weekend THEN 10 ELSE 0 END)
                   + (CASE b.route_id WHEN 1 THEN 25 WHEN 5 THEN 15 WHEN 2 THEN 10 ELSE 0 END)
                   + (CASE b.aircraft_id WHEN 2 THEN 12 WHEN 3 THEN 6 ELSE 0 END)
                   + (CASE WHEN month(b.flight_date) IN (7, 8) THEN 20 ELSE 0 END)
              AS INTEGER)
    END                                                          AS delay_minutes,
    CAST(a.seats * (0.65 + random() * 0.35) AS INTEGER)          AS passengers,
    CAST(rt.distance_km * (2.5 + random()) AS INTEGER)           AS fuel_used_liters,
    ROUND(150 + rt.distance_km * 0.08 + random() * 200, 2)       AS ticket_price_usd
FROM base b
JOIN dim_route    rt ON rt.route_id    = b.route_id
JOIN dim_aircraft a  ON a.aircraft_id  = b.aircraft_id
JOIN dim_date     d  ON d.full_date    = b.flight_date
""")

for t in ["dim_route", "dim_aircraft", "dim_date", "fact_flights"]:
    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t:<14} {n:>10,} rows")

con.close()
print("\nWarehouse saved to airtech.duckdb")
