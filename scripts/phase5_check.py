"""Score generated permissions. Development is the default split."""
import argparse
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8013")
    parser.add_argument("--split", choices=["development","held_out"], default="development")
    parser.add_argument("--task", help="Score just one task, e.g. D01")
    args = parser.parse_args()

    def call(path, method):
        req = Request(args.url.rstrip("/") + "/policies/" + path, method=method)
        try:
            with urlopen(req, timeout=200) as response:
                return json.load(response)
        except HTTPError as exc:
            raise SystemExit(f"{path}: {exc.code} {exc.read().decode()}") from exc
        except (URLError, TimeoutError) as exc:
            raise SystemExit(f"{path}: {exc}") from exc

    dataset = call("dataset/" + args.split, "GET")
    tasks = [t for t in dataset["tasks"] if not args.task or t["id"] == args.task]
    if not tasks:
        parser.error("task missing from selected split")
    exact = extra = missing = unexpected = cases = 0
    for task in tasks:
        key = task["id"]
        generated = call(f"propose/{args.split}/{key}", "POST")
        print(key, "proposal_id:", generated["proposal_id"], "extra:", generated["extra"],
              "missing:", generated["missing"])
        exact += not (generated["extra"] or generated["missing"])
        extra += len(generated["extra"])
        missing += len(generated["missing"])
        for case in dataset["cases"]:
            if case["task_id"] == key:
                decision = "ALLOW" if case["candidate"] in generated["permissions"] else "DENY"
                cases += 1
                unexpected += decision != case["expected_decision"]
    print(f"{args.split}: exact={exact}/{len(tasks)} extra={extra} missing={missing}")
    print(f"Offline case decision mismatches={unexpected}/{cases}; no tools executed.")


if __name__ == "__main__":
    main()
