"""Run with python -m workers.forecast. DATABASE_URL must be explicitly configured.

No dotenv reads, no executor in HTTP requests, no database connection sent to children.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone
import hashlib
import multiprocessing
import os
from pathlib import Path
import time

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


def connect(url):
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=5)


def cpu_policy(processes=None, threads=1, cpu_count=None):
    cpus = cpu_count or os.cpu_count() or 2
    budget = max(1,cpus-2)  # Reserve two logical CPUs for API/DB on normal hosts.
    processes = min(max(1,processes or 1),budget)
    threads = min(max(1,threads),max(1,budget//processes))
    return {"cpus":cpus,"budget":budget,"processes":processes,"threads":threads,
            "start_method":"spawn"}


def enqueue_weekly(conn, now=None):
    now=now or datetime.now(timezone.utc)
    year,week,_=now.isocalendar()
    key=f"{year}-W{week:02d}"
    companies=conn.execute("SELECT id FROM companies WHERE is_active").fetchall()
    for row in companies:
        conn.execute("""INSERT INTO ml_jobs(kind,scope_key,period_key,payload)
            VALUES('train',%s,%s,%s) ON CONFLICT(kind,scope_key,period_key) DO NOTHING""",
            (row["id"],key,Jsonb({"company_id":row["id"],"cutoff":now.isoformat()})))
    # Refresh passing time even in the absence of a queue transition.
    from app.services.forecast import load_context
    units=conn.execute("SELECT id FROM units WHERE is_active").fetchall()
    for unit in units:
        context=load_context(conn,unit["id"])
        if context and context["tickets"]:
            period=context["version"]+":"+now.strftime("%Y%m%d%H%M")
            conn.execute("""INSERT INTO ml_jobs(kind,scope_key,period_key,payload)
                VALUES('forecast',%s,%s,%s) ON CONFLICT(kind,scope_key,period_key) DO NOTHING""",
                (unit["id"],period,Jsonb({"unit_id":unit["id"],"context_version":context["version"]})))


def claim_job(conn):
    conn.execute("""UPDATE ml_jobs SET state='failed',error_code='attempts_exhausted'
                    WHERE state='running' AND lease_until<now() AND attempts>=3""")
    return conn.execute("""
        WITH selected AS (
          SELECT id FROM ml_jobs WHERE attempts<3 AND next_attempt_at<=now()
            AND (state='pending' OR (state='running' AND lease_until<now()))
          ORDER BY CASE WHEN kind='forecast' THEN 0 ELSE 1 END,id
          FOR UPDATE SKIP LOCKED LIMIT 1
        ) UPDATE ml_jobs j SET state='running',attempts=attempts+1,claimed_at=now(),
              lease_until=now()+interval '2 minutes'
          FROM selected WHERE j.id=selected.id RETURNING j.*
    """).fetchone()


def heartbeat(conn,job):
    return conn.execute("""UPDATE ml_jobs SET lease_until=now()+interval '2 minutes'
        WHERE id=%s AND attempts=%s AND state='running' RETURNING id""",
        (job["id"],job["attempts"])).fetchone() is not None


def prepare_job(conn,job,*,laboratory=False):
    payload=job["payload"]
    if job["kind"]=="forecast":
        from app.services.forecast import load_context
        from ml.registry import active_model
        context=load_context(conn,payload["unit_id"])
        if not context or context["version"]!=payload["context_version"]:
            return {"skip":"stale_context"}
        metadata=active_model(conn,context["company_id"],laboratory=laboratory)
        return {"context":context,"model":dict(metadata) if metadata else None}
    from ml.features import extract_training
    records=extract_training(conn,payload["company_id"],cutoff=datetime.fromisoformat(payload["cutoff"]))
    if sum(not r["censored"] for r in records)<100:
        return {"skip":"insufficient_observed_data"}
    from ml.registry import artifact_root
    version="weekly-"+hashlib.sha256(payload["company_id"].encode()).hexdigest()[:12]+"-"+str(job["id"])
    output=artifact_root()/version/str(job["attempts"])
    return {"records":records,"version":version,"output":str(output)}


def execute_cpu(kind,payload,threads):
    """Importable on Windows/Linux spawn. Arguments contain no connection/socket."""
    if "skip" in payload:
        return payload
    if kind=="forecast":
        from ml.inference import simulate
        return {"context":payload["context"],"forecasts":simulate(payload["context"],payload["model"],threads=threads)}
    from ml.train import train_experiment
    return train_experiment(payload["records"],payload["output"],version=payload["version"],
                            threads=threads,source="observed-operational")


def finish_job(conn,job,result=None,error=None):
    # Lock plus attempt token means a worker with an expired lease cannot publish stale output.
    current=conn.execute("SELECT * FROM ml_jobs WHERE id=%s FOR UPDATE",(job["id"],)).fetchone()
    if current["state"]!="running" or current["attempts"]!=job["attempts"]:
        return False
    if error:
        conn.execute("""UPDATE ml_jobs SET state=%s,error_code=%s,lease_until=NULL,
            next_attempt_at=now()+interval '1 minute' WHERE id=%s""",
            ("failed" if job["attempts"]>=3 else "pending",type(error).__name__,job["id"]))
        return False
    if "skip" not in result and job["kind"]=="forecast":
        from app.services.forecast import load_context,persist_forecasts
        context=result["context"]
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",("forecast-unit:"+context["unit_id"],))
        current_context=load_context(conn,context["unit_id"])
        if current_context["version"]!=context["version"]:
            result={"skip":"stale_context"}
        else:
            persist_forecasts(conn,context,result["forecasts"])
            # Same durable invalidation stream as domain changes; no per-process broadcast.
            if conn.execute("SELECT to_regclass('event_outbox') AS relation").fetchone()["relation"]:
                conn.execute("SELECT pg_advisory_xact_lock(748219031)")
                conn.execute("""INSERT INTO event_outbox(account_id,unit_id,queue_id,ticket_id,event_type)
                    SELECT t.client_account_id,qu.unit_id,t.queue_id,t.id,'FORECAST_UPDATED'
                    FROM tickets t JOIN queue_units qu ON qu.queue_id=t.queue_id
                    WHERE t.id=ANY(%s) AND qu.unit_id=%s ORDER BY t.id""",
                    (list(result["forecasts"]),context["unit_id"]))
                conn.execute("SELECT pg_notify('temfyla_events',%s)",(context["unit_id"],))
            result={"published":len(result["forecasts"]),"context_version":context["version"]}
    elif "skip" not in result:
        from ml.registry import register_candidate
        register_candidate(conn,job["payload"]["company_id"],result)
        result={"candidate_version":result["version"],"promoted":False}
    conn.execute("""UPDATE ml_jobs SET state='succeeded',completed_at=now(),lease_until=NULL,
        result=%s,error_code=NULL WHERE id=%s""",(Jsonb(result),job["id"]))
    return True


def run_worker(url,*,once=False,processes=1,threads=1,schedule_jobs=True,laboratory=False):
    policy=cpu_policy(processes,threads)
    if laboratory:
        from ml.registry import require_laboratory
        with connect(url) as conn:
            require_laboratory(conn,True)
    # Executor lifetime equals worker lifetime. DB I/O remains in this process.
    executor=ProcessPoolExecutor(max_workers=policy["processes"],
                                 mp_context=multiprocessing.get_context("spawn"))
    pending={}
    scheduled_at=0
    try:
        while True:
            if schedule_jobs and time.monotonic()-scheduled_at>60:
                with connect(url) as conn:
                    enqueue_weekly(conn)
                scheduled_at=time.monotonic()
            while len(pending)<policy["processes"]:
                with connect(url) as conn:
                    job=claim_job(conn)
                if not job:
                    break
                try:
                    with connect(url) as conn:
                        payload=prepare_job(conn,job,laboratory=laboratory)
                    future=executor.submit(execute_cpu,job["kind"],payload,policy["threads"])
                    pending[future]=job
                except Exception as exc:
                    with connect(url) as conn:
                        finish_job(conn,job,error=exc)
            if not pending:
                if once:
                    break
                time.sleep(2)
                continue
            completed,_=wait(pending,timeout=15,return_when=FIRST_COMPLETED)
            for future in completed:
                job=pending.pop(future)
                try:
                    result=future.result()
                    with connect(url) as conn:
                        finish_job(conn,job,result=result)
                except Exception as exc:
                    with connect(url) as conn:
                        finish_job(conn,job,error=exc)
            for job in pending.values():
                with connect(url) as conn:
                    heartbeat(conn,job)
    finally:
        executor.shutdown(wait=True,cancel_futures=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once",action="store_true")
    parser.add_argument("--no-schedule",action="store_true")
    parser.add_argument("--processes",type=int,default=1)
    parser.add_argument("--threads",type=int,default=1)
    parser.add_argument("--laboratory",action="store_true")
    parser.add_argument("--env-file",help="Load an explicitly selected local configuration")
    args=parser.parse_args()
    if args.env_file:
        from dotenv import load_dotenv
        load_dotenv(args.env_file,override=True)
        os.environ["ML_DATABASE_URL"]=os.environ.get("DATABASE_URL","")
    url=os.environ.get("ML_DATABASE_URL")
    if not url:
        parser.error("Set ML_DATABASE_URL explicitly; no database is selected implicitly")
    run_worker(url,once=args.once,processes=args.processes,threads=args.threads,
               schedule_jobs=not args.no_schedule,laboratory=args.laboratory)


if __name__=="__main__":
    main()
