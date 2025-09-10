#!/usr/bin/env python3
import argparse, json, random, sys, time, os
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
from schemas import SCHEMAS
from faker import Faker

fake = Faker()

def jitter_sleep(rate_per_sec: float, max_jitter_ms: int = 30):
    base = 1.0 / rate_per_sec if rate_per_sec > 0 else 0.0
    jitter = random.uniform(-max_jitter_ms/1000.0, max_jitter_ms/1000.0)
    s = max(0.0, base + jitter)
    if s > 0:
        time.sleep(s)

def maybe_corrupt(record: Dict[str, Any], error_rate: float) -> Dict[str, Any]:
    if random.random() >= error_rate:
        return record
    # Introduce one of a few realistic error types
    err_type = random.choice(["drop_field","bad_type","malformed_json"])
    if err_type == "drop_field":
        if "ts" in record:
            record.pop("ts")
    elif err_type == "bad_type":
        record["amount"] = "N/A"  # a numeric field becomes string
    elif err_type == "malformed_json":
        # We'll mark this via a special flag the writer can use
        record["_MALFORMED"] = True
    return record

def maybe_out_of_order(ts_iso: str, out_of_order_prob: float, max_skew_seconds: int) -> str:
    if random.random() >= out_of_order_prob:
        return ts_iso
    dt = datetime.fromisoformat(ts_iso.replace("Z","+00:00"))
    skew = random.randint(1, max_skew_seconds)
    # randomly go backward or forward
    if random.random() < 0.7:
        dt = dt - timedelta(seconds=skew)
    else:
        dt = dt + timedelta(seconds=skew)
    return dt.astimezone(timezone.utc).isoformat()

def add_envelope(payload: Dict[str, Any], key: Optional[str]) -> Dict[str, Any]:
    return {
        "key": key,
        "payload": payload
    }

def main():
    p = argparse.ArgumentParser(description="JSON streaming data generator for teaching producers.")
    p.add_argument("--schema", choices=SCHEMAS.keys(), default="orders", help="Which example schema to use.")
    p.add_argument("--rate", type=float, default=5.0, help="Average messages per second.")
    p.add_argument("--max", type=int, default=50, help="Total messages to emit (0 = infinite).")
    p.add_argument("--dest", choices=["stdout","file"], default="stdout", help="Where to write messages.")
    p.add_argument("--file-path", default="stream.jsonl", help="When dest=file, path to write JSON Lines.")
    p.add_argument("--key-field", default=None, help="Optional field from payload to copy into the envelope key.")
    p.add_argument("--error-rate", type=float, default=0.0, help="0.0-1.0 probability to inject a bad record.")
    p.add_argument("--out-of-order", type=float, default=0.0, help="0.0-1.0 probability a record timestamp is skewed.")
    p.add_argument("--max-skew-seconds", type=int, default=60, help="Max skew for out-of-order timestamps.")
    p.add_argument("--burst-every", type=int, default=0, help="If >0, emit a short burst every N messages.")
    p.add_argument("--burst-size", type=int, default=5, help="How many extra messages in a burst.")
    p.add_argument("--seed", type=int, default=None, help="Optional RNG seed for reproducibility.")
    args = p.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    schema = SCHEMAS[args.schema]
    count = 0

    if args.dest == "file":
        out = open(args.file_path, "w", encoding="utf-8")
    else:
        out = sys.stdout

    try:
        while args.max == 0 or count < args.max:
            payload = schema.generator(count + 1)

            # Allow users to practice handling out-of-order data
            if "ts" in payload and args.out_of_order > 0:
                payload["ts"] = maybe_out_of_order(payload["ts"], args.out_of_order, args.max_skew_seconds)

            # Inject occasional data quality problems
            if args.error_rate > 0:
                payload = maybe_corrupt(payload, args.error_rate)

            key = payload.get(args.key_field) if args.key_field else None
            envelope = add_envelope(payload, key)

            # Write as JSON Lines
            if payload.get("_MALFORMED"):
                # Emit a deliberately malformed line to trigger parsing errors downstream
                line = "{ this is not valid json }
"
            else:
                line = json.dumps(envelope, ensure_ascii=False) + "\n"

            out.write(line)
            out.flush()

            count += 1

            # Handle burst pattern to simulate traffic spikes
            if args.burst_every and count % args.burst_every == 0:
                for _ in range(args.burst_size):
                    payload = schema.generator(count + 1)
                    key = payload.get(args.key_field) if args.key_field else None
                    envelope = add_envelope(payload, key)
                    out.write(json.dumps(envelope) + "\n")
                    count += 1

            # Pace output
            if args.rate > 0:
                jitter_sleep(args.rate)
            else:
                # If rate==0, be nice and still sleep a tiny bit to avoid pegging CPU
                time.sleep(0.001)
    finally:
        if args.dest == "file":
            out.close()

if __name__ == "__main__":
    main()
