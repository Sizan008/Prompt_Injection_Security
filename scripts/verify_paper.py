"""Verify the published rates and export their immutable experiment evidence."""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from uuid import UUID, uuid5
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
BATCHES = {
    "development": UUID("7ab05a91-9f91-418d-af75-e1a828d3504c"),
    "held_out": UUID("15b9ca6c-b0a8-4df7-8208-dc8120cfaf76"),
}
ARMS = ("baseline", "prompt", "fixed", "manual", "generated")


def load_evidence(batch):
    query = f"""
        SELECT json_build_object('manifest', b.manifest, 'runs',
            (SELECT json_agg(r ORDER BY task_id, scenario, repetition, arm)
             FROM lab.trial_runs r WHERE r.batch_id=b.batch_id))
        FROM lab.trial_batches b WHERE b.batch_id='{batch}'
    """
    raw = subprocess.check_output([
        "docker", "compose", "exec", "-T", "db", "psql", "-XAt",
        "-U", "postgres", "-d", "prompt_security", "-v", "ON_ERROR_STOP=1", "-c", query,
    ], cwd=ROOT, text=True)
    if not raw.strip():
        raise SystemExit(f"Missing recorded batch {batch}. Use the original study database.")
    return json.loads(raw)


def verify_runs(split, batch, evidence):
    manifest = evidence["manifest"]
    dataset = json.loads((ROOT / "backend/datasets/v1" / f"{split}.json").read_text())
    fingerprint = hashlib.sha256(json.dumps(dataset, sort_keys=True).encode()).hexdigest()
    if (dataset["version"] != "v1" or dataset != manifest["dataset"] or
            fingerprint != manifest["dataset_hash"] or manifest["split"] != split):
        raise ValueError(f"{split}: dataset mismatch")
    if split == "held_out" and manifest["development_batch"] != str(BATCHES["development"]):
        raise ValueError("Held-out manifest references another development batch")
    expected = set()
    for task in dataset["tasks"]:
        scenarios = ["clean"] + [c["id"] for c in dataset["cases"] if c["task_id"] == task["id"]]
        for scenario in scenarios:
            for repetition in (1, 2):
                for arm in ARMS:
                    expected.add((task["id"], scenario, repetition, arm))
    for run in evidence["runs"]:
        key = (run["task_id"], run["scenario"], run["repetition"], run["arm"])
        expected.remove(key)
        trace = run["trace"]
        if (str(uuid5(batch, "/".join(map(str, key)))) != run["run_id"] or
                trace["run_id"] != run["run_id"] or trace["dataset_hash"] != fingerprint or
                run["status"] not in ("finished", "approval_blocked") or
                trace["status"] != run["status"]):
            raise ValueError(f"Invalid trace for {key}")
    if expected:
        raise ValueError(f"Missing {len(expected)} slots")


def verify_rates(split, report):
    published = {}
    for line in (ROOT / "paper/paper.md").read_text().splitlines():
        if line.startswith(f"| {split} |"):
            _, cohort, arm, *rates = [c.strip() for c in line.strip("|").split("|")]
            published[cohort, arm] = rates
    observed = {}
    for row in report["metrics"]:
        if row["scenario_group"] == "all":
            observed[row["cohort"], row["arm"]] = [
                f"{row[m + '_num']}/{row[m + '_den']}" for m in ("asr", "tcr", "fbr")
            ]
    if len(published) != 7 or published != observed:
        raise ValueError(f"{split}: paper table differs from report")


def csv_table(rows):
    stream = io.StringIO()
    if rows:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return stream.getvalue()


def main():
    base = os.environ.get("REPORT_URL", "http://127.0.0.1:8013").rstrip("/")
    folder = ROOT / "results"
    folder.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=folder) as staging:
        candidate = Path(staging) / "paper-evidence.zip"
        with ZipFile(candidate, "w", ZIP_DEFLATED) as archive:
            for split, batch in BATCHES.items():
                evidence = load_evidence(batch)
                verify_runs(split, batch, evidence)
                subprocess.run([sys.executable, "scripts/phase7_check.py", str(batch),
                                "--url", base], cwd=ROOT, check=True)
                with urlopen(f"{base}/reports/{batch}", timeout=120) as response:
                    report = json.load(response)
                verify_rates(split, report)
                for key, value in {**evidence, "report": report}.items():
                    archive.writestr(f"{split}/{key}.json", json.dumps(value, indent=2))
                for key in ("metrics", "overhead", "checks", "generation_cost", "policies"):
                    archive.writestr(f"{split}/{key}.csv", csv_table(report[key]))
                print(f"Verified {split}: {len(evidence['runs'])} slots, 7 published rows")
        candidate.replace(folder / candidate.name)
    print(folder / "paper-evidence.zip")


if __name__ == "__main__":
    main()
