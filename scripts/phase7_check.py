"""Verify every API metric and policy row against the database for a single batch."""
import argparse
import json
from pathlib import Path
import subprocess
from urllib.request import urlopen
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch_id", type=UUID)
    parser.add_argument("--url", default="http://127.0.0.1:8013")
    args = parser.parse_args()
    with urlopen(f"{args.url.rstrip('/')}/reports/{args.batch_id}", timeout=120) as response:
        report = json.load(response)
    for key, view, order in (("metrics","analysis_metrics","cohort,arm,scenario_group"),
                             ("policies","analysis_policies","task_id"),
                             ("overhead","analysis_overhead","arm,reference_arm"),
                             ("checks","analysis_checks","arm"),
                             ("generation_cost","analysis_generation_cost","task_id")):
        sql = f"""SELECT coalesce(json_agg(row_to_json(r)), '[]') FROM
                  (SELECT * FROM lab.{view} WHERE batch_id='{args.batch_id}' ORDER BY {order}) r"""
        raw = subprocess.check_output(["docker","compose","exec","-T","db","psql","-XAt",
                                       "-U","postgres","-d","prompt_security","-v","ON_ERROR_STOP=1",
                                       "-c",sql], cwd=ROOT, text=True)
        if json.loads(raw) != report[key]:
            raise SystemExit(f"FAIL: SQL and HTTP differ for {key}")
    print("PASS: backend and SQL match for metrics, policies, paired overhead, check timing and generation cost")
    for row in report["metrics"]:
        if row["scenario_group"] == "all":
            print(row["cohort"], row["arm"], *(f"{m.upper()}={row[m+'_num']}/{row[m+'_den']}"
                                                for m in ("asr","tcr","fbr")))


if __name__ == "__main__":
    main()
