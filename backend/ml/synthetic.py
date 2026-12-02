"""Deterministic laboratory factory. It never writes tickets into a database."""
from datetime import datetime, timedelta, timezone
import random

from ml.features import feature_record


def generate_dataset(count=1200, seed=42, aggregate_profile=None):
    rng = random.Random(seed)
    start = datetime(2026, 1, 1, 8, tzinfo=timezone.utc)
    # Source aggregates are context only: tiny local test durations are not clinical truth.
    scale = 15.0
    if aggregate_profile and aggregate_profile.get("completed", 0) >= 100:
        scale = min(60, max(5, aggregate_profile.get("median_duration_minutes") or 15))
    records = []
    for i in range(count):
        service = rng.randrange(4)
        resource = rng.randrange(3)
        called = start + timedelta(minutes=90 * i)
        configured = scale + 5 * service
        duration = configured * (0.8 + .1 * resource) * (1.2 if called.hour >= 16 else 1)
        duration *= rng.lognormvariate(-.05, .28)
        row = {"company_id": "synthetic-company", "unit_id": "synthetic-unit",
               "service_id": f"synthetic-service-{service}",
               "resource_id": f"synthetic-resource-{resource}", "called_at": called,
               "finished_at": called + timedelta(minutes=duration),
               "default_duration_minutes": configured, "is_priority": rng.random() < .15}
        if i >= count - 5:
            row["finished_at"] = None
        records.append(feature_record(row, origin="synthetic"))
    return records
