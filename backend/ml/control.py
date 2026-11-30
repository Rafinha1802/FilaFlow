"""Explicit local-laboratory activation. No production promotion bypass exists."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from ml.registry import activate_laboratory,require_laboratory
from workers.forecast import connect


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["activate-laboratory","deactivate-laboratory"])
    parser.add_argument("--company-id",required=True)
    parser.add_argument("--artifact",help="Path to model.cbm under ML_ARTIFACT_DIR")
    parser.add_argument("--laboratory",action="store_true")
    parser.add_argument("--env-file",help="Explicit local laboratory configuration")
    args=parser.parse_args()
    if args.env_file:
        from dotenv import load_dotenv
        load_dotenv(args.env_file,override=True)
        os.environ["ML_DATABASE_URL"]=os.environ.get("DATABASE_URL","")
    if not os.getenv("ML_DATABASE_URL"):
        parser.error("ML_DATABASE_URL must select the dedicated laboratory database")
    with connect(os.environ["ML_DATABASE_URL"]) as conn:
        require_laboratory(conn,args.laboratory)
        if args.action=="deactivate-laboratory":
            conn.execute("UPDATE ml_models SET state='retired' WHERE company_id=%s AND state='active' AND manifest->>'laboratory'='true'",(args.company_id,))
        else:
            if not args.artifact:
                parser.error("--artifact is required for activation")
            path=Path(args.artifact).resolve()
            manifest=json.loads(path.with_name("manifest.json").read_text(encoding="utf-8"))
            result={"version":manifest["version"]+"-lab-"+hashlib.sha256(args.company_id.encode()).hexdigest()[:8],"artifact_path":str(path),
                    "artifact_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                    "feature_schema":manifest["feature_schema"],"manifest":manifest,
                    "metrics":manifest["evaluation"]}
            activate_laboratory(conn,args.company_id,result,explicit=args.laboratory)
    print("Laboratory model lifecycle updated; clinical accuracy not evaluated.")


if __name__=="__main__":
    main()
