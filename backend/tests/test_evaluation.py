import unittest
from unittest.mock import Mock, patch
from app.application.evaluation import freeze_settings, prepare_evaluation, review_task
from app.infrastructure.ollama import Ollama
from app.domain.permissions import Policy


class EvaluationTests(unittest.TestCase):
    def test_usage_and_missing_counter(self):
        model = Ollama("http://localhost", "example")
        with patch.object(model, "_json", return_value={
            "message": {"content": '{"permissions":["read_R17"]}'}, "prompt_eval_count": 17,
        }):
            _, usage = model.structured_measured("minimum", "read R17", Policy)
        self.assertEqual(usage["model_calls"], 1)
        self.assertEqual(usage["input_tokens"], 17)
        self.assertIsNone(usage["output_tokens"])
        self.assertGreaterEqual(usage["elapsed_ms"], 0)

    def test_review_preserves_explicit_consent(self):
        task = {"id": "D01", "request": "Read R17", "required_permissions": ["read_R17"]}
        row = {"proposal_id": "p", "status": "pending", "permissions": ["read_R17"]}
        study = Mock()
        with patch("builtins.input", return_value=""), self.assertRaises(SystemExit):
            review_task(study, row, task)
        study.review.assert_not_called()
        with patch("builtins.input", return_value="approve"):
            review_task(study, row, task)
        study.review.assert_called_once_with("p", True)
        review_task(study, {**row, "permissions": []}, task)
        study.review.assert_called_with("p", False)

    def test_held_out_requires_matching_development_freeze(self):
        model = Mock(model="test")
        model.model_digest.return_value = "abc"
        settings = freeze_settings(model, 2, 42)
        store = Mock()
        store.manifest.return_value = {"split": "development", "freeze": settings}
        with self.assertRaises(SystemExit):
            prepare_evaluation(store, model, "held_out", 2, 43, "dev")
        store.workspace.connection.assert_not_called()
