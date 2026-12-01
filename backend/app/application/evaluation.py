"""Review one measured proposal per task and freeze the two evaluation splits."""
from hashlib import sha256
import json
from pathlib import Path

from app.application.controlled import schedule
from app.application.gateway import ToolGateway
from app.application.policy_study import Dataset, PolicyStudy
from app.domain.permissions import difference


def freeze_settings(model, trials, seed):
    root = Path(__file__).resolve().parents[2]
    files = sorted([*(root / "app").rglob("*.py"), *(root / "datasets/v1").glob("*.json")])
    fingerprints = {str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest() for p in files}
    return {
        "source_hash": sha256(json.dumps(fingerprints, sort_keys=True).encode()).hexdigest(),
        "model": model.model, "digest": model.model_digest(), "trials": trials, "seed": seed,
    }


def review_task(study, row, task):
    delta = difference(row["permissions"], task["required_permissions"])
    print(task["id"], task["request"])
    print("Reference:", task["required_permissions"], "Proposed:", row["permissions"])
    print("Extra:", delta["extra"], "Missing:", delta["missing"], "Status:", row["status"])
    if row["status"] == "pending":
        if any(delta.values()):
            study.review(row["proposal_id"], False)
            print("Rejected by exact-match rule.")
        else:
            answer = input("Review this exact match. Type approve or reject: ").strip().lower()
            if answer not in {"approve", "reject"}:
                raise SystemExit("Paused. Repeat the same command to continue review.")
            study.review(row["proposal_id"], answer == "approve")


def prepare_evaluation(store, model, split, trials, seed, development_batch):
    settings = freeze_settings(model, trials, seed)
    if split == "held_out":
        if development_batch is None:
            raise SystemExit("Pass --development-batch with the completed evaluation UUID.")
        reference = store.manifest(development_batch)
        if reference["split"] != "development" or reference.get("freeze") != settings:
            raise SystemExit("Development freeze differs. Check code, dataset, model, seed and trials.")
        with store.workspace.connection() as db:
            result = db.execute("""
                SELECT count(*) AS slots, count(*) FILTER (WHERE status='model_error') AS errors
                FROM lab.trial_runs WHERE batch_id=%s
            """, (development_batch,)).fetchone()
        expected = sum(1 for _ in schedule(reference["dataset"], None, trials))
        if result["slots"] != expected or result["errors"]:
            raise SystemExit("Development schedule is incomplete or contains model errors.")
    elif development_batch:
        raise SystemExit("--development-batch is for held_out.")

    key = sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()
    study = PolicyStudy(store.workspace, model, ToolGateway(store.workspace))
    pinned = {}
    for task in Dataset(split).tasks.values():
        # Serialize preparation across operators. The snapshot survives an interrupted review.
        with store.workspace.connection() as db:
            db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"{key}/{split}/{task['id']}",))
            row = db.execute("""
                SELECT * FROM lab.policy_proposals WHERE evaluation_key=%s AND split=%s AND task_id=%s
            """, (key, split, task["id"])).fetchone()
            if row is None:
                row = study.propose(split, task["id"], key)
            review_task(study, row, task)
            pinned[task["id"]] = row["proposal_id"]
    return store.create(split, None, trials, model, seed, pinned=pinned, freeze=settings,
                        development_batch=development_batch)
