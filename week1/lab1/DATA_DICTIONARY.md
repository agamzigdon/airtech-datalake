# AirTech Warehouse - Data Dictionary

Mini data warehouse in a star schema: one fact table (`fact_flights`) and
three dimension tables (`dim_route`, `dim_aircraft`, `dim_date`).
Built by `build_warehouse.py`. Data quality rules are enforced by `data_quality.py`.

---

## fact_flights
- **Description:** One row per flight operated by AirTech in 2026.
- **Grain:** One flight.
- **Owner:** Head of Operations
- **Steward:** Senior Operations Analyst
- **Custodian:** Data Engineering team
- **Refresh:** Daily at 02:00 (SLA: available by 06:00)
- **Classification:** Internal. `ticket_price_usd` is Confidential.
- **Bad rows:** Rows that fail a quality rule go to `fact_flights_quarantine`, with the failed rule in `failed_check`.

| Column | Type | Meaning | Rules |
|---|---|---|---|
| flight_id | BIGINT | Unique flight number | Not null. Unique: appears once, and not already in the table |
| date_id | INTEGER | Flight date as YYYYMMDD. Links to `dim_date` | Not null. Must exist in `dim_date` |
| route_id | INTEGER | Route flown. Links to `dim_route` | Not null. Must exist in `dim_route` |
| aircraft_id | INTEGER | Aircraft type used. Links to `dim_aircraft` | Not null. Must exist in `dim_aircraft` |
| delay_minutes | INTEGER | Departure delay in minutes, from scheduled to actual departure. 0 = on time | Between 0 and 1440 (one day) |
| passengers | INTEGER | Number of passengers on board | Not more than the aircraft's seats (`dim_aircraft.seats`) |
| fuel_used_liters | INTEGER | Fuel burned on the flight, in liters | Greater than 0 |
| ticket_price_usd | DOUBLE | Average ticket price on the flight, in US dollars | Greater than 0. **Confidential** |

---

## dim_aircraft
- **Description:** One row per aircraft type in the fleet.
- **Owner:** Head of Fleet Management
- **Steward:** Fleet Planning Analyst
- **Custodian:** Data Engineering team
- **Refresh:** Manual, when the fleet changes
- **Classification:** Internal

| Column | Type | Meaning | Rules |
|---|---|---|---|
| aircraft_id | INTEGER | Aircraft type ID. Used by `fact_flights.aircraft_id` | Not null. Unique |
| model | VARCHAR | Manufacturer and model, for example "Boeing 787-9" | Not null |
| body_type | VARCHAR | "Widebody" (two aisles, long-haul) or "Narrowbody" (one aisle) | One of: Widebody, Narrowbody |
| seats | INTEGER | Number of passenger seats | Greater than 0 |

---

## dim_route
- **Description:** One row per route flown from Tel Aviv.
- **Owner:** Head of Network Planning
- **Custodian:** Data Engineering team
- **Refresh:** Manual, when routes are added or removed
- **Classification:** Public

| Column | Type | Meaning | Rules |
|---|---|---|---|
| route_id | INTEGER | Route ID. Used by `fact_flights.route_id` | Not null. Unique |
| origin | VARCHAR | Departure airport, IATA code (3 letters) | 3 uppercase letters |
| destination | VARCHAR | Arrival airport, IATA code (3 letters) | 3 uppercase letters. Not equal to origin |
| distance_km | INTEGER | Flight distance in kilometers | Greater than 0 |

---

## dim_date
- **Description:** One row per calendar day of 2026.
- **Owner:** Data Engineering team
- **Custodian:** Data Engineering team
- **Refresh:** Once a year, for the next year
- **Classification:** Public

| Column | Type | Meaning | Rules |
|---|---|---|---|
| date_id | INTEGER | Date as YYYYMMDD. Used by `fact_flights.date_id` | Not null. Unique |
| full_date | DATE | The calendar date | Not null. Unique |
| year | BIGINT | Year, for example 2026 | |
| month | BIGINT | Month number, 1 to 12. Use for sorting | Between 1 and 12 |
| month_name | VARCHAR | Month name, for example "July". Use for display | |
| day_name | VARCHAR | Day of the week, for example "Friday" | |
| is_weekend | BOOLEAN | True on Friday and Saturday (Israeli weekend) | |
| is_holiday | BOOLEAN | True on major Israeli holidays | |

---

## Views

### v_flights_ops
- **Purpose:** Flight data for operations analysts, without financial or fuel data (least privilege).
- **Built from:** `fact_flights` joined to `dim_date`, `dim_route`, `dim_aircraft`
- **Columns:** flight_id, full_date, origin, destination, model, delay_minutes, passengers
- **Hidden on purpose:** `ticket_price_usd` (Confidential), `fuel_used_liters`
- **Access:** Analysts get access to this view only, not to `fact_flights`.
