"""Allowlisted operational features; no customer names, email or documents."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math

SCHEMA_VERSION = "duration-v1"
CATEGORICAL = ("company", "unit", "service", "resource")
FEATURES = CATEGORICAL + ("hour", "weekday", "is_priority", "configured_duration")


def category(value) -> str:
    if value is None:
        return "unknown"
    return hashlib.sha256(str(value).encode()).hexdigest()[:20]


def feature_record(row: dict, *, origin="observed") -> dict:
    started = row["called_at"]
    if isinstance(started, str):
        started = datetime.fromisoformat(started)
    if started.tzinfo is None:
        raise ValueError("Timestamp must contain timezone")
    # UTC is intentional and consistent in training/inference; no platform tzdata dependency.
    started = started.astimezone(timezone.utc)
    finished = row.get("finished_at")
    if isinstance(finished, str):
        finished = datetime.fromisoformat(finished)
    if finished:
        if finished.tzinfo is None:
            raise ValueError("Timestamp must contain timezone")
        finished=finished.astimezone(timezone.utc)
    record = {key: category(row.get(key + "_id")) for key in CATEGORICAL}
    record.update(hour=started.hour, weekday=started.weekday(),
                  is_priority=int(bool(row.get("is_priority"))),
                  configured_duration=max(1.0, float(row.get("default_duration_minutes") or 15)),
                  origin=origin, started_at=started.isoformat(),
                  finished_at=finished.isoformat() if finished else None,
                  duration_minutes=(finished - started).total_seconds() / 60 if finished else None,
                  censored=finished is None)
    if record["duration_minutes"] is not None and (
        not math.isfinite(record["duration_minutes"]) or record["duration_minutes"] <= 0
    ):
        raise ValueError("Non-positive duration")
    return record


def snapshot_manifest(records: list[dict], *, source: str, aggregate_profile=None) -> dict:
    origins = {name: sum(row["origin"] == name for row in records)
               for name in ("observed", "synthetic")}
    blob = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
    return {"feature_schema": SCHEMA_VERSION, "features": list(FEATURES),
            "categorical": list(CATEGORICAL), "source": source,
            "origins": origins, "rows": len(records), "sha256": hashlib.sha256(blob).hexdigest(),
            "censored_rows": sum(row["censored"] for row in records),
            "aggregate_profile": aggregate_profile,
            "limitation": "Experimental operational data; no claim of clinical accuracy."}


def extract_training(conn, company_id: str, *, cutoff: datetime) -> list[dict]:
    """One duration example per attendance; excludes direct identifiers and future labels.

    Resource IDs are pseudonymized categories, not anonymous patient records.
    In-progress rows remain censored and are not labels for MultiQuantile.
    """
    rows = conn.execute("""
        SELECT u.company_id, u.id AS unit_id, s.id AS service_id, t.resource_id,
               t.is_priority, COALESCE(t.configured_duration_at_start,15) AS default_duration_minutes, t.called_at,
               CASE WHEN t.finished_at <= %s THEN t.finished_at END AS finished_at
        FROM tickets t JOIN queues q ON q.id=t.queue_id
        JOIN queue_units qu ON qu.queue_id=q.id JOIN units u ON u.id=qu.unit_id
        JOIN unit_services s ON s.id=t.service_id
        WHERE u.company_id=%s AND t.called_at < %s
        ORDER BY t.called_at, t.id
    """, (cutoff, company_id, cutoff)).fetchall()
    result = []
    for row in rows:
        try:
            result.append(feature_record(dict(row)))
        except ValueError:
            # Bad instrumentation is not turned into a zero-minute training target.
            continue
    return result


def extract_aggregate_profile(conn) -> dict:
    """Read-only legacy-compatible aggregate; never exports row IDs or PII."""
    row = conn.execute("""
        SELECT count(*) AS tickets, count(*) FILTER (WHERE finished_at>called_at) AS completed,
               percentile_cont(0.5) WITHIN GROUP
                 (ORDER BY extract(epoch FROM (finished_at-called_at))/60)
                 FILTER (WHERE finished_at>called_at) AS median_duration_minutes,
               count(DISTINCT queue_id) AS queues
        FROM tickets
    """).fetchone()
    return {key: float(value) if value is not None else None for key, value in dict(row).items()}
