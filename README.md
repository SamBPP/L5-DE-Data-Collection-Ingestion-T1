# Streaming Data Generator (Teaching Edition)

This mini-project helps learners build their own **JSON producer** for streaming-style data. It can print to **stdout** (simulate piping into a stream) or write **JSON Lines** to a file for batch-style exercises.

## Features
- Three ready-made schemas: `orders`, `clicks`, `sensors` (easily extended).
- Configurable **rate** (msgs/sec), **bursts**, **out-of-order** timestamps, and **error injection**.
- Optional `key` envelope to practice partitioning/keys downstream.
- Zero external services required; perfect for local teaching.

## Quickstart

```bash
python -m venv .venv && . .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python producer.py --schema orders --rate 5 --max 20 --dest stdout
```

Write to a file (JSONL):

```bash
python producer.py --schema sensors --rate 10 --max 100 --dest file --file-path stream.jsonl
```

Simulate trickier real-world conditions:

```bash
# Out-of-order timestamps (30% of records skewed up to 60s)
python producer.py --schema orders --out-of-order 0.3 --max-skew-seconds 60

# Inject data quality issues (5% bad records)
python producer.py --error-rate 0.05 --max 200

# Traffic bursts every 50 messages (extra 5 messages)
python producer.py --burst-every 50 --burst-size 5 --max 300
```

Add a key to the envelope (useful for Kafka partitioning later):

```bash
python producer.py --schema orders --key-field customer_id --max 10
```

## JSON Envelope Format

Each line is JSON:
```json
{ "key": "optional-key", "payload": { "...schema fields..." } }
```

If `--error-rate` triggers a **malformed** event, one line will be intentionally non‑JSON to help learners practice robust ingestion.

## Extend with New Schemas

Open `schemas.py` and add a new function returning a `Schema`. Register it in the `SCHEMAS` dict.

```python
def my_schema() -> Schema:
    def gen(i: int) -> Dict[str, Any]:
        return {"event_type": "my_event", "ts": datetime.now(timezone.utc).isoformat(), ...}
    return Schema(name="my", generator=gen)

SCHEMAS["my"] = my_schema()
```

## Teaching Ideas

- **Pipelines 101:** Pipe stdout into another script that validates JSON and counts events by `event_type`.
- **Windowed Aggregations:** Sink to a file, then ask learners to compute per-minute totals and p50/p95 values.
- **Data Quality:** Turn on `--error-rate` and require defensive parsing with try/except.
- **Ordering:** Measure how out-of-order delivery affects sessionisation or time-window joins.
- **Keys/Partitions:** Use `--key-field` and discuss how keys influence ordering guarantees per partition.

## Next Steps (Optional)

- Swap `dest` to a Kafka producer when you introduce a broker. Keep the envelope as-is to align the lessons.
- Add a WebSocket or HTTP sink to practice streaming over different transports.
