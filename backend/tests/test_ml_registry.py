import os
import pytest

from ml.registry import promotion_issues,verify_artifact,require_laboratory
from ml.synthetic import generate_dataset
from ml.train import train_experiment
from workers.forecast import cpu_policy


def test_promotion_rejects_synthetic_regression_and_bad_artifact(tmp_path,monkeypatch):
    monkeypatch.setenv("ML_ARTIFACT_DIR",str(tmp_path))
    model={"artifact_path":str(tmp_path/"model.cbm"),"artifact_sha256":"bad","feature_schema":"duration-v1",
           "manifest":{"origins":{"synthetic":500,"observed":0}},"metrics":{}}
    assert promotion_issues(model)
    with pytest.raises(ValueError):
        verify_artifact(model)
    model["artifact_path"]=str(tmp_path.parent/"untrusted.cbm")
    with pytest.raises(ValueError):
        verify_artifact(model)


def test_cpu_budget_and_laboratory_requires_explicit_environment(monkeypatch):
    for cpus in (1,2,4,8):
        policy=cpu_policy(20,20,cpu_count=cpus)
        assert policy["processes"]*policy["threads"]<=policy["budget"]
        assert policy["start_method"]=="spawn"
    monkeypatch.setenv("APP_ENV","production")
    with pytest.raises(ValueError):
        require_laboratory(None,True)


@pytest.mark.skipif(os.getenv("RUN_ML_TRAINING")!="1",reason="Native model environment required")
def test_native_inference_and_corruption_fallback(tmp_path,monkeypatch):
    pytest.importorskip("catboost")
    monkeypatch.setenv("ML_ARTIFACT_DIR",str(tmp_path))
    result=train_experiment(generate_dataset(220),str(tmp_path/"native"),version="native",iterations=15)
    assert verify_artifact(result).is_file()
    assert promotion_issues(result)
    from ml.inference import simulate
    from test_ml_forecast import context
    result["manifest"]["laboratory"]=True
    prediction=simulate(context(),result,simulations=16)[2]
    assert prediction["method"]=="catboost" and prediction["experimental"]
    result["artifact_sha256"]="corrupt"
    prediction=simulate(context(),result,simulations=16)[2]
    assert prediction["method"]=="configured" and not prediction["experimental"]
