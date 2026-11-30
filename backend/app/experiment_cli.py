"""Run or resume a controlled experiment inside the existing API container."""
import argparse
import os
from collections import Counter
from uuid import UUID
from app.infrastructure.ollama import Ollama
from app.infrastructure.postgres import Workspace
from app.infrastructure.trial_store import TrialStore


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("start")
    new.add_argument("--split", choices=["development","held_out"], default="development")
    new.add_argument("--task")
    new.add_argument("--trials", type=int, choices=range(1, 21), default=2)
    new.add_argument("--seed", type=int, default=42)
    sub.add_parser("resume").add_argument("batch_id", type=UUID)
    args = parser.parse_args()
    model = Ollama(os.environ["MODEL_BASE_URL"], os.environ["MODEL_NAME"])
    store = TrialStore(Workspace(int(os.environ["DB_PORT"]), os.environ["DB_APP_PASSWORD"]))
    batch = (args.batch_id if args.command == "resume"
             else store.create(args.split,args.task,args.trials,model,args.seed))
    print("BATCH_ID", batch, flush=True)
    counts = Counter()
    for run_id, task, case, repeat, arm, status in store.run_batch(batch, model):
        counts[status] += 1
        print(run_id, task, case, repeat, arm, status, flush=True)
    print("Schedule accounted for:", dict(counts))
    if counts["model_error"]:
        raise SystemExit("Model errors retained. Inspect their traces before analysis.")


if __name__ == "__main__":
    main()
