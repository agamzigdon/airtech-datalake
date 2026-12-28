"""Week 1 Lab 2 - STREAM processing.

Reads each event the moment it arrives and reacts immediately:
raises an alert when an engine runs too hot. Runs forever until
you press Ctrl+C. Shows the latency of each alert (how long after
the event happened we reacted to it).
"""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path("landing/events.jsonl")
TEMP_LIMIT_C = 100

print(f"Watching {SOURCE} for engine temp > {TEMP_LIMIT_C} C  (Ctrl+C to stop)\n")
while not SOURCE.exists():
    time.sleep(0.5)

processed = alerts = 0
try:
    with SOURCE.open() as f:
        f.seek(0, 2)                      # start at the end: only NEW events
        while True:
            line = f.readline()
            if not line:                  # nothing new yet - wait a moment
                time.sleep(0.1)
                continue

            event = json.loads(line)      # handle ONE event, right now
            processed += 1

            if event["engine_temp_c"] > TEMP_LIMIT_C:
                alerts += 1
                happened = datetime.fromisoformat(event["event_time"])
                latency = (datetime.now(timezone.utc) - happened).total_seconds()
                print(f"ALERT  {event['flight_id']}  engine {event['engine_temp_c']} C  "
                      f"(detected {latency:.2f} s after it happened)")

            if processed % 50 == 0:
                print(f"... {processed} events processed, {alerts} alerts")
except KeyboardInterrupt:
    print(f"\nStopped. {processed} events processed, {alerts} alerts.")
