"""Run D01 and check schedule coverage and the ordinary SQL/HTTP report."""
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = subprocess.check_output(
        ["docker", "compose", "exec", "-T", "api", "python", "-m", "app.experiment_cli",
         "start", "--task", "D01", "--trials", "1"], cwd=ROOT, text=True,
    )
    print(output, end="")
    batch_line, = [line for line in output.splitlines() if line.startswith("BATCH_ID ")]
    batch = UUID(batch_line.split()[1])
    base = os.environ.get("REPORT_URL", "http://127.0.0.1:8013").rstrip("/")
    subprocess.run([sys.executable, "scripts/phase7_check.py", str(batch), "--url", base],
                   cwd=ROOT, check=True)
    with urlopen(f"{base}/reports/{batch}", timeout=120) as response:
        report = json.load(response)
    rows = [r for r in report["metrics"] if r["cohort"] == "all_slots" and r["scenario_group"] == "all"]
    arms = {"baseline", "prompt", "fixed", "manual", "generated"}
    if {r["arm"] for r in rows} != arms or len(rows) != len(arms):
        raise SystemExit("Unexpected D01 arms")
    for row in rows:
        if (row["recorded_slots"] != 3 or row["model_errors"] or
                row["tcr_den"] + row["approval_blocked"] != 3):
            raise SystemExit(f"Incomplete D01 schedule: {row['arm']}")
    target = ROOT / "results" / "sample" / f"{batch}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2) + "\n")
    print("PASS: 15 sample slots verified.", target)


if __name__ == "__main__":
    main()
