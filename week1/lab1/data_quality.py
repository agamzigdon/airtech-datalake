"""Week 1 Lab 3 - Data quality checks and quarantine.

Simulates a new batch of flights arriving (with some hidden problems),
runs data-quality checks on it, and splits it into:
  - good rows  -> appended to fact_flights
  - bad rows   -> fact_flights_quarantine, with the reason

Run it from the lab1 folder (it uses airtech.duckdb from Lab 1).
"""
import duckdb

con = duckdb.connect("airtech.duckdb")

# ---------- 1. A new batch arrives (1,000 good rows + 8 bad ones) ----------
con.execute("""
CREATE OR REPLACE TABLE incoming_flights AS
SELECT
    3000000 + i                                   AS flight_id,
    20261215                                      AS date_id,
    CAST(1 + i % 6 AS INTEGER)                    AS route_id,
    CAST(1 + i % 4 AS INTEGER)                    AS aircraft_id,
    CAST(i % 60 AS INTEGER)                       AS delay_minutes,
    150                                           AS passengers,
    9000                                          AS fuel_used_liters,
    500.0                                         AS ticket_price_usd
FROM range(1, 1001) AS t(i)
""")
con.execute("""
INSERT INTO incoming_flights VALUES
    (3000001, 20261215, 2, 1,   15, 150, 9000, 500.0),   -- duplicate flight_id
    (3005001, 20261215, NULL, 2, 10, 150, 9000, 500.0),  -- missing route
    (3005002, 20261215, 3, 9,   10, 150, 9000, 500.0),   -- aircraft 9 doesn't exist
    (3005003, 20261215, 4, 3, -200, 150, 9000, 500.0),   -- negative delay
    (3005004, 20261215, 1, 2,   20, 400, 9000, 500.0),   -- 400 passengers on a 189-seat plane
    (3005005, 20281301, 5, 1,    5, 150, 9000, 500.0),   -- date that doesn't exist
    (3005006, 20261215, 6, 4, 4000, 150, 9000, 500.0),   -- delay of 66 hours
    (3005007, 20261215, 2, 1,   30, 150, 9000, -50.0),    -- negative ticket price
    (3005008, 20261215, 2, 1,   30, 150, 0, -50.0),   -- 0 fuel used
""")
total = con.execute("SELECT COUNT(*) FROM incoming_flights").fetchall()[0][0]
print(f"New batch arrived: {total} rows\n")

# ---------- 2. The checks: each one finds the rows that break a rule ----------
checks = {
    "completeness: no missing keys":
        "route_id IS NULL OR aircraft_id IS NULL OR date_id IS NULL",
    "uniqueness: flight_id appears once":
        "flight_id IN (SELECT flight_id FROM incoming_flights GROUP BY flight_id HAVING COUNT(*) > 1)"
        " OR flight_id IN (SELECT flight_id FROM fact_flights)",
    "validity: delay between 0 and 1440 min":
        "delay_minutes < 0 OR delay_minutes > 1440",
    "validity: ticket price is positive":
        "ticket_price_usd <= 0",
    "consistency: aircraft exists in dim_aircraft":
        "aircraft_id NOT IN (SELECT aircraft_id FROM dim_aircraft)",
    "consistency: date exists in dim_date":
        "date_id NOT IN (SELECT date_id FROM dim_date)",
    "consistency: passengers <= seats":
        "passengers > (SELECT seats FROM dim_aircraft a WHERE a.aircraft_id = incoming_flights.aircraft_id)",
    "validity: fuel used is positive":
        "fuel_used_liters <= 0",
}

con.execute("""
CREATE OR REPLACE TABLE fact_flights_quarantine AS
SELECT *, '' AS failed_check FROM incoming_flights WHERE false
""")

print(f"{'CHECK':<46} {'RESULT':<6} BAD ROWS")
print("-" * 64)
for name, bad_condition in checks.items():
    n_bad = con.execute(
        f"SELECT COUNT(*) FROM incoming_flights WHERE {bad_condition}"
    ).fetchall()[0][0]
    print(f"{name:<46} {'PASS' if n_bad == 0 else 'FAIL':<6} {n_bad}")
    con.execute(f"""
        INSERT INTO fact_flights_quarantine
        SELECT *, '{name}' FROM incoming_flights WHERE {bad_condition}
    """)

# ---------- 3. Split: good rows go in, bad rows stay in quarantine ----------
before = con.execute("SELECT COUNT(*) FROM fact_flights").fetchall()[0][0]
con.execute("""
INSERT INTO fact_flights
SELECT * FROM incoming_flights
WHERE flight_id NOT IN (SELECT flight_id FROM fact_flights_quarantine)
""")
after = con.execute("SELECT COUNT(*) FROM fact_flights").fetchall()[0][0]
quarantined = con.execute(
    "SELECT COUNT(DISTINCT flight_id) FROM fact_flights_quarantine"
).fetchall()[0][0]

print(f"\nLoaded into fact_flights: {after - before} rows")
print(f"Sent to quarantine:       {quarantined} flight_ids\n")
con.sql("""
    SELECT flight_id, route_id, aircraft_id, delay_minutes, passengers,
           ticket_price_usd, failed_check
    FROM fact_flights_quarantine
    ORDER BY flight_id
""").show(max_width=250)
con.execute("DROP TABLE incoming_flights")
con.close()
