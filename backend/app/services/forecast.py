"""Cheap statistical fallback and a shared-resource queue contract. No ML imports."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import logging
import math
import os

logger = logging.getLogger(__name__)


def _quantile(values, q):
    ordered = sorted(values)
    point = (len(ordered)-1)*q
    low = int(point)
    high = min(low+1, len(ordered)-1)
    return ordered[low] + (ordered[high]-ordered[low])*(point-low)


def load_context(conn, unit_id):
    unit = conn.execute("SELECT id,company_id FROM units WHERE id=%s", (unit_id,)).fetchone()
    if not unit:
        return None
    services = conn.execute("""SELECT id,default_duration_minutes FROM unit_services
                               WHERE unit_id=%s AND is_active""", (unit_id,)).fetchall()
    resources = conn.execute("""
        SELECT r.id, r.account_id, r.is_paused, rs.service_id
        FROM resources r JOIN accounts a ON a.id=r.account_id AND a.is_active JOIN resource_services rs ON rs.resource_id=r.id
        JOIN unit_services s ON s.id=rs.service_id AND s.unit_id=r.unit_id AND s.is_active
        WHERE r.unit_id=%s AND r.is_active ORDER BY r.id,rs.service_id
    """, (unit_id,)).fetchall()
    tickets = conn.execute("""
        SELECT t.id,t.queue_id,t.service_id,t.resource_id,t.status,t.is_priority,t.order_key,
               t.version,t.called_at,t.waiting_since
        FROM tickets t JOIN queue_units qu ON qu.queue_id=t.queue_id
        WHERE qu.unit_id=%s AND t.status IN ('waiting','active')
        ORDER BY t.is_priority DESC,t.order_key,t.waiting_since,t.id
    """, (unit_id,)).fetchall()
    history = conn.execute("""
        SELECT service_id,resource_id,extract(epoch FROM (finished_at-called_at))/60 AS duration
        FROM tickets t JOIN queue_units qu ON qu.queue_id=t.queue_id
        WHERE qu.unit_id=%s AND t.finished_at>t.called_at
          AND t.finished_at > now()-interval '90 days'
        ORDER BY t.finished_at DESC LIMIT 5000
    """, (unit_id,)).fetchall()
    busy_elsewhere = conn.execute("""
        SELECT r.account_id,t.called_at,s.default_duration_minutes
        FROM tickets t JOIN resources r ON r.id=t.resource_id
        JOIN unit_services s ON s.id=t.service_id
        WHERE t.status='active' AND r.unit_id<>%s AND r.account_id IN
          (SELECT account_id FROM resources WHERE unit_id=%s AND is_active)
        ORDER BY r.account_id,t.id
    """, (unit_id,unit_id)).fetchall()
    now = datetime.now(timezone.utc)
    context = {"unit_id": unit_id, "company_id":unit["company_id"],
               "services": {r["id"]:float(r["default_duration_minutes"]) for r in services},
               "resources":[dict(r) for r in resources], "tickets":[dict(r) for r in tickets],
               "history":[dict(r) for r in history],
               "busy_elsewhere":[dict(r) for r in busy_elsewhere], "now":now.isoformat()}
    context["version"] = context_version(context)
    return context


def context_version(context):
    # Time itself is excluded so a worker result can match; snapshots still age via generated_at.
    data = {k: context[k] for k in ("unit_id","company_id","services","resources","tickets")}
    data["busy_elsewhere"]=context.get("busy_elsewhere",[])
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


def duration_samples(context, ticket, resource_id=None):
    history = context["history"]
    service_id = ticket["service_id"]
    values = [float(r["duration"]) for r in history
              if r["service_id"] == service_id and r["resource_id"] == resource_id]
    if len(values) < 10:
        values = [float(r["duration"]) for r in history if r["service_id"] == service_id]
    values = [v for v in values if math.isfinite(v) and v>0]
    if len(values) >= 10:
        return values, "historical"
    value = context["services"].get(service_id, 15)
    return [value*.6,value,value*1.6], "configured"


def schedule(context, choose_duration):
    """One capacity per person, even when they have several service habilitations."""
    now = datetime.fromisoformat(context["now"])
    resource_to_person = {r["id"]: r["account_id"] for r in context["resources"]}
    eligible = {}
    for row in context["resources"]:
        if not row["is_paused"]:
            eligible.setdefault(row["service_id"], {})[row["account_id"]] = row["id"]
    available = {r["account_id"]:0.0 for r in context["resources"]}
    for busy in context.get("busy_elsewhere",[]):
        called=busy.get("called_at")
        if isinstance(called,str):
            called=datetime.fromisoformat(called)
        elapsed=max(0,(now-called).total_seconds()/60) if called else 0
        base=float(busy["default_duration_minutes"])
        available[busy["account_id"]]=max(available.get(busy["account_id"],0),base-elapsed,base*.25)
    result = {}
    for ticket in context["tickets"]:
        if ticket["status"] != "active":
            continue
        called = ticket.get("called_at")
        if isinstance(called, str):
            called = datetime.fromisoformat(called)
        elapsed = max(0, (now-called).total_seconds()/60) if called else 0
        remaining = choose_duration(ticket, ticket.get("resource_id"), elapsed)
        person = resource_to_person.get(ticket.get("resource_id"))
        if person:
            available[person] = max(available.get(person,0), remaining)
        result[ticket["id"]] = {"wait":0.0,"duration":remaining}
    for ticket in context["tickets"]:
        if ticket["status"] != "waiting":
            continue
        options = eligible.get(ticket["service_id"], {})
        if not options:
            continue  # unavailable is preferable to an invented capacity.
        person = min(options, key=lambda key:(available.get(key,0),key))
        wait = available.get(person,0)
        duration = choose_duration(ticket, options[person], 0)
        result[ticket["id"]] = {"wait":wait,"duration":duration}
        available[person] = wait+duration
    return result


def baseline_context(context):
    runs = []
    methods = set()
    for q in (.1,.5,.9):
        def choose(ticket, resource, elapsed):
            values, method = duration_samples(context,ticket,resource)
            methods.add(method)
            # Conditional empirical tail for in-progress attendance, not max(median-e,0).
            tail = [v-elapsed for v in values if v>elapsed]
            if not tail:
                base = context["services"].get(ticket["service_id"],15)
                tail = [max(1,base*.25),max(2,base*.5),base]
            return max(.05,_quantile(tail,q))
        runs.append(schedule(context,choose))
    method = "historical" if methods == {"historical"} else "configured"
    result = {}
    for ticket in context["tickets"]:
        key = ticket["id"]
        if all(key in run for run in runs):
            # These are scenario envelopes, not a claimed calibrated 80% aggregate interval.
            low,mid,high = sorted(run[key]["wait"] for run in runs)
            result[key] = {"lower_minutes":round(low,2),"median_minutes":round(mid,2),
                           "upper_minutes":round(high,2),"generated_at":context["now"],
                           "method":method,"model_version":None,"stale":False,"experimental":False}
    return result


def persist_forecasts(conn, context, forecasts):
    for ticket in context["tickets"]:
        forecast = forecasts.get(ticket["id"])
        if forecast is None:
            conn.execute("DELETE FROM forecast_snapshots WHERE ticket_id=%s", (ticket["id"],))
            continue
        conn.execute("""
            INSERT INTO forecast_snapshots(ticket_id,queue_id,company_id,unit_id,service_id,
                 lower_minutes,median_minutes,upper_minutes,generated_at,method,model_version,context_version,experimental)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT(ticket_id) DO UPDATE SET lower_minutes=excluded.lower_minutes,
              median_minutes=excluded.median_minutes,upper_minutes=excluded.upper_minutes,
              generated_at=excluded.generated_at,method=excluded.method,
              model_version=excluded.model_version,context_version=excluded.context_version,
              experimental=excluded.experimental
        """, (ticket["id"],ticket["queue_id"],context["company_id"],context["unit_id"],
              ticket["service_id"],forecast["lower_minutes"],forecast["median_minutes"],
              forecast["upper_minutes"],forecast["generated_at"],forecast["method"],
              forecast["model_version"],context["version"],forecast.get("experimental",False)))


def refresh_forecasts_after_mutation(conn, queue_id, reason, ticket_id=None):
    """Optional subsystem failures must not roll back a successful attendance transition."""
    try:
        with conn.transaction():
            unit = conn.execute("SELECT unit_id FROM queue_units WHERE queue_id=%s", (queue_id,)).fetchone()
            if not unit:
                return
            conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                         ("forecast-unit:"+unit["unit_id"],))
            context = load_context(conn,unit["unit_id"])
            persist_forecasts(conn,context,baseline_context(context))
            from psycopg.types.json import Jsonb
            conn.execute("""
                INSERT INTO ml_jobs(kind,scope_key,period_key,payload) VALUES('forecast',%s,%s,%s)
                ON CONFLICT(kind,scope_key,period_key) DO NOTHING
            """, (context["unit_id"],context["version"],Jsonb({"unit_id":context["unit_id"],
                     "context_version":context["version"],"reason":reason})))
    except Exception:
        # Do not log SQL/parameters: tickets may contain private information elsewhere in the tx.
        logger.warning("Forecast subsystem unavailable; attendance preserved")


def forecast_for_ticket(conn, ticket):
    if ticket.get("status") not in ("waiting","active"):
        return None
    row = conn.execute("SELECT * FROM forecast_snapshots WHERE ticket_id=%s", (ticket["id"],)).fetchone()
    if not row:
        return None
    if row["experimental"]:
        laboratory=(os.getenv("APP_ENV")=="lab" and
                    conn.execute("SELECT current_database() AS name").fetchone()["name"]=="temfyla_update")
        if not laboratory:
            # Copied lab snapshots must never turn into operational ML predictions.
            context=load_context(conn,row["unit_id"])
            return baseline_context(context).get(ticket["id"])
    generated = row["generated_at"]
    age=max(0,(datetime.now(timezone.utc)-generated).total_seconds())
    forecast={key:row[key] for key in ("generated_at","method","model_version","experimental")}
    forecast.update({key:round(max(0,row[key]-age/60),2)
                     for key in ("lower_minutes","median_minutes","upper_minutes")})
    return forecast | {"stale":age>120}


def build_forecasts(conn, account_id):
    tickets = conn.execute("""SELECT t.id,t.status,s.default_duration_minutes FROM tickets t JOIN unit_services s ON s.id=t.service_id WHERE t.client_account_id=%s
                              AND t.status IN ('waiting','active') ORDER BY t.id""", (account_id,)).fetchall()
    forecasts = []
    for ticket in tickets:
        forecast = forecast_for_ticket(conn,dict(ticket))
        if forecast:
            forecasts.append({"ticket_id":ticket["id"],"duration_minutes":float(ticket["default_duration_minutes"]),**forecast})
    conflicts = []
    margin = max(0, min(120, float(os.getenv("CONFLICT_TRAVEL_MARGIN_MINUTES", "15"))))
    for i, first in enumerate(forecasts):
        for second in forecasts[i+1:]:
            if first["stale"] or second["stale"]:
                continue
            if max(first["lower_minutes"],second["lower_minutes"]) <= min(
                    first["upper_minutes"]+first["duration_minutes"]+margin,
                    second["upper_minutes"]+second["duration_minutes"]+margin):
                conflicts.append({"ticket_ids":[first["ticket_id"],second["ticket_id"]],
                                  "description":"As janelas de chamada podem se sobrepor; acompanhe as filas."})
    return {"forecasts":forecasts,"conflicts":conflicts}
