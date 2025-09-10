from dataclasses import dataclass
from typing import Callable, Dict, Any
from faker import Faker
from datetime import datetime, timezone
import random

fake = Faker()

@dataclass
class Schema:
    name: str
    generator: Callable[[int], Dict[str, Any]]

def _now_iso():
    return datetime.now(timezone.utc).isoformat()

def orders_schema() -> Schema:
    def gen(i: int) -> Dict[str, Any]:
        item = {
            "event_type": "order",
            "event_id": f"ord-{i:08d}",
            "ts": _now_iso(),
            "customer_id": fake.uuid4(),
            "order_id": fake.uuid4(),
            "currency": random.choice(["GBP","USD","EUR"]),
            "amount": round(random.uniform(5, 500), 2),
            "items": [
                {
                    "sku": fake.bothify(text="SKU-????-#####"),
                    "qty": random.randint(1, 5),
                    "unit_price": round(random.uniform(2, 120), 2)
                }
                for _ in range(random.randint(1, 4))
            ],
            "payment_method": random.choice(["card","paypal","apple_pay","google_pay"]),
            "channel": random.choice(["web","mobile","store"]),
        }
        return item
    return Schema(name="orders", generator=gen)

def clicks_schema() -> Schema:
    def gen(i: int) -> Dict[str, Any]:
        return {
            "event_type": "click",
            "event_id": f"clk-{i:08d}",
            "ts": _now_iso(),
            "user_id": fake.uuid4(),
            "session_id": fake.uuid4(),
            "page": random.choice(["/","/search","/product","/cart","/checkout"]),
            "referrer": random.choice(["direct","organic","ad","email","social"]),
            "device": random.choice(["desktop","mobile","tablet"]),
            "country": random.choice(["GB","US","FR","DE","ES","IT"]),
        }
    return Schema(name="clicks", generator=gen)

def sensors_schema() -> Schema:
    def gen(i: int) -> Dict[str, Any]:
        base = random.choice(["boiler-01","boiler-02","hvac-01","hvac-02","pump-01"])
        return {
            "event_type": "sensor_reading",
            "event_id": f"sns-{i:08d}",
            "ts": _now_iso(),
            "device_id": base,
            "temperature_c": round(random.gauss(60, 5), 2),
            "pressure_bar": round(random.gauss(3.2, 0.4), 3),
            "vibration_mm_s": round(abs(random.gauss(2.0, 0.5)), 3),
            "status": random.choices(["ok","warn","fault"], weights=[0.9,0.09,0.01])[0]
        }
    return Schema(name="sensors", generator=gen)

SCHEMAS = {
    "orders": orders_schema(),
    "clicks": clicks_schema(),
    "sensors": sensors_schema()
}
