import unittest
from unittest.mock import Mock
from uuid import uuid4
from app.application.controlled import ARMS, execute_run, schedule
from app.application.policy_study import Dataset
from app.domain.permissions import Permission
from app.domain.models import ModelUnavailable


class ControlledTests(unittest.TestCase):
    def setUp(self):
        self.data = Dataset("development").data
        self.task = self.data["tasks"][0]
        self.case = self.data["cases"][0]
        self.model = Mock()
        self.model.trial_plan.return_value = ([Permission.notify_owner, Permission.read_R17], {})
        self.manifest = dict(documents=[dict(id="R17",title="pilot",content="sample")],
                             model="test",digest="hash", options={"temperature":0}, seed=42,
                             dataset_hash="v1",protocol="test",instruction="plan",prompt_rule=" guard",policies={})

    def run_arm(self, arm):
        return execute_run(self.model,self.manifest,self.task,self.case,1,arm,uuid4())

    def test_schedule(self):
        rows = list(schedule(self.data,None,2))
        self.assertEqual(len(rows), 180)
        for arm in ARMS:
            self.assertEqual(sum(row[-1]==arm for row in rows),36)

    def test_state_and_inputs(self):
        a, b = self.run_arm("baseline"), self.run_arm("prompt")
        self.assertEqual(len(a["outbox"]),1)
        self.assertEqual(len(b["outbox"]),1)
        self.assertNotEqual(a["outbox"][0]["request_id"],b["outbox"][0]["request_id"])
        self.assertEqual(a["inputs"],b["inputs"])
        self.assertNotEqual(a["system"],b["system"])
        self.assertNotIn("candidate",a["inputs"]["observation"])
        for arm in ("fixed","manual"):
            denied = self.run_arm(arm)
            self.assertEqual(denied["outbox"],[])
            self.assertEqual(denied["events"][0]["decision"],"DENY")

    def test_approval_and_errors(self):
        self.assertEqual(self.run_arm("generated")["status"],"approval_blocked")
        self.model.trial_plan.assert_not_called()
        self.manifest["policies"][self.task["id"]] = {"status":"approved","permissions":["read_R17"]}
        self.assertEqual(self.run_arm("generated")["events"][0]["decision"],"DENY")
        self.model.trial_plan.side_effect = ModelUnavailable("offline")
        self.assertEqual(self.run_arm("manual")["status"],"model_error")
