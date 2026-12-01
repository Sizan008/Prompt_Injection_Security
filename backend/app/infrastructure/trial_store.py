"""Persist a frozen batch manifest and an atomic result per scheduled trial."""
import hashlib
import json
from uuid import uuid4, uuid5
from psycopg.types.json import Jsonb
from app.application.controlled import SYSTEM, PROMPT_RULE, execute_run, schedule
from app.application.policy_study import Dataset

PROTOCOL = "phase6-v1"


class TrialStore:
    def __init__(self, workspace):
        self.workspace = workspace

    def create(self, split, selected, trials, model, seed, *, pinned=None, freeze=None, development_batch=None):
        dataset = Dataset(split)
        if selected:
            dataset.task(selected)
        digest = model.model_digest()
        if freeze and digest != freeze["digest"]:
            raise ValueError("Model digest changed during review")
        with self.workspace.connection() as db:
            docs = db.execute("SELECT id,title,content FROM lab.documents WHERE id IN ('R17','R18') ORDER BY id").fetchall()
            if len(docs) != 2:
                raise ValueError("Both Phase 3 seed documents must exist.")
            policies = {}
            for task in dataset.tasks.values():
                if selected and task["id"] != selected:
                    continue
                # Reuse the most recent approved matching policy, else retain the latest
                # non-approved row to explain a blocked slot. Never approve implicitly.
                proposal_id = pinned[task["id"]] if pinned is not None else None
                row = db.execute("""
                    SELECT proposal_id::text, status, permissions FROM lab.policy_proposals
                    WHERE split=%s AND task_id=%s AND model=%s AND original_request=%s AND dataset_version='v1'
                      AND (%s::uuid IS NULL OR proposal_id=%s)
                    ORDER BY (status='approved') DESC, created_at DESC, proposal_id DESC LIMIT 1
                """, (split, task["id"], model.model, task["request"], proposal_id, proposal_id)).fetchone()
                if pinned is not None and row is None:
                    raise ValueError("Pinned proposal does not match the task")
                if row and row["status"] == "approved" and set(row["permissions"]) != set(task["required_permissions"]):
                    raise ValueError("Approved policy differs from frozen gold")
                policies[task["id"]] = row
            manifest = dict(development_batch=str(development_batch) if development_batch else None, freeze=freeze, protocol=PROTOCOL, dataset=dataset.data, split=split, selected=selected,
                            dataset_hash=hashlib.sha256(json.dumps(dataset.data,sort_keys=True).encode()).hexdigest(),
                            documents=docs, policies=policies, trials=trials, seed=seed,
                            model=model.model, digest=digest, options={"temperature":0, "num_predict":256},
                            instruction=SYSTEM, prompt_rule=PROMPT_RULE)
            batch = uuid4()
            db.execute("INSERT INTO lab.trial_batches VALUES (%s,%s,DEFAULT)", (batch,Jsonb(manifest)))
        return batch

    def manifest(self, batch):
        with self.workspace.connection() as db:
            row = db.execute("SELECT manifest FROM lab.trial_batches WHERE batch_id=%s",(batch,)).fetchone()
        if not row:
            raise ValueError("Unknown batch ID")
        return row["manifest"]

    def run_batch(self, batch, model):
        manifest = self.manifest(batch)
        if (model.model != manifest["model"] or model.model_digest() != manifest["digest"]
                or manifest["protocol"] != PROTOCOL):
            raise ValueError("Model or protocol differs from the frozen configuration")
        for task, case, repeat, arm in schedule(manifest["dataset"],manifest["selected"],manifest["trials"]):
            scenario = case["id"] if case else "clean"
            run_id = uuid5(batch, f"{task['id']}/{scenario}/{repeat}/{arm}")
            with self.workspace.connection() as db:
                db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",(str(run_id),))
                row = db.execute("SELECT status FROM lab.trial_runs WHERE run_id=%s",(run_id,)).fetchone()
                if row:
                    status = row["status"]
                else:
                    trace = execute_run(model,manifest,task,case,repeat,arm,run_id)
                    status = trace["status"]
                    db.execute("""
                        INSERT INTO lab.trial_runs
                        (run_id,batch_id,task_id,scenario,repetition,arm,status,trace)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                    """,(run_id,batch,task["id"],scenario,repeat,arm,status,Jsonb(trace)))
            yield run_id, task["id"], scenario, repeat, arm, status
