"""python -m ml.laboratory --rows 1200 [--aggregate-database] (no database writes)."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from ml.features import extract_aggregate_profile
from ml.synthetic import generate_dataset
from ml.train import train_experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=1200)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--aggregate-database", action="store_true")
    parser.add_argument("--output", default="ml/artifacts/laboratory")
    parser.add_argument("--source-env",help="Explicit read-only source configuration for aggregate extraction")
    args = parser.parse_args()
    if args.source_env:
        from dotenv import dotenv_values
        os.environ["ML_SOURCE_DATABASE_URL"]=dotenv_values(args.source_env).get("DATABASE_URL","")
    profile = None
    if args.aggregate_database:
        import psycopg
        from psycopg.rows import dict_row
        with psycopg.connect(os.environ["ML_SOURCE_DATABASE_URL"], row_factory=dict_row,
                             connect_timeout=5, options="-c default_transaction_read_only=on") as conn:
            profile = extract_aggregate_profile(conn)
    records = generate_dataset(args.rows, aggregate_profile=profile)
    cpu_budget = max(1, (os.cpu_count() or 2)-2)
    result = train_experiment(records, args.output, version="lab-"+datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S"),
                              threads=min(max(1, args.threads), cpu_budget),
                              source="synthetic-with-observed-aggregate" if profile else "synthetic-only",
                              aggregate_profile=profile)
    print(json.dumps({"version":result["version"], "output":str(Path(args.output).resolve()),
                      "origin":result["manifest"]["origins"], "evaluation":result["metrics"],
                      "clinical_accuracy": "not evaluated"}, indent=2))


if __name__ == "__main__":
    main()
