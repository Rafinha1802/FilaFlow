"""Reproducible CPU load measurement, no database or claim of performance improvement."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime,timezone
import argparse
import json
import multiprocessing
import os
from pathlib import Path
import time

from app.services.forecast import baseline_context
from workers.forecast import cpu_policy


def workload(tickets=100):
    resources=[{"id":f"r-{r}","account_id":f"p-{r}","service_id":f"s-{s}","is_paused":False}
               for r in range(4) for s in range(3)]
    return {"unit_id":"synthetic-u","company_id":"synthetic-c","now":datetime.now(timezone.utc).isoformat(),
            "services":{f"s-{s}":15+5*s for s in range(3)},"resources":resources,"history":[],
            "tickets":[{"id":i,"status":"waiting","service_id":f"s-{i%3}",
                        "is_priority":False} for i in range(tickets)]}


def measured_simulation(context):
    from ml.inference import simulate
    started=time.perf_counter()
    result=simulate(context,simulations=128)
    return {"pid":os.getpid(),"milliseconds":(time.perf_counter()-started)*1000,"forecasts":len(result)}


def percentiles(values):
    from ml.train import percentile
    return {"p50_ms":percentile(values,.5),"p95_ms":percentile(values,.95),"p99_ms":percentile(values,.99)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batches",type=int,default=30)
    parser.add_argument("--tickets",type=int,default=100)
    parser.add_argument("--processes",type=int,default=2)
    parser.add_argument("--output",default="ml/artifacts/load-report.json")
    args=parser.parse_args()
    context=workload(args.tickets)
    baseline=[]
    for _ in range(args.batches):
        start=time.perf_counter()
        baseline_context(context)
        baseline.append((time.perf_counter()-start)*1000)
    policy=cpu_policy(args.processes,1)
    start=time.perf_counter()
    with ProcessPoolExecutor(max_workers=policy["processes"],mp_context=multiprocessing.get_context("spawn")) as executor:
        measured=list(executor.map(measured_simulation,[context]*args.batches))
    elapsed=time.perf_counter()-start
    report={"origin":"synthetic-load-only","policy":policy,"batches":args.batches,
            "tickets_per_batch":args.tickets,"api_baseline":percentiles(baseline),
            "worker_cpu":percentiles([r["milliseconds"] for r in measured]),
            "worker_pids":sorted({r["pid"] for r in measured}),
            "spawn_included_elapsed_seconds":elapsed,"batches_per_second":args.batches/elapsed,
            "limitation":"Different algorithms/workloads; no claim of speedup, production latency or clinical accuracy."}
    output=Path(args.output)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
