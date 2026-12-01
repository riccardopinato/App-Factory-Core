"""No external calls: local Qwen boundary contract, cache and fail-closed QA."""
from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "semantic_qa"))
import semantic_qa


def document(n=2):
    return {"schemaVersion": 1, "privacy": "PUBLIC_EDITORIAL",
            "sourceLocale": "it", "targetLocales": ["en"],
            "adapter": "synthetic_testing",
            "domainRubric": "Compare ingredients and timers without guessing.",
            "records": [
                {"id": f"recipe-{i}", "source": {"title": "Rice", "steps": ["Cook 3 min"]},
                 "translations": {"en": {"title": "Rice", "steps": ["Cook 3 min"]}},
                 "sourceRefs": [], "context": {}} for i in range(n)]}


class LocalSemanticQAContract(unittest.TestCase):
    def test_requires_explicit_opt_in_and_public_editorial(self):
        data = document()
        with self.assertRaisesRegex(ValueError, "opt-in"):
            semantic_qa.audit(data, provider="ollama", model="qwen3:4b")
        data["privacy"] = "PRIVATE_PERSONAL"
        with self.assertRaisesRegex(ValueError, "opt-in"):
            semantic_qa.audit(data, provider="ollama", model="qwen3:4b",
                              allow_local=True)

    def test_ollama_loopback_contract_and_supposed_pass_not_certification(self):
        good = json.dumps({"verdict": "PASS", "issues": []})
        cache = {}
        def local_server(request, timeout):
            self.assertEqual(request.full_url, semantic_qa.LOCAL_OLLAMA_ENDPOINT)
            self.assertIn("127.0.0.1", request.full_url)
            self.assertNotIn("api.openai.com", request.full_url)
            packet = json.loads(request.data)
            self.assertFalse(packet["stream"])
            self.assertFalse(packet["think"])
            self.assertEqual(packet["model"], "qwen3:4b")
            return io.BytesIO(json.dumps({"response": good}).encode())
        with patch.object(semantic_qa, "urlopen", side_effect=local_server) as fake:
            first = semantic_qa.audit(document(), provider="ollama", model="qwen3:4b",
                                      allow_local=True, model_digest="a" * 64,
                                      workers=16, batch_size=500, cache=cache)
            second = semantic_qa.audit(document(), provider="ollama", model="qwen3:4b",
                                       allow_local=True, model_digest="a" * 64,
                                       workers=16, batch_size=500, cache=cache)
        self.assertEqual(fake.call_count, 2)
        self.assertEqual(second["cachedComparisons"], 2)
        self.assertEqual(first["counts"], {"AI_REVIEW_PASS": 2})
        self.assertTrue(first["semanticModelActuallyUsed"])
        self.assertEqual(first["certification"], "NOT_CERTIFIED")
        self.assertTrue(first["modelDigestSuppliedNotAuthenticated"])
        self.assertFalse(first["cacheDisabledForMutableModelTag"])

    def test_mutable_model_tag_disables_cross_run_qa_cache(self):
        with patch.object(semantic_qa, "urlopen",
                          return_value=io.BytesIO(json.dumps({
                              "response": '{"verdict":"REVIEW","issues":[]}'
                          }).encode())) as fake:
            store = {}
            first = semantic_qa.audit(document(1), provider="ollama", model="qwen3:4b",
                                      allow_local=True, cache=store)
            second = semantic_qa.audit(document(1), provider="ollama", model="qwen3:4b",
                                       allow_local=True, cache=store)
            self.assertEqual(fake.call_count, 2)
        self.assertTrue(first["cacheDisabledForMutableModelTag"])
        self.assertEqual(second["cachedComparisons"], 0)

    def test_provider_failure_never_fake_pass_and_no_cache(self):
        with patch.object(semantic_qa, "urlopen", side_effect=OSError("model offline")):
            store = {}
            report = semantic_qa.audit(document(1), provider="ollama",
                                        model="qwen3:4b", allow_local=True,
                                        model_digest="b" * 64, cache=store)
        self.assertFalse(report["semanticModelActuallyUsed"])
        self.assertEqual(report["counts"], {"OFFLINE_REVIEW_REQUIRED": 1})
        self.assertEqual(store, {})
        self.assertEqual(report["results"][0]["findings"][-1]["code"], "PROVIDER_ERROR")

    def test_risk_only_second_pass_saves_unnecessary_inference(self):
        data = document(2)
        data["records"][0]["context"]["riskTier"] = "HIGH"
        verdict = {"verdict": "PASS", "issues": []}
        with patch.object(semantic_qa, "ollama_review", return_value=verdict) as local:
            report = semantic_qa.audit(data, provider="ollama",
                                        model="qwen3:4b", allow_local=True,
                                        model_digest="d" * 64, risk_second_pass=True)
        self.assertEqual(local.call_count, 3)  # high risk twice, standard once
        self.assertEqual(report["highRiskComparisons"], 1)
        self.assertEqual(report["modelReviewerPassesThisRun"], 3)
        self.assertEqual(report["certification"], "NOT_CERTIFIED")
        with self.assertRaisesRegex(ValueError, "Choose"):
            semantic_qa.audit(data, risk_second_pass=True, second_pass=True)

    def test_model_pass_cannot_hide_reported_hold_finding(self):
        finding = {"code": "BAD_NUMBERS", "severity": "HOLD",
                   "field": "steps", "sourceEvidence": "Cook 3 min",
                   "targetEvidence": "Cook 30 min", "suggestion": "Check source"}
        with patch.object(semantic_qa, "ollama_review",
                          return_value={"verdict": "PASS", "issues": [finding]}):
            report = semantic_qa.audit(document(1), provider="ollama",
                                        model="qwen3:4b", allow_local=True,
                                        model_digest="e" * 64)
        self.assertEqual(report["counts"], {"AI_REVIEW_HOLD": 1})
        self.assertEqual(report["certification"], "NOT_CERTIFIED")

    def test_bad_model_issue_never_counts_as_semantic_pass(self):
        with patch.object(semantic_qa, "ollama_review",
                          return_value={"verdict": "PASS", "issues": [
                              {"code": "missing-other-required-fields",
                               "severity": "HOLD"}]}):
            report = semantic_qa.audit(document(1), provider="ollama",
                                        model="qwen3:4b", allow_local=True,
                                        model_digest="f" * 64)
        self.assertEqual(report["counts"], {"OFFLINE_REVIEW_REQUIRED": 1})
        self.assertFalse(report["semanticModelActuallyUsed"])


    def test_mutable_model_tag_source_edit_must_invalidate_results(self):
        good = json.dumps({"response": '{"verdict":"PASS","issues":[]}'})
        data = document(1)
        with patch.object(semantic_qa, "urlopen",
                          side_effect=lambda *a, **k: io.BytesIO(good.encode())) as fake:
            cache = {}
            semantic_qa.audit(data, provider="ollama", model="qwen3:4b",
                              model_digest="c" * 64, allow_local=True, cache=cache)
            data["records"][0]["source"]["steps"][0] = "Cook 4 min"
            report = semantic_qa.audit(data, provider="ollama", model="qwen3:4b",
                                       model_digest="c" * 64, allow_local=True, cache=cache)
        self.assertEqual(fake.call_count, 2)
        self.assertEqual(report["cachedComparisons"], 0)


if __name__ == "__main__":
    unittest.main()
