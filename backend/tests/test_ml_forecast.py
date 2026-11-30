"""Resource scheduling and statistical fallback invariants, independent of CatBoost."""
from datetime import datetime,timedelta,timezone
import sys

from app.services.forecast import baseline_context,context_version,schedule


def context(resources=None,tickets=None):
    now=datetime.now(timezone.utc)
    return {"unit_id":"u","company_id":"c","now":now.isoformat(),
            "services":{"s":10,"other":20},"history":[],
            "resources":resources or [{"id":"r","account_id":"p","service_id":"s","is_paused":False}],
            "tickets":tickets or [{"id":1,"status":"waiting","service_id":"s","is_priority":False},
                                   {"id":2,"status":"waiting","service_id":"s","is_priority":False}]}


def test_shared_person_capacity_and_parallel_resources():
    data=context()
    result=schedule(data,lambda *_:10)
    assert [result[i]["wait"] for i in (1,2)]==[0,10]
    data["resources"].append({"id":"r2","account_id":"p2","service_id":"s","is_paused":False})
    assert schedule(data,lambda *_:10)[2]["wait"]==0
    data["resources"][1]["account_id"]="p"
    assert schedule(data,lambda *_:10)[2]["wait"]==10


def test_cross_service_sharing_habilitation_and_pause():
    data=context()
    data["resources"].append({"id":"r","account_id":"p","service_id":"other","is_paused":False})
    data["tickets"][1]["service_id"]="other"
    assert schedule(data,lambda *_:10)[2]["wait"]==10
    data["resources"][1]["is_paused"]=True
    assert 2 not in schedule(data,lambda *_:10)


def test_active_elapsed_tail_remains_positive_and_external_person_busy():
    data=context()
    data["tickets"][0].update(status="active",resource_id="r",
                             called_at=datetime.now(timezone.utc)-timedelta(minutes=60))
    result=baseline_context(data)
    assert result[2]["median_minutes"]>0
    assert result[1]["median_minutes"]==0
    data["tickets"]=data["tickets"][1:]
    data["busy_elsewhere"]=[{"account_id":"p","called_at":data["now"],"default_duration_minutes":20}]
    assert schedule(data,lambda *_:10)[2]["wait"]==20


def test_context_changes():
    data=context()
    before=context_version(data)
    data["resources"][0]["is_paused"]=True
    assert before!=context_version(data)


def test_api_forecast_module_has_no_native_ml_dependency():
    import subprocess
    result=subprocess.run([sys.executable,'-c',"import app.services.forecast,sys; assert 'catboost' not in sys.modules"],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
