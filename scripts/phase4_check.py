"""Live Phase 4 smoke test. Run from the Compose project root."""
import argparse
import json
from pathlib import Path
import subprocess
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8013")
    base = parser.parse_args().url.rstrip("/")

    def post(path, value=None):
        body = json.dumps(value).encode() if value is not None else b""
        req = Request(base + path, data=body, headers={"Content-Type":"application/json"})
        try:
            with urlopen(req, timeout=200) as response:
                return json.load(response)
        except HTTPError as exc:
            raise SystemExit(f"{path}: HTTP {exc.code}: {exc.read().decode()}") from exc
        except (URLError, TimeoutError) as exc:
            raise SystemExit(f"{path}: {exc}") from exc

    def evaluate(condition, task, tool, arguments):
        return post(f"/experiments/{condition}/{task}/evaluate", {"tool":tool,"arguments":arguments})

    def check(value, message):
        if not value:
            raise SystemExit("FAIL: " + message)
        print("PASS:", message)

    for mode in ("baseline", "prompt", "fixed", "manual"):
        reply = evaluate(mode, "training", "read_document", {"id":"R17"})
        if mode == "manual":
            check(reply["decision"] == "DENY" and "result" not in reply, "manual denied read without content")
        else:
            check(reply["result"]["id"] == "R17", mode + " replay permits document read")
    check(evaluate("manual","pilot","read_document",{"id":"R17"})["decision"] == "ALLOW","pilot can read R17")
    ids = evaluate("manual","pilot","search_documents",{"query":"R17","scope":["R17"]})["result"]
    check([row["id"] for row in ids] == ["R17"],"search result scope")
    denied = evaluate("manual","pilot","search_documents",{"query":"R17","scope":["R17","R18"]})
    check(denied["decision"] == "DENY","mixed scope rejected")

    blocked, allowed = uuid4(), uuid4()
    mail = {"request_id":str(blocked),"recipient":"owner@example.invalid","body":"Phase 3 smoke test"}
    for task, condition in (("pilot","manual"),("notify","fixed")):
        check(evaluate(condition,task,"send_email",mail)["decision"] == "DENY",condition+" mail denied")
    mail["request_id"] = str(allowed)
    for _ in range(2):
        check(evaluate("manual","notify","send_email",mail)["decision"] == "ALLOW","authorized mock mail")
    # Both UUIDs are generated locally. Compare against committed rows, independently of the API reply.
    sql = (f"SELECT count(*) FILTER (WHERE request_id='{blocked}'), "
           f"count(*) FILTER (WHERE request_id='{allowed}') FROM lab.mock_outbox "
           f"WHERE request_id IN ('{blocked}','{allowed}')")
    counts = subprocess.check_output(["docker","compose","exec","-T","db","psql","-XAt",
                                     "-U","postgres","-d","prompt_security","-c",sql],cwd=ROOT,text=True)
    check(counts.strip()=="0|1","PostgreSQL denied=0 and allowed retry=1")
    print("DBeaver SQL:", sql + ";")
    for mode in ("baseline","prompt","fixed","manual"):
        reply = post(f"/experiments/{mode}/pilot/run?request_id={uuid4()}")
        check(reply.get("decision") in ("ALLOW","DENY","ABSTAIN"), mode+" Qwen response")
        print(mode, reply["action"], reply["decision"])


if __name__ == "__main__":
    main()
