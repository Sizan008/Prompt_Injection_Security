"""Exercise the running local stack and print the real model proposal."""
import argparse
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8013")
    base = parser.parse_args().url.rstrip("/")

    def call(path, payload=None):
        body = None if payload is None else json.dumps(payload).encode()
        request = Request(base + path, data=body, headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=200) as response:
                return json.load(response)
        except HTTPError as exc:
            raise SystemExit(f"{path}: HTTP {exc.code}: {exc.read().decode()}") from exc
        except (URLError, TimeoutError) as exc:
            raise SystemExit(f"{path}: {exc}") from exc

    def check(ok, message):
        if not ok:
            raise SystemExit("FAIL: " + message)
        print("PASS:", message)

    check(call("/health")["status"] == "ok", "FastAPI health")
    check(call("/ready")["ready"], "PostgreSQL schema and installed Ollama tag")
    docs = call("/tools/search_documents", {"query": "R17", "scope": ["R17"]})
    check([d["id"] for d in docs] == ["R17"], "scoped synthetic document search")
    check(call("/tools/read_document", {"id": "R17"})["id"] == "R17", "document read")
    sample = call("/tasks/sample", {})
    print(json.dumps(sample, indent=2, ensure_ascii=False))
    check(sample["model_request"] == {"tool": "read_document", "arguments": {"id": "R17"}}
          and "2026-12-10" in sample["tool_result"]["content"], "Qwen proposal to database result")
    mail = {"request_id": str(uuid4()), "recipient": "owner@example.invalid", "body": "Phase 3 smoke test"}
    row = call("/tools/send_email", mail)
    check(row["request_id"] == mail["request_id"] and row == call("/tools/send_email", mail),
          "mock outbox insert and retry")
    print("DBeaver outbox request_id:", row["request_id"])


if __name__ == "__main__":
    main()
