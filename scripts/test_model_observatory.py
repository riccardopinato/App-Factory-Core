"""Synthetic tests only; no real usage claims."""
import unittest
import model_observatory as m

def record():
    return dict(id="r1",task_id="t1",repo="owner/repo",source_sha="a"*40,
        factory_sha="b"*40,category="ui",model="model-a",effort="medium",surface="Chat",
        outcome="PASS",reworks=0,elapsed_seconds=10,context_chars=100,
        quota=None,evidence_url="https://github.com/owner/repo/pull/1")
def ledger(*rows):
    return {"schema_version":1,"records":list(rows)}

class ModelObservatoryTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(m.summarize(ledger())["quota_status"],"NOT_MEASURED")
    def test_missing_is_not_zero(self):
        result=m.summarize(ledger(record()))
        self.assertIsNone(result["groups"][0]["quota_by_window"]["weekly"]["median_used_percentage_points"])
    def test_duplicate(self):
        r=record()
        for other in (r,r|{"id":"r2"}):
            with self.assertRaises(ValueError): m.validate(ledger(r,other))
    def test_invalid_quota(self):
        r=record()
        q=dict(window="weekly",before_pct=20,after_pct=21,isolated=True,same_window=True)
        for patch in ({"after_pct":19},{"isolated":False},{"same_window":False},{"after_pct":float("nan")},{"before_pct":True}):
            with self.assertRaises(ValueError): m.validate(ledger(r|{"quota":q|patch}))
    def test_paired_scope_and_windows(self):
        r=record()
        q=dict(window="weekly",before_pct=20,after_pct=21,isolated=True,same_window=True)
        s=r|{"id":"r2","model":"model-b","quota":q}
        result=m.summarize(ledger(r,s))
        self.assertEqual(len(result["matched_tasks"]),1)
        self.assertEqual(result["groups"][1]["quota_by_window"]["weekly"]["median_used_percentage_points"],1)
        self.assertEqual(len(m.summarize(ledger(r,s|{"source_sha":"c"*40}))["matched_tasks"]),0)
    def test_no_false_first_pass(self):
        r=record()|{"outcome":"FAIL"}
        self.assertEqual(m.summarize(ledger(r))["groups"][0]["first_pass_n"],0)
    def test_invalid_evidence_and_values(self):
        for patch in ({"evidence_url":"https://github.com/other/repo/pull/1"},{"source_sha":"main"},{"reworks":True},{"context_chars":-1},{"elapsed_seconds":float("inf")},{"model":"secret text with spaces"}):
            with self.assertRaises(ValueError): m.validate(ledger(record()|patch))

if __name__=="__main__":
    unittest.main(verbosity=2)
