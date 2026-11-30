"""CPU-only batch simulation; called in a spawn worker, never by an API request."""
from datetime import datetime, timezone
import math
import random

from app.services.forecast import duration_samples, schedule, _quantile
from ml.features import FEATURES, category
from ml.registry import verify_artifact


def simulate(context, model_metadata=None, *, simulations=256, threads=1):
    rng = random.Random(42)
    model = None
    cache = {}
    if model_metadata:
        try:
            from catboost import CatBoostRegressor
            model = CatBoostRegressor()
            model.load_model(str(verify_artifact(model_metadata)), format="cbm")
        except Exception:
            model = None  # Native artifact unavailable/corrupt => statistical fallback.
    if model:
        import pandas as pd
        keys, batch = [], []
        for ticket in context["tickets"]:
            resources = {r["id"] for r in context["resources"] if r["service_id"]==ticket["service_id"]}
            if ticket.get("resource_id"):
                resources.add(ticket["resource_id"])
            for resource in sorted(resources):
                # Duration features use service start, not current elapsed time.
                now = ticket.get("called_at") or context["now"]
                if isinstance(now,str):
                    now = datetime.fromisoformat(now)
                now=now.astimezone(timezone.utc)
                row = {"company":category(context["company_id"]),"unit":category(context["unit_id"]),
                       "service":category(ticket["service_id"]),"resource":category(resource),
                       "hour":now.hour,"weekday":now.weekday(),"is_priority":int(ticket["is_priority"]),
                       "configured_duration":context["services"].get(ticket["service_id"],15)}
                keys.append((ticket["id"],resource))
                batch.append(row)
        try:
            if batch:
                outputs = model.predict(pd.DataFrame(batch,columns=FEATURES),thread_count=max(1,threads))
                for key, output in zip(keys,outputs):
                    values = sorted(float(v) for v in output)
                    if not all(math.isfinite(v) and v>0 for v in values):
                        raise ValueError("Invalid duration output")
                    # Approximate a distribution between quantiles, explicit bounded tails.
                    grid = [(0,max(.05,values[0]*.5)),(.1,values[0]),(.5,values[1]),
                            (.9,values[2]),(1,values[2]*1.5)]
                    population=[]
                    for i in range(1,200):
                        p=i/200
                        for (p0,v0),(p1,v1) in zip(grid,grid[1:]):
                            if p0 <= p <= p1:
                                population.append(v0+(v1-v0)*(p-p0)/(p1-p0))
                                break
                    cache[key] = population
        except Exception:
            model,cache=None,{}
    totals={}
    methods=set()
    for _ in range(max(16,simulations)):
        def choose(ticket,resource,elapsed):
            values=cache.get((ticket["id"],resource))
            if values:
                method="catboost"
            else:
                values,method=duration_samples(context,ticket,resource)
            methods.add(method)
            tail=[v-elapsed for v in values if v>elapsed]
            if not tail:
                base=context["services"].get(ticket["service_id"],15)
                tail=[max(1,base*.25),max(2,base*.5),base]
            return max(.05,rng.choice(tail))
        for key,output in schedule(context,choose).items():
            totals.setdefault(key,[]).append(output["wait"])
    method = "catboost" if model and cache else ("historical" if methods=={"historical"} else "configured")
    return {key:{"lower_minutes":round(_quantile(values,.1),2),
                 "median_minutes":round(_quantile(values,.5),2),
                 "upper_minutes":round(_quantile(values,.9),2),"generated_at":context["now"],
                 "method":method,"model_version":model_metadata["version"] if method=="catboost" else None,
                 "experimental":bool(model_metadata and model_metadata.get("manifest",{}).get("laboratory")) if method=="catboost" else False,
                 "stale":False} for key,values in totals.items()}
