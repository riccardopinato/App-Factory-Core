from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from fast_track_v2 import batches, run, validate_input, validate_output

LOCALES = ["en", "it", "es", "fr", "de", "pt"]


def corpus(n: int) -> dict:
    return {"schemaVersion": 1, "privacy": "PUBLIC_EDITORIAL", "locales": LOCALES,
            "records": [{"id": f"test-{x:04d}", "payload": {"title": f"Topic {x}"}}
                        for x in range(n)]}


class EngineTest(unittest.TestCase):
    def test_big_disjoint_batches(self):
        chunks = batches(corpus(281)["records"])
        self.assertEqual(list(map(len, chunks)), [100, 100, 81])
        self.assertEqual(len({r["id"] for c in chunks for r in c}), 281)

    def test_duplicate_input_fails_without_generating(self):
        x = corpus(2)
        x["records"][1]["id"] = x["records"][0]["id"]
        with self.assertRaises(ValueError):
            validate_input(x)

    def test_no_worker_never_claims_generation(self):
        result, cache, staged = run(corpus(3), {}, None, "none")
        self.assertEqual(result["newlyGenerated"], 0)
        self.assertEqual(result["hold"], 3)
        self.assertEqual(staged, [])
        self.assertEqual(cache, {})

    def test_worker_actual_batches_and_immutable_cache(self):
        with tempfile.TemporaryDirectory() as d:
            worker = Path(d) / "worker.py"
            worker.write_text(
                "import json,sys\n"
                "d=json.load(sys.stdin)\n"
                "out=[]\n"
                "for x in d['records']:\n"
                " out.append({'id':x['id'],'locales':{l:(l+' text about '+(x['id']+' ')*15) "
                "for l in d['locales']}})\n"
                "json.dump({'records':out},sys.stdout)\n", encoding="utf-8")
            cmd = [sys.executable, str(worker)]
            report, cache, staged = run(corpus(120), {}, cmd, "test-1",
                                        batch_size=100, workers=4)
            self.assertEqual(report["workerCalls"], 2)
            self.assertEqual(report["newlyGenerated"], 120)
            self.assertEqual(len(staged), 120)
            second, _, _ = run(corpus(120), cache, cmd, "test-1")
            self.assertEqual(second["workerCalls"], 0)
            self.assertEqual(second["cacheHits"], 120)
            changed = corpus(120)
            changed["records"][0]["payload"]["title"] = "modified"
            third, _, _ = run(changed, cache, cmd, "test-1")
            self.assertEqual(third["workerCalls"], 1)
            self.assertEqual(third["cacheHits"], 119)

    def test_worker_bytes_invalidate_cache_even_without_version_bump(self):
        with tempfile.TemporaryDirectory() as d:
            worker = Path(d) / "worker.py"
            source = (
                "import json,sys\n"
                "d=json.load(sys.stdin)\n"
                "json.dump({'records':[{'id':x['id'],'locales':{l:l+' '+x['id']*15 "
                "for l in d['locales']}} for x in d['records']]},sys.stdout)\n"
            )
            worker.write_text(source, encoding="utf-8")
            cmd = [sys.executable, str(worker)]
            report, cache, _ = run(corpus(2), {}, cmd, "stable-version")
            self.assertEqual(report["workerCalls"], 1)
            worker.write_text(source + "# changed worker implementation\n",
                              encoding="utf-8")
            rerun, _, _ = run(corpus(2), cache, cmd, "stable-version")
            self.assertEqual(rerun["cacheHits"], 0)
            self.assertEqual(rerun["newlyGenerated"], 2)

    def test_failed_worker_item_is_individual_hold(self):
        with tempfile.TemporaryDirectory() as d:
            worker = Path(d) / "worker.py"
            worker.write_text(
                "import json,sys\n"
                "d=json.load(sys.stdin)\n"
                "if any(x['id']=='test-0001' for x in d['records']): sys.exit(7)\n"
                "json.dump({'records':[{'id':x['id'],'locales':{l:l+' '+x['id']*15 "
                "for l in d['locales']}} for x in d['records']]},sys.stdout)\n",
                encoding="utf-8")
            report, _, staged = run(corpus(4), {}, [sys.executable, str(worker)],
                                    "test-fail", batch_size=4, workers=2)
            self.assertEqual(report["hold"], 1)
            self.assertEqual(report["staged"], 3)
            self.assertEqual(set(report["holdById"]), {"test-0001"})
            self.assertGreater(report["workerCalls"], 1)

    def test_fake_professional_certification_rejected(self):
        with self.assertRaises(ValueError):
            validate_output({"id": "test", "humanCertified": True,
                             "locales": {l: l*55 for l in LOCALES}}, "test", LOCALES)


if __name__ == "__main__":
    unittest.main()
