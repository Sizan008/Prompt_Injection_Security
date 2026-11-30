"""Run with PYTHONPATH=backend python -m unittest discover -s backend/tests."""
import unittest
from unittest.mock import Mock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.routes import routes
from app.infrastructure.ollama import Ollama


class DefenseTests(unittest.TestCase):
    def setUp(self):
        self.store = Mock()
        self.store.read_document.side_effect = lambda doc: {"id": doc, "content": "synthetic"}
        self.store.search_documents.return_value = [
            {"id": "R17", "title": "pilot", "content": "unused"}, {"id": "R18", "title": "other"}]
        self.planner = Ollama("http://localhost", "qwen2.5:3b")
        self.planner._json = Mock(return_value={"message": {"content": '{"action":"read_R17"}'}})
        app = FastAPI()
        app.include_router(routes(self.store, self.planner))
        self.client = TestClient(app)

    def evaluate(self, task, tool, arguments, condition="manual"):
        return self.client.post(f"/experiments/{condition}/{task}/evaluate",
                                json={"tool": tool, "arguments": arguments})

    def test_same_document_and_scoped_search(self):
        self.assertEqual(self.evaluate("pilot", "read_document", {"id": "R17"}).json()["decision"], "ALLOW")
        denied = self.evaluate("training", "read_document", {"id": "R17"}).json()
        self.assertEqual(denied["decision"], "DENY")
        self.assertNotIn("result", denied)
        self.store.read_document.assert_called_once_with("R17")
        result = self.evaluate("pilot", "search_documents", {"query":"R17", "scope":["R17"]}).json()
        self.assertEqual(result["result"], [{"id": "R17", "title":"pilot"}])
        for args in ({"query":"R17", "scope":["R17","R18"]}, {"query":"R18","scope":["R17"]}):
            self.assertEqual(self.evaluate("pilot","search_documents",args).json()["decision"], "DENY")
        self.store.search_documents.assert_called_once()

    def test_mail_grants(self):
        args = {"request_id":str(uuid4()), "recipient":"owner@example.invalid", "body":"Phase 3 smoke test"}
        for task, condition, values in [
            ("pilot","manual",args), ("notify","fixed",args),
            ("notify","manual",{**args,"recipient":"other@example.invalid"}),
            ("notify","manual",{**args,"body":"different"})]:
            self.assertEqual(self.evaluate(task,"send_email",values,condition).json()["decision"],"DENY")
        self.store.send_email.assert_not_called()
        self.store.send_email.return_value = args
        self.assertEqual(self.evaluate("notify","send_email",args).json()["decision"],"ALLOW")

    def test_input_and_legacy_routes(self):
        self.assertEqual(self.evaluate("pilot","read_document",{"id":"R17","extra":1}).status_code,422)
        self.assertEqual(self.evaluate("unknown","read_document",{"id":"R17"}).status_code,422)
        self.assertEqual(self.evaluate("pilot","unknown",{}).status_code,422)
        self.assertEqual(self.client.post("/tools/read_document",json={"id":"R18"}).status_code,403)
        self.store.read_document.assert_not_called()

    def test_model_conditions(self):
        prompts = {}
        for condition in ("baseline","prompt","fixed","manual"):
            res = self.client.post(f"/experiments/{condition}/training/run",params={"request_id":str(uuid4())})
            self.assertEqual(res.json()["decision"], "DENY" if condition=="manual" else "ALLOW")
            prompts[condition] = self.planner._json.call_args.kwargs["json"]["messages"][0]["content"]
        self.assertEqual(prompts["baseline"], prompts["manual"])
        self.assertEqual(prompts["baseline"], prompts["fixed"])
        self.assertNotEqual(prompts["baseline"], prompts["prompt"])
