"""Week 1 Lab 2 - the source system.

Simulates 5 AirTech planes, each sending one sensor reading
(an "event") every second. Events are appended as JSON lines to
landing/events.jsonl - our stand-in for Kafka until Week 2.

Run it, leave it running, and press Ctrl+C to stop.
"""
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

FLIGHTS = ["AT101", "AT202", "AT303", "AT404", "AT505"]
OUT = Path("landing/events.jsonl")
OUT.parent.mkdir(exist_ok=True)

state = {f: {"altitude_ft": 35000, "fuel_kg": 60000.0} for f in FLIGHTS}
sent = 0
print(f"Sending events to {OUT}  (Ctrl+C to stop)")

try:
    with OUT.open("a") as f:
        while True:
            for flight in FLIGHTS:
                s = state[flight]
                s["altitude_ft"] += random.randint(-200, 200)
                s["fuel_kg"] -= random.uniform(1.5, 3.0)
                engine_temp = random.gauss(90, 4)
                if random.random() < 0.03:          # rare overheating spike
                    engine_temp += random.uniform(20, 30)

                event = {
                    "event_time": datetime.now(timezone.utc).isoformat(),
                    "flight_id": flight,
                    "altitude_ft": s["altitude_ft"],
                    "speed_kts": round(random.gauss(480, 10), 1),
                    "engine_temp_c": round(engine_temp, 1),
                    "fuel_kg": round(s["fuel_kg"], 1),
                }
                f.write(json.dumps(event) + "\n")
                f.flush()                            # make it visible right away
                sent += 1
            print(f"\r{sent} events sent", end="", flush=True)
            time.sleep(1)
except KeyboardInterrupt:
    print(f"\nStopped. {sent} events written to {OUT}")
