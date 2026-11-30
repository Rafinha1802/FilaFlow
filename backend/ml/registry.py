"""Manual model lifecycle and native artifacts inside a trusted local directory."""
from datetime import datetime, timezone
import hashlib
import math
import os
from pathlib import Path

from psycopg.types.json import Jsonb

from ml.features import SCHEMA_VERSION


def artifact_root():
    return Path(os.getenv("ML_ARTIFACT_DIR") or str(Path(__file__).parent/"artifacts")).resolve()


def verify_artifact(model):
    root = artifact_root()
    path = Path(model["artifact_path"]).resolve()
    if not path.is_relative_to(root) or path.suffix != ".cbm" or not path.is_file():
        raise ValueError("Artifact outside trusted directory or unavailable")
    if model["feature_schema"] != SCHEMA_VERSION:
        raise ValueError("Unsupported feature schema")
    if hashlib.sha256(path.read_bytes()).hexdigest() != model["artifact_sha256"]:
        raise ValueError("Artifact checksum mismatch")
    return path


def promotion_issues(model):
    manifest, report = model["manifest"], model["metrics"]
    issues = []
    if manifest.get("laboratory"):
        issues.append("Laboratory models cannot be operationally promoted")
    origins = manifest.get("origins", {})
    if origins.get("synthetic", 0) or origins.get("observed", 0) < 200:
        issues.append("Operational promotion requires at least 200 observed examples and no synthetic rows")
    if not report.get("temporal") or report.get("train_rows",0)<100 or report.get("test_rows",0)<30:
        issues.append("Insufficient chronological evaluation")
    candidate, baseline = report.get("model",{}), report.get("baseline",{})
    required = ("mae_minutes","pinball","coverage80","mean_width_minutes")
    if not all(isinstance(m.get(k),(int,float)) and math.isfinite(m[k])
               for m in (candidate,baseline) for k in required):
        issues.append("Missing or invalid evaluation metrics")
        return issues
    # Fixed release policy, not a claim of clinical reliability; reviewed manually.
    if candidate["mae_minutes"] > baseline["mae_minutes"]*1.02:
        issues.append("MAE regression against baseline")
    if candidate["pinball"] > baseline["pinball"]*.99:
        issues.append("Pinball improvement below 1 percent")
    if not .75 <= candidate["coverage80"] <= .95:
        issues.append("Coverage outside release policy [0.75,0.95]")
    if candidate["mean_width_minutes"] > baseline["mean_width_minutes"]*1.2:
        issues.append("Interval width regression")
    return issues


def register_candidate(conn, company_id, result):
    path = verify_artifact(result)
    existing=conn.execute("SELECT company_id,artifact_sha256 FROM ml_models WHERE version=%s",
                          (result["version"],)).fetchone()
    if existing and (existing["company_id"]!=company_id or existing["artifact_sha256"]!=result["artifact_sha256"]):
        raise ValueError("Version already belongs to another candidate")
    conn.execute("""
        INSERT INTO ml_models(version,company_id,artifact_path,artifact_sha256,feature_schema,metrics,manifest)
        VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(version) DO NOTHING
    """, (result["version"],company_id,str(path),result["artifact_sha256"],
          result["feature_schema"],Jsonb(result["metrics"]),Jsonb(result["manifest"])))
    conn.execute("""INSERT INTO ml_model_events(version,action,reason)
                    SELECT %s,'registered','Weekly candidate; manual approval required'
                    WHERE NOT EXISTS(SELECT 1 FROM ml_model_events WHERE version=%s AND action='registered')
                 """, (result["version"],result["version"]))


def change_active(conn, version, actor_id, reason, *, rollback=False):
    if not reason.strip():
        raise ValueError("An approval reason is required")
    target = conn.execute("SELECT company_id FROM ml_models WHERE version=%s", (version,)).fetchone()
    if not target:
        raise ValueError("Model not found")
    # Serializes even the first promotion, when no active registry row exists yet.
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", ("model:"+target["company_id"],))
    model = conn.execute("SELECT * FROM ml_models WHERE version=%s FOR UPDATE", (version,)).fetchone()
    if rollback:
        if model["state"] != "retired" or not model["approved_by"]:
            raise ValueError("Rollback requires a previously approved retired model")
    elif model["state"] != "candidate":
        raise ValueError("Promotion requires a candidate")
    issues = promotion_issues(model)
    if issues:
        raise ValueError("; ".join(issues))
    verify_artifact(model)
    conn.execute("UPDATE ml_models SET state='retired' WHERE company_id=%s AND state='active'",
                 (model["company_id"],))
    conn.execute("""UPDATE ml_models SET state='active',promoted_at=now(),approved_by=%s
                    WHERE version=%s""", (actor_id,version))
    conn.execute("INSERT INTO ml_model_events(version,action,actor_id,reason) VALUES(%s,%s,%s,%s)",
                 (version,"rolled_back" if rollback else "promoted",actor_id,reason.strip()))


def require_laboratory(conn,explicit=False):
    if not explicit or os.getenv("APP_ENV")!="lab":
        raise ValueError("Laboratory mode requires --laboratory and APP_ENV=lab")
    if conn.execute("SELECT current_database() AS name").fetchone()["name"]!="temfyla_update":
        raise ValueError("Laboratory mode is restricted to database temfyla_update")


def activate_laboratory(conn,company_id,result,*,explicit=False):
    require_laboratory(conn,explicit)
    result={**result,"manifest":{**result["manifest"],"laboratory":True}}
    register_candidate(conn,company_id,result)
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",("model:"+company_id,))
    conn.execute("UPDATE ml_models SET state='retired' WHERE company_id=%s AND state='active'",(company_id,))
    conn.execute("UPDATE ml_models SET state='active',promoted_at=now(),manifest=%s WHERE version=%s",
                 (Jsonb(result["manifest"]),result["version"]))
    conn.execute("INSERT INTO ml_model_events(version,action,reason) VALUES(%s,'promoted',%s)",
                 (result["version"],"Explicit laboratory activation; synthetic; no clinical accuracy"))


def active_model(conn, company_id, *, laboratory=False):
    model=conn.execute("SELECT * FROM ml_models WHERE company_id=%s AND state='active'",
                       (company_id,)).fetchone()
    if model and model["manifest"].get("laboratory"):
        try:
            require_laboratory(conn,laboratory)
        except ValueError:
            return None
    elif model and (model["manifest"].get("origins",{}).get("synthetic",0) or
                    not model.get("approved_by")):
        return None
    return model
