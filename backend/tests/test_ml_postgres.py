"""Durability, tenant isolation and restart behavior in a disposable PostgreSQL schema."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
import hashlib
import os

import pytest
from psycopg.types.json import Jsonb

from app.services.forecast import (baseline_context,build_forecasts,context_version,
                                   load_context,refresh_forecasts_after_mutation)
from ml.features import extract_training
from ml.registry import (active_model,activate_laboratory,change_active,register_candidate,
                         require_laboratory)
from workers.forecast import (claim_job,connect,enqueue_weekly,execute_cpu,finish_job,
                              prepare_job,run_worker)


def seed(conn):
    conn.execute("""INSERT INTO accounts(id,email,password_hash,is_active,name,is_platform,email_verified_at)
        VALUES('p','p@example.invalid','fixture-only',true,'Fixture',true,now()),
              ('customer','customer@example.invalid','fixture-only',true,'Fixture',false,now()),
              ('other-customer','other@example.invalid','fixture-only',true,'Fixture',false,now())""")
    conn.execute("INSERT INTO client_profiles(account_id,display_name) VALUES('customer','Fixture'),('other-customer','Fixture')")
    for company,unit,service,queue in (("c","u","s","q"),("other-c","other-u","other-s","other-q")):
        conn.execute("INSERT INTO companies(id,name) VALUES(%s,'Fixture')",(company,))
        conn.execute("INSERT INTO units(id,name,company_name,company_id) VALUES(%s,'Fixture','Fixture',%s)",(unit,company))
        conn.execute("INSERT INTO unit_services(id,unit_id,name,default_duration_minutes) VALUES(%s,%s,'Fixture',10)",(service,unit))
        conn.execute("""INSERT INTO queues(id,company_name,unit_name,attendant_name,room,service_name,service_id)
            VALUES(%s,'Fixture','Fixture','Fixture','Fixture','Fixture',%s)""",(queue,service))
        conn.execute("INSERT INTO queue_units(queue_id,unit_id) VALUES(%s,%s)",(queue,unit))
        conn.execute("INSERT INTO resources(id,account_id,unit_id,name) VALUES(%s,'p',%s,'Fixture')",("r-"+unit,unit))
        conn.execute("INSERT INTO resource_services(resource_id,service_id) VALUES(%s,%s)",("r-"+unit,service))
        for i,client in enumerate(("customer","other-customer")):
            conn.execute("""INSERT INTO tickets(queue_id,service_id,customer_name,service_name,is_priority,
                order_key,client_account_id) VALUES(%s,%s,'Fixture','Fixture',false,%s,%s)""",
                (queue,service,i,client))


def candidate(tmp_path,version):
    path=tmp_path/(version+".cbm")
    path.write_bytes(b"registry-fixture-native-loading-is-tested-separately")
    metrics={"mae_minutes":2.,"pinball":1.,"coverage80":.8,"mean_width_minutes":10.}
    return {"version":version,"artifact_path":str(path),"artifact_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
            "feature_schema":"duration-v1","metrics":{"model":metrics,
              "baseline":{**metrics,"mae_minutes":3.,"pinball":2.},
              "temporal":True,"train_rows":200,"test_rows":50},
            "manifest":{"origins":{"observed":300,"synthetic":0}}}


def test_postgres_forecast_isolation_jobs_and_restart(v2db):
    with connect(v2db) as conn:
        seed(conn)
        refresh_forecasts_after_mutation(conn,"q","test")
        refresh_forecasts_after_mutation(conn,"q","duplicate")
        context=load_context(conn,"u")
        assert len(baseline_context(context))==2
        assert conn.execute("SELECT count(*) AS n FROM ml_jobs").fetchone()["n"]==1
        result=build_forecasts(conn,"customer")
        assert len(result["forecasts"])==1
        assert not result["forecasts"][0]["experimental"]
        own=conn.execute("SELECT id FROM tickets WHERE client_account_id='customer' AND queue_id='q'").fetchone()["id"]
        assert result["forecasts"][0]["ticket_id"]==own
    def claim():
        with connect(v2db) as conn:
            return claim_job(conn)
    with ThreadPoolExecutor(max_workers=2) as pool:
        claims=list(pool.map(lambda _:claim(),range(2)))
    assert sum(job is not None for job in claims)==1
    old=next(job for job in claims if job)
    with connect(v2db) as conn:
        conn.execute("UPDATE ml_jobs SET lease_until=now()-interval '1 minute' WHERE id=%s",(old["id"],))
    with connect(v2db) as conn:
        recovered=claim_job(conn)
        assert recovered["attempts"]==2
        assert not finish_job(conn,old,result={"skip":"expired"})
        payload=prepare_job(conn,recovered)
        output=execute_cpu("forecast",payload,1)
        conn.execute("UPDATE tickets SET version=version+1 WHERE queue_id='q'")
        assert finish_job(conn,recovered,result=output)
        assert conn.execute("SELECT result FROM ml_jobs WHERE id=%s",(old["id"],)).fetchone()["result"]=={"skip":"stale_context"}
        enqueue_weekly(conn,datetime(2026,11,30,tzinfo=timezone.utc))
        enqueue_weekly(conn,datetime(2026,11,30,tzinfo=timezone.utc))
        assert conn.execute("SELECT count(*) AS n FROM ml_jobs WHERE kind='train'").fetchone()["n"]==2


def test_postgres_promotion_rollback_and_laboratory_guards(v2db,tmp_path,monkeypatch):
    monkeypatch.setenv("ML_ARTIFACT_DIR",str(tmp_path))
    with connect(v2db) as conn:
        seed(conn)
        first,second=candidate(tmp_path,"model-1"),candidate(tmp_path,"model-2")
        register_candidate(conn,"c",first)
        assert active_model(conn,"c") is None
        change_active(conn,"model-1","p","Temporal evaluation accepted")
        register_candidate(conn,"c",second)
        change_active(conn,"model-2","p","Temporal evaluation accepted")
        change_active(conn,"model-1","p","Rollback after operational review",rollback=True)
        assert active_model(conn,"c")["version"]=="model-1"
        synthetic=candidate(tmp_path,"synthetic")
        synthetic["manifest"]["origins"]={"observed":0,"synthetic":300}
        register_candidate(conn,"c",synthetic)
        with pytest.raises(ValueError,match="observed"):
            change_active(conn,"synthetic","p","Attempt synthetic promotion")
        monkeypatch.setenv("APP_ENV","production")
        with pytest.raises(ValueError):
            activate_laboratory(conn,"c",synthetic,explicit=True)
        monkeypatch.setenv("APP_ENV","lab")
        name=conn.execute("SELECT current_database() AS name").fetchone()["name"]
        if name!="temfyla_update":
            with pytest.raises(ValueError,match="temfyla_update"):
                activate_laboratory(conn,"c",synthetic,explicit=True)
        else:
            # New version avoids overwriting an existing operational candidate's provenance.
            lab=candidate(tmp_path,"lab")
            lab["manifest"]["origins"]={"observed":0,"synthetic":300}
            activate_laboratory(conn,"c",lab,explicit=True)
            assert active_model(conn,"c") is None
            assert active_model(conn,"c",laboratory=True)["manifest"]["laboratory"]


@pytest.mark.skipif(os.getenv("RUN_ML_SPAWN")!="1",reason="Explicit process integration run")
def test_postgres_two_spawn_processes_publish_fallback(v2db):
    with connect(v2db) as conn:
        seed(conn)
        refresh_forecasts_after_mutation(conn,"q","spawn")
        refresh_forecasts_after_mutation(conn,"other-q","spawn")
    run_worker(v2db,once=True,processes=2,threads=1,schedule_jobs=False)
    with connect(v2db) as conn:
        jobs=conn.execute("SELECT * FROM ml_jobs ORDER BY id").fetchall()
        assert len(jobs)==2 and all(row["state"]=="succeeded" for row in jobs)
        assert conn.execute("SELECT count(*) AS n FROM forecast_snapshots").fetchone()["n"]==4


def test_postgres_extraction_does_not_leak_or_use_future_labels(v2db):
    now=datetime.now(timezone.utc)
    with connect(v2db) as conn:
        seed(conn)
        conn.execute("""UPDATE tickets SET called_at=%s,finished_at=%s WHERE queue_id='q'""",
                     (now-timedelta(minutes=20),now+timedelta(minutes=10)))
        records=extract_training(conn,"c",cutoff=now)
        assert len(records)==2 and all(row["censored"] for row in records)
        assert all(row["duration_minutes"] is None for row in records)
        assert all("customer_name" not in row and "client_account_id" not in row for row in records)
        conn.execute("UPDATE tickets SET configured_duration_at_start=12 WHERE queue_id='q'")
        conn.execute("UPDATE unit_services SET default_duration_minutes=99 WHERE id='s'")
        records=extract_training(conn,"c",cutoff=now)
        assert all(row["configured_duration"]==12 for row in records)
