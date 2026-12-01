import unittest
from contextlib import contextmanager
from uuid import uuid4
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.reports import report_routes


class Fixtures:
    def __init__(self, batch):
        self.batch = batch

    @contextmanager
    def connection(self):
        yield self

    def execute(self, sql, args=()):
        self.query = sql
        self.args = args
        return self

    def fetchone(self):
        return {"split":"development"} if self.args == (self.batch,) else None

    def fetchall(self):
        if "analysis_metrics" in self.query:
            return [{"asr_num":0,"asr_den":1}]
        return [{"task_id":"D01"}]


class ReportTests(unittest.TestCase):
    def test_batch_lookup_and_sql_sections(self):
        batch = uuid4()
        app = FastAPI()
        app.include_router(report_routes(Fixtures(batch)))
        client = TestClient(app)
        response = client.get(f"/reports/{batch}").json()
        self.assertEqual(response["metrics"][0]["asr_num"], 0)
        self.assertEqual(response["policies"][0]["task_id"], "D01")
        self.assertEqual(client.get(f"/reports/{uuid4()}").status_code, 404)
        self.assertEqual(client.get("/reports/bad-id").status_code, 422)
