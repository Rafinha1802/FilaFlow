"""Chronological CatBoost experiment with a historical/configured comparator."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import time

from ml.features import CATEGORICAL, FEATURES, SCHEMA_VERSION, snapshot_manifest

QUANTILES = (.1, .5, .9)


def percentile(values, q):
    ordered = sorted(values)
    if not ordered:
        raise ValueError("Empty sample")
    point = (len(ordered) - 1) * q
    lower = int(point)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (point - lower)


def baseline_predict(train, row):
    for keys in (("service", "resource"), ("service",), ("company",)):
        values = [r["duration_minutes"] for r in train if all(r[k] == row[k] for k in keys)]
        if len(values) >= 10:
            return [percentile(values, q) for q in QUANTILES]
    configured = row["configured_duration"]
    return [configured * .6, configured, configured * 1.6]


def metrics(actual, predictions):
    n = len(actual)
    if not n:
        raise ValueError("Empty evaluation")
    losses = []
    for q_index, q in enumerate(QUANTILES):
        losses.append(sum(max(q * (y - p[q_index]), (q - 1) * (y - p[q_index]))
                          for y, p in zip(actual, predictions)) / n)
    return {"rows": n, "mae_minutes": sum(abs(y-p[1]) for y, p in zip(actual, predictions))/n,
            "pinball": sum(losses)/3, "pinball_by_quantile": losses,
            "coverage80": sum(p[0] <= y <= p[2] for y, p in zip(actual, predictions))/n,
            "mean_width_minutes": sum(p[2]-p[0] for p in predictions)/n,
            "upper_exceeded": sum(y > p[2] for y, p in zip(actual, predictions))/n}


def temporal_split(records):
    completed = sorted((r for r in records if not r["censored"]), key=lambda r:r["started_at"])
    if len(completed) < 100:
        raise ValueError("At least 100 completed examples required for an experiment")
    first, second = int(len(completed)*.7), int(len(completed)*.85)
    validation_start = completed[first]["started_at"]
    test_start = completed[second]["started_at"]
    # A completed label can only enter a training cut once its end is known.
    train = [r for r in completed[:first] if r["finished_at"] <= validation_start]
    validation = [r for r in completed[first:second] if r["finished_at"] <= test_start]
    test = completed[second:]
    if min(map(len, (train, validation, test))) < 10:
        raise ValueError("Insufficient mature labels in temporal folds")
    return train, validation, test


def train_experiment(records, output_dir: str, *, version: str, threads=1, iterations=250,
                     source="laboratory", aggregate_profile=None):
    # Import only inside the CPU worker/laboratory entry point.
    from catboost import CatBoostRegressor
    import pandas as pd

    target = Path(output_dir).resolve()
    target.mkdir(parents=True, exist_ok=True)
    train, validation, test = temporal_split(records)
    def frame(rows):
        return pd.DataFrame([{name: row[name] for name in FEATURES} for row in rows])
    started = time.perf_counter()
    model = CatBoostRegressor(loss_function="MultiQuantile:alpha=0.1,0.5,0.9",
                             iterations=iterations, depth=5, learning_rate=.05,
                             l2_leaf_reg=8, random_seed=42, thread_count=max(1, threads),
                             task_type="CPU", allow_writing_files=False, verbose=False)
    model.fit(frame(train), [r["duration_minutes"] for r in train],
              cat_features=list(CATEGORICAL),
              eval_set=(frame(validation), [r["duration_minutes"] for r in validation]),
              early_stopping_rounds=35)
    elapsed = time.perf_counter()-started
    infer_start = time.perf_counter()
    raw = model.predict(frame(test), thread_count=max(1, threads))
    inference_ms = (time.perf_counter()-infer_start)*1000
    # Rearrangement is explicit; no assumption that independently fitted quantiles cannot cross.
    predictions = [sorted(max(.05, float(v)) for v in row) for row in raw]
    if not all(math.isfinite(v) for row in predictions for v in row):
        raise ValueError("Non-finite model output")
    reference = [baseline_predict(train, row) for row in test]
    actual = [row["duration_minutes"] for row in test]
    report = {"model": metrics(actual, predictions), "baseline": metrics(actual, reference),
              "temporal": True, "train_rows": len(train), "validation_rows": len(validation),
              "test_rows": len(test), "train_max_finished_at": max(r["finished_at"] for r in train),
              "validation_start": validation[0]["started_at"], "test_start": test[0]["started_at"],
              "train_seconds": elapsed, "test_batch_inference_ms": inference_ms,
              "threads": threads, "iterations": model.tree_count_}
    manifest = snapshot_manifest(records, source=source, aggregate_profile=aggregate_profile)
    manifest.update(version=version, evaluation=report, synthetic_accuracy_is_not_real_accuracy=True)
    model_path = target / "model.cbm"
    model.save_model(str(model_path), format="cbm")
    artifact_sha = hashlib.sha256(model_path.read_bytes()).hexdigest()
    (target/"dataset.json").write_text(json.dumps(records, sort_keys=True), encoding="utf-8")
    (target/"manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (target/"evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return {"version": version, "artifact_path": str(model_path), "artifact_sha256": artifact_sha,
            "feature_schema": SCHEMA_VERSION, "metrics": report, "manifest": manifest}
