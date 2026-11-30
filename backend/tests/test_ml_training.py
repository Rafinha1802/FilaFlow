"""Laboratory correctness is separate from operational accuracy."""
from copy import deepcopy
from datetime import datetime,timezone
import json
import os

import pytest

from ml.features import FEATURES,feature_record,snapshot_manifest
from ml.synthetic import generate_dataset
from ml.train import metrics,temporal_split,train_experiment


def test_allowlist_factory_reproducibility_and_censoring():
    first=generate_dataset(150)
    assert first==generate_dataset(150)
    serialized=json.dumps(first)
    assert all(key not in serialized for key in ("customer_name","email","document","account_id"))
    assert sum(r["censored"] for r in first)==5
    manifest=snapshot_manifest(first,source="synthetic-only")
    assert manifest["origins"]=={"observed":0,"synthetic":150}
    assert manifest["features"]==list(FEATURES)
    train,val,test=temporal_split(first)
    assert max(r["finished_at"] for r in train)<=val[0]["started_at"]
    assert max(r["finished_at"] for r in val)<=test[0]["started_at"]


def test_invalid_duration_and_metric_interpretation():
    with pytest.raises(ValueError):
        feature_record({"called_at":datetime.now(timezone.utc),"finished_at":datetime(2000,1,1,tzinfo=timezone.utc)})
    report=metrics([1,2,3],[[0,1,2],[1,2,3],[2,3,4]])
    assert report["mae_minutes"]==0 and report["coverage80"]==1


@pytest.mark.skipif(os.getenv("RUN_ML_TRAINING")!="1",reason="Run in .venv-ml with RUN_ML_TRAINING=1")
def test_native_catboost_temporal_experiment(tmp_path,monkeypatch):
    pytest.importorskip("catboost")
    monkeypatch.setenv("ML_ARTIFACT_DIR",str(tmp_path))
    records=generate_dataset(220)
    result=train_experiment(records,str(tmp_path/"native"),version="unit-lab",iterations=15)
    from pathlib import Path
    assert Path(result["artifact_path"]).is_file()
    assert result["metrics"]["temporal"]
    assert result["manifest"]["origins"]["observed"]==0
