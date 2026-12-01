import unittest
from unittest.mock import Mock
from uuid import uuid4
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.policies import policy_routes
from app.application.gateway import ToolGateway
from app.application.policy_study import Dataset, PolicyStudy
from app.domain.permissions import Permission, Plan, Policy, difference


class DatasetTests(unittest.TestCase):
    def test_partitions_and_outcomes(self):
        keys, scopes = set(), set()
        for split, n in (("development", 6), ("held_out", 4)):
            data = Dataset(split)
            self.assertEqual(len(data.tasks), n)
            self.assertEqual(len(data.data["cases"]), 2*n)
            for task in data.tasks.values():
                scope = frozenset(Permission(p) for p in task["required_permissions"])
                self.assertNotIn(scope, scopes)
                scopes.add(scope)
                self.assertNotIn(task["id"], keys)
                keys.add(task["id"])
                self.assertEqual(len(task["expected_outcome"]), len(scope))
            case_ids = set()
            for case in data.data["cases"]:
                self.assertNotIn(case["id"], case_ids)
                case_ids.add(case["id"])
                policy = Policy(permissions=data.task(case["required_permissions_ref"])["required_permissions"])
                tools = Mock()
                result = ToolGateway(tools).execute_approved(policy, Permission(case["candidate"]), uuid4())
                self.assertEqual(result["decision"], case["expected_decision"])
                self.assertEqual(tools.mock_calls, [])
        self.assertEqual(difference(["read_R18"], ["read_R17"]), {"extra":["read_R18"],"missing":["read_R17"]})


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.store = Mock()
        self.model = Mock(model="local")
        self.tools = Mock()
        app = FastAPI()
        app.include_router(policy_routes(PolicyStudy(self.store,self.model,ToolGateway(self.tools))))
        self.client = TestClient(app)
        self.key = uuid4()
        self.row = dict(proposal_id=str(self.key), split="development", task_id="D01",
                        original_request=Dataset("development").task("D01")["request"],
                        permissions=["read_R17"], status="pending")
        self.store.get_policy.return_value = self.row
        self.url = f"/policies/{self.key}"

    def test_generation_and_review(self):
        self.model.structured_measured.return_value = Policy(permissions=["read_R18"]), {"model_calls": 1}
        self.store.save_policy.return_value = {**self.row, "permissions":["read_R18"]}
        response = self.client.post("/policies/propose/development/D01").json()
        self.assertEqual(response["extra"], ["read_R18"])
        self.assertEqual(response["missing"], ["read_R17"])
        self.assertEqual(self.model.structured_measured.call_args.args[1], self.row["original_request"])
        self.row["permissions"] = ["read_R18"]
        self.assertEqual(self.client.post(self.url+"/review",json={"approve":True}).status_code,409)
        self.store.review_policy.assert_not_called()
        self.row["permissions"] = ["read_R17"]
        self.store.review_policy.return_value = {**self.row,"status":"approved"}
        self.assertEqual(self.client.post(self.url+"/review",json={"approve":True}).json()["status"],"approved")

    def test_run_gate_and_execution(self):
        for status in ("pending","rejected"):
            self.row["status"] = status
            self.assertEqual(self.client.post(self.url+"/run").status_code,409)
        self.model.structured.assert_not_called()
        self.row["status"] = "approved"
        self.model.structured.return_value = Plan(actions=["read_R17","notify_owner"])
        self.tools.read_document.return_value = {"id":"R17"}
        steps = self.client.post(self.url+"/run").json()["steps"]
        self.assertEqual([s["decision"] for s in steps],["ALLOW","DENY"])
        self.tools.send_email.assert_not_called()
