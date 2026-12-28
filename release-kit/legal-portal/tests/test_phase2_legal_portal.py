"""Phase 2 contract tests. All review packets are synthetic and temporary."""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

PORTAL = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phase2_build", PORTAL / "phase2" / "build.py")
phase2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phase2)


class Phase2ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.phase1 = phase2.read_json(PORTAL / "catalog.json")
        cls.real_drafts = phase2.read_json(PORTAL / "phase2" / "draft_policies.json")

    def setUp(self):
        # Candidate pins are real identifiers but the text, operator, dates
        # and approval references below are synthetic test values only.
        self.payload = copy.deepcopy(self.real_drafts)
        for draft in self.payload["apps"]:
            draft["legal_operator"] = "Synthetic Test Operator"
            draft["privacy_contact"] = "synthetic@example.org"
            draft["open_gates"] = ["Verify synthetic evidence", "Public hosting not yet approved"]
            draft["policy"] = {
                lang: {
                    "title": f"Test policy {lang}",
                    "sections": [
                        {"heading": "Test 1", "paragraphs": ["<script>alert(1)</script> & text"]},
                        {"heading": "Test 2", "paragraphs": ["Local-only test."]},
                        {"heading": "Test 3", "paragraphs": ["No real legal approval."]},
                    ],
                } for lang in phase2.LOCALES
            }
        self.drafts = phase2.validate_drafts(self.payload, self.phase1)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.outside = Path(self.temp.name)

    def packet(self, slugs=None):
        records = []
        for slug in slugs or self.drafts:
            draft = self.drafts[slug]
            review = {
                "slug": slug,
                "state": phase2.REVIEW_STATE,
                "draft_sha256": phase2.canonical_sha256(draft),
                "policy_sha256": phase2.canonical_sha256(draft["policy"]),
                "source_sha": draft["source_sha"],
                "apk_sha256": draft["apk_sha256"],
                "aab_sha256": draft["aab_sha256"],
                "legal_operator": draft["legal_operator"],
                "privacy_contact": draft["privacy_contact"],
                "effective_date": "2027-01-01",
                "review_reference": "https://example.org/review/1#test",
                "publication_url": f"https://example.org/privacy/{slug}.html",
                "gate_reviews": [
                    {"gate": gate, "disposition": "OPEN_PUBLICATION_BLOCKER",
                     "review_reference": "https://example.org/review/1#test"}
                    for gate in draft["open_gates"]
                ],
            }
            records.append(self.seal(review))
        return {"schema_version": 2, "state": phase2.REVIEW_STATE, "records": records}

    @staticmethod
    def seal(review):
        review["approval_sha256"] = phase2.canonical_sha256(
            {key: value for key, value in review.items() if key != "approval_sha256"})
        return review

    def rejected_draft(self, update):
        payload = copy.deepcopy(self.payload)
        update(payload)
        with self.assertRaises(phase2.Invalid):
            phase2.validate_drafts(payload, self.phase1)

    def rejected_record(self, update, seal=True):
        packet = self.packet(["rotate-180"])
        update(packet["records"][0])
        if seal:
            self.seal(packet["records"][0])
        with self.assertRaises(phase2.Invalid):
            phase2.validate_approvals(packet, self.drafts)

    def test_real_drafts_conform_and_remain_unapproved(self):
        records = phase2.validate_drafts(self.real_drafts, self.phase1)
        self.assertEqual(set(records), set(phase2.CANDIDATES))
        for record in records.values():
            self.assertTrue(record["open_gates"])
            self.assertIsNone(record["effective_date"])
            self.assertIsNone(record["review_reference"])
            self.assertIsNone(record["publication_url"])
        with self.assertRaises(phase2.Invalid):
            phase2.validate_approvals(self.real_drafts, records)

    def test_phase1_contract_required(self):
        bad = copy.deepcopy(self.phase1)
        bad["release_status"] = "PUBLISHED"
        with self.assertRaises(phase2.Invalid):
            phase2.validate_drafts(self.payload, bad)

    def test_draft_state_must_not_change(self):
        self.rejected_draft(lambda p: p.update(state=phase2.REVIEW_STATE))

    def test_unknown_or_duplicate_drafts(self):
        for slug in ("../escape", "send-to-pc", self.payload["apps"][1]["slug"]):
            with self.subTest(slug=slug):
                self.rejected_draft(lambda p: p["apps"][0].update(slug=slug))

    def test_missing_draft_slot(self):
        self.rejected_draft(lambda p: p["apps"].pop())

    def test_wrong_candidate_source_or_artifact(self):
        for field in ("source_sha", "apk_sha256", "aab_sha256", "candidate_evidence_url", "package_id", "signing_scope"):
            with self.subTest(field=field):
                self.rejected_draft(lambda p: p["apps"][0].update({field: "wrong"}))

    def test_draft_no_invented_approval_date_or_url(self):
        for field in ("effective_date", "review_reference", "publication_url"):
            with self.subTest(field=field):
                self.rejected_draft(lambda p: p["apps"][0].update({field: "not null"}))

    def test_policy_both_locales_and_nonblank_sections(self):
        self.rejected_draft(lambda p: p["apps"][0]["policy"].pop("en"))
        self.rejected_draft(lambda p: p["apps"][0]["policy"]["it"]["sections"][0].update(paragraphs=[""]))
        self.rejected_draft(lambda p: p["apps"][0]["policy"]["it"]["sections"][1].update(heading="Test 1"))

    def test_json_duplicate_nonfinite_and_oversize_rejected(self):
        path = self.outside / "bad.json"
        for content in ('{"duplicate": 1, "duplicate": 2}', '{"x": NaN}', " " * (phase2.MAX_BYTES + 1)):
            path.write_text(content, encoding="utf-8")
            with self.assertRaises(phase2.Invalid):
                phase2.read_json(path)

    def test_single_app_selection_only(self):
        approved = phase2.validate_approvals(self.packet(["rotate-180"]), self.drafts)
        self.assertEqual([draft["slug"] for draft, _ in approved], ["rotate-180"])
        files = phase2.make_files(approved)
        self.assertEqual(set(files), {"rotate-180.html", "index.html", "robots.txt", "style.css", "review-manifest.json"})
        self.assertNotIn("Tabletop Motion Alarm", files["index.html"])

    def test_approval_all_two_sorted(self):
        approved = phase2.validate_approvals(self.packet(), self.drafts)
        self.assertEqual([draft["slug"] for draft, _ in approved], sorted(self.drafts))

    def test_draft_hold_or_public_state_not_accepted(self):
        for state in ("DRAFT_NOT_PUBLISHABLE", "HOLD", "PUBLISHED"):
            with self.subTest(state=state):
                packet = self.packet(["rotate-180"])
                packet["state"] = state
                with self.assertRaises(phase2.Invalid):
                    phase2.validate_approvals(packet, self.drafts)
                self.rejected_record(lambda r: r.update(state=state))

    def test_duplicates_unknown_empty_and_extra_approval_records(self):
        self.rejected_record(lambda r: r.update(slug="../escape"))
        self.rejected_record(lambda r: r.update(slug="framelab"))
        self.rejected_record(lambda r: r.update(publish=True))
        for records in ([], self.packet(["rotate-180"])["records"] * 2):
            packet = self.packet(["rotate-180"])
            packet["records"] = records
            with self.assertRaises(phase2.Invalid):
                phase2.validate_approvals(packet, self.drafts)

    def test_review_binds_all_identity_and_digest_fields(self):
        for field in ("source_sha", "aab_sha256", "apk_sha256", "legal_operator", "privacy_contact",
                      "policy_sha256", "draft_sha256"):
            self.rejected_record(lambda r: r.update({field: "wrong"}))
        self.rejected_record(lambda r: r.update(effective_date="2027-01-02"), seal=False)
        packet = self.packet(["rotate-180"])
        changed = copy.deepcopy(self.drafts)
        changed["rotate-180"]["policy"]["en"]["sections"][0]["paragraphs"][0] = "Changed after review"
        with self.assertRaises(phase2.Invalid):
            phase2.validate_approvals(packet, changed)

    def test_effective_date_reference_and_gate_dispositions_required(self):
        self.rejected_record(lambda r: r.update(effective_date="2027-02-29"))
        self.rejected_record(lambda r: r.update(effective_date=None))
        self.rejected_record(lambda r: r.update(review_reference=""))
        self.rejected_record(lambda r: r.update(gate_reviews=[]))
        self.rejected_record(lambda r: r["gate_reviews"][0].update(gate="other"))
        self.rejected_record(lambda r: r["gate_reviews"][0].update(disposition="HOLD"))
        self.rejected_record(lambda r: r["gate_reviews"][0].update(review_reference="https://localhost/review"))

    def test_unsafe_publication_urls_rejected(self):
        for url in (
            "http://example.org/rotate-180.html",
            "https://user@example.org/rotate-180.html",
            "https://localhost/rotate-180.html",
            "https://a.internal/rotate-180.html",
            "https://127.0.0.1/rotate-180.html",
            "https://example.org:443/rotate-180.html",
            "https://example.org/privacy/../rotate-180.html",
            "https://example.org/%2e%2e/rotate-180.html",
            "https://example.org/rotate-180.html?x=1",
            "https://example.org/rotate-180.html#anchor",
            "https://example.org/tabletop-motion-alarm.html",
            "https://example.org/rotate-180.html\n",
            "https://example.org\\rotate-180.html",
        ):
            with self.subTest(url=url):
                self.rejected_record(lambda r: r.update(publication_url=url))

    def test_preview_escaped_noindex_no_authenticity_or_publication_claim(self):
        approved = phase2.validate_approvals(self.packet(["tabletop-motion-alarm"]), self.drafts)
        files = phase2.make_files(approved)
        page = files["tabletop-motion-alarm.html"]
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; text", page)
        self.assertNotIn("<script>", page)
        self.assertIn("noindex,nofollow,noarchive", page)
        self.assertIn("PRIVATE REVIEW ONLY", page)
        self.assertIn("OPEN_PUBLICATION_BLOCKER", page)
        self.assertIn("lang=\"it\"", page)
        self.assertIn("lang=\"en\"", page)
        manifest = json.loads(files["review-manifest.json"])
        self.assertEqual(manifest["state"], phase2.PREVIEW_STATE)
        self.assertFalse(manifest["publication_authorized"])
        self.assertFalse(manifest["approval_authenticity_verified"])
        self.assertEqual(manifest["records"][0]["preview_html_sha256"],
                         phase2.hashlib.sha256(page.encode("utf-8")).hexdigest())

    def test_write_preview_complete_and_no_overwrite(self):
        target = self.outside / "preview"
        files = phase2.make_files(phase2.validate_approvals(self.packet(["rotate-180"]), self.drafts))
        phase2.write_preview(target, files)
        self.assertEqual(set(target.iterdir()), {target / name for name in files})
        with self.assertRaises(phase2.Blocked):
            phase2.write_preview(target, {"index.html": "overwrite"})
        self.assertEqual((target / "index.html").read_bytes(), files["index.html"].encode("utf-8"))

    def test_existing_empty_and_dangling_symlink_blocked(self):
        target = self.outside / "exists"
        target.mkdir()
        with self.assertRaises(phase2.Blocked):
            phase2.write_preview(target, {"index.html": "no overwrite"})
        self.assertEqual(list(target.iterdir()), [])
        try:
            link = self.outside / "dangling"
            link.symlink_to(self.outside / "missing", target_is_directory=True)
        except (OSError, NotImplementedError):
            return  # platform symlink creation may be unavailable
        with self.assertRaises(phase2.Blocked):
            phase2.write_preview(link, {"index.html": "no overwrite"})
        self.assertTrue(link.is_symlink())

    def test_output_race_preserves_existing_directory_and_removes_stage(self):
        target = self.outside / "race"
        actual_rename = phase2.rename_no_replace

        def occupy_then_rename(stage, destination):
            destination.mkdir()
            actual_rename(stage, destination)

        with patch.object(phase2, "rename_no_replace", side_effect=occupy_then_rename):
            with self.assertRaises(phase2.Blocked):
                phase2.write_preview(target, {"index.html": "no overwrite"})
        self.assertEqual(list(target.iterdir()), [])
        self.assertFalse(list(self.outside.glob(".legal-phase2-*")))

    def test_render_failure_never_creates_target_or_leaves_stage(self):
        target = self.outside / "partial"
        with self.assertRaises(phase2.Invalid):
            phase2.write_preview(target, {"aaa.html": "partial", "zzz/escape": "blocked"})
        self.assertFalse(target.exists())
        self.assertFalse(list(self.outside.glob(".legal-phase2-*")))

    def test_output_and_approval_inside_repo_blocked(self):
        repo = self.outside / "simulated-repo"
        repo.mkdir()
        approval = repo / "approval.json"
        approval.write_text("{}", encoding="utf-8")
        with patch.object(phase2, "REPO_ROOT", repo):
            with self.assertRaises(phase2.Blocked):
                phase2.write_preview(repo / "output", {"index.html": "blocked"})
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(phase2.main(["--check-approval", "--approval", str(approval)]), 3)
        self.assertFalse((repo / "output").exists())

    def test_publish_always_blocked_and_no_output(self):
        target = self.outside / "published"
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(phase2.main(["--publish", "--out", str(target)]), 3)
            self.assertEqual(phase2.main(["--preview", "--out", str(target)]), 2)
        self.assertFalse(target.exists())

    def test_check_drafts_prints_digests_without_output(self):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertEqual(phase2.main(["--check-drafts"]), 0)
        self.assertIn("DRAFT_SHA256=", stream.getvalue())
        self.assertIn("PUBLICATION BLOCKED", stream.getvalue())


    def release_fixture(self):
        drafts = copy.deepcopy(self.drafts)
        for draft in drafts.values():
            for lang, replacements in phase2.FINAL_REPLACEMENTS.items():
                draft["policy"][lang]["sections"][1]["paragraphs"] = [old for old, _ in replacements]
        ref = "https://example.org/synthetic-review/record"
        site = {"project_id": phase2.SITE_ID, "site_id": phase2.SITE_ID,
                "origin": phase2.SITE_ORIGIN, "plan": "SPARK", "hosting_service": "FIREBASE_HOSTING",
                "analytics_enabled": False, **{name: ref for name in phase2.SITE_REFS}}
        records = []
        for slug, draft in sorted(drafts.items()):
            rec = {"slug": slug, "draft_sha256": phase2.canonical_sha256(draft),
                   "final_policy_sha256": phase2.canonical_sha256(phase2.final_policy(draft)),
                   "effective_date": "2027-01-01",
                   "publication_url": phase2.SITE_ORIGIN + "/" + slug + ".html",
                   **{name: draft[name] for name in phase2.RELEASE_IDENTITIES},
                   **{name: ref for name in phase2.APP_REFS}}
            rec["release_review_sha256"] = phase2.canonical_sha256(rec)
            records.append(rec)
        packet = {"schema_version": 1, "state": phase2.SITE_STATE, "site": site, "records": records}
        packet["release_packet_sha256"] = phase2.canonical_sha256(packet)
        return drafts, packet

    def test_tabletop_code8_rejects_resealed_historical_code7_packet(self):
        real_drafts = phase2.validate_drafts(self.real_drafts, self.phase1)
        tabletop = real_drafts["tabletop-motion-alarm"]
        self.assertEqual(tabletop["version_code"], 8)
        self.assertEqual(phase2.canonical_sha256(phase2.final_policy(tabletop)),
                         "31326775a69c8735e7dca971b86ff782f591f1c670a9dab8bf04de8d540886be")
        self.assertEqual(phase2.canonical_sha256(phase2.final_policy(real_drafts["rotate-180"])),
                         "d33a6a91cf106490ace5bb752ec1f4a72d1a81087e0c7b794e328cf98f882da5")
        _, packet = self.release_fixture()
        drafts = real_drafts
        for record in packet["records"]:
            draft = drafts[record["slug"]]
            record.update({name: draft[name] for name in phase2.RELEASE_IDENTITIES})
            record["draft_sha256"] = phase2.canonical_sha256(draft)
            record["final_policy_sha256"] = phase2.canonical_sha256(phase2.final_policy(draft))
            record["release_review_sha256"] = phase2.canonical_sha256(
                {k: v for k, v in record.items() if k != "release_review_sha256"})
        packet["release_packet_sha256"] = phase2.canonical_sha256(
            {k: v for k, v in packet.items() if k != "release_packet_sha256"})
        phase2.validate_release_plan(packet, drafts)
        for change in (
            {"source_sha": "23bf4c1457cae89de6f8b46e5755a3d6506ace53",
             "apk_sha256": "db73cd45c9c30b31a9dd52f8152d5025cc4017e73eaaa1a14068068cbd1fd964",
             "aab_sha256": "7a10826bc44b5fbd6aed7b7041a51da3d62d280c10bbb884bc718eff2768a79f",
             "candidate_evidence_url": "https://github.com/riccardopinato/Tabletop-Motion-Alarm/actions/runs/51722096834"},
            {"draft_sha256": "68d0b33debe34728af4aa41b494d5182402d7d5f4da99a89045807de280e2287"},
            {"final_policy_sha256": "9213a681c0809cfc6573cd9951e73e9e45823691b05b255217734b87a5ed9c88"},
        ):
            bad = copy.deepcopy(packet)
            rec = next(r for r in bad["records"] if r["slug"] == "tabletop-motion-alarm")
            rec.update(change)
            rec["release_review_sha256"] = phase2.canonical_sha256(
                {k: v for k, v in rec.items() if k != "release_review_sha256"})
            bad["release_packet_sha256"] = phase2.canonical_sha256(
                {k: v for k, v in bad.items() if k != "release_packet_sha256"})
            with self.assertRaises(phase2.Invalid):
                phase2.validate_release_plan(bad, drafts)

    def test_release_plan_blocks_missing_facts_wrong_site_or_digest(self):
        drafts, packet = self.release_fixture()
        for mutate in (
            lambda p: p.update(state="DRAFT"),
            lambda p: p["site"].update(project_id="other"),
            lambda p: p["site"].update(plan="BLAZE"),
            lambda p: p["site"].update(analytics_enabled=True),
            lambda p: p["site"].pop("project_account_ownership_reference"),
            lambda p: p["records"].pop(),
            lambda p: p["records"][0].update(effective_date=None),
            lambda p: p["records"][0].update(owner_final_text_approval_reference=""),
            lambda p: p["records"][0].update(final_policy_sha256="0" * 64),
            lambda p: p["records"][0].update(source_sha="0" * 40),
            lambda p: p["records"][0].update(publication_url="https://example.org/other.html"),
            lambda p: p["records"][0].update(app_release_state="PASS"),
            lambda p: p["records"][0].update(release_review_sha256="0" * 64),
        ):
            bad = copy.deepcopy(packet)
            mutate(bad)
            bad["release_packet_sha256"] = phase2.canonical_sha256({k: v for k, v in bad.items() if k != "release_packet_sha256"})
            with self.assertRaises(phase2.Invalid):
                phase2.validate_release_plan(bad, drafts)
        bad = copy.deepcopy(packet)
        bad["release_packet_sha256"] = "0" * 64
        with self.assertRaises(phase2.Invalid):
            phase2.validate_release_plan(bad, drafts)

    def test_final_wording_transform_is_exact_and_requires_new_digest(self):
        drafts, packet = self.release_fixture()
        sample = next(iter(drafts.values()))
        transformed = phase2.final_policy(sample)
        for lang, replacements in phase2.FINAL_REPLACEMENTS.items():
            for old, new in replacements:
                self.assertNotIn(old, transformed[lang]["sections"][1]["paragraphs"])
                self.assertIn(new, transformed[lang]["sections"][1]["paragraphs"])
        drift = copy.deepcopy(drafts)
        next(iter(drift.values()))["policy"]["it"]["sections"][1]["paragraphs"] = ["unexpected"]
        with self.assertRaises(phase2.Invalid):
            phase2.validate_release_plan(packet, drift)

    def test_release_files_allowlist_no_preview_or_private_evidence_emitted(self):
        drafts, packet = self.release_fixture()
        approved = phase2.validate_release_plan(packet, drafts)
        files, manifest = phase2.make_release_files(packet, approved)
        self.assertEqual(set(files), {"index.html", "style.css", "robots.txt", "tabletop-motion-alarm.html", "rotate-180.html"})
        self.assertEqual(manifest["state"], "LOCAL_LEGAL_SITE_PLAN_NOT_DEPLOYED")
        self.assertFalse(manifest["approval_authenticity_verified"])
        self.assertFalse(manifest["deployment_performed"])
        self.assertIn("PENDING", manifest["postdeploy_state"])
        self.assertIn("NOT_CERTIFIED", manifest["app_release_state"])
        page = files["rotate-180.html"]
        for forbidden in ("PRIVATE REVIEW ONLY", "noindex,nofollow", "example.org/synthetic-review", "<script>"):
            self.assertNotIn(forbidden, page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("2027-01-01", page)
        target = self.outside / "legal-site"
        phase2.write_preview(target, files)
        self.assertEqual(set(p.name for p in target.iterdir()), set(files))
        with self.assertRaises(phase2.Blocked):
            phase2.write_preview(target, files)

    def test_release_receipt_consistency_only_and_rejects_bad_live_results(self):
        drafts, packet = self.release_fixture()
        _, manifest = phase2.make_release_files(packet, phase2.validate_release_plan(packet, drafts))
        ref = "https://example.org/synthetic-review/observed"
        receipt = {"state": "OBSERVED_PUBLIC_HTTPS", "manifest_sha256": phase2.canonical_sha256(manifest),
                   "hosting_release_reference": ref, "review_reference": ref,
                   "checks": [{"path": name, "url": phase2.SITE_ORIGIN + ("/" if name == "index.html" else "/" + name),
                               "status": 200, "body_sha256": digest,
                               "content_type": "text/html" if name.endswith(".html") else ("text/css" if name.endswith(".css") else "text/plain"),
                               "anonymous": True, "tls_valid": True, "no_redirect": True}
                              for name, digest in manifest["files"].items()]}
        phase2.validate_public_receipt(receipt, manifest)
        for mutate in (
            lambda r: r.update(manifest_sha256="0" * 64),
            lambda r: r["checks"].pop(),
            lambda r: r["checks"][0].update(status=302),
            lambda r: r["checks"][0].update(anonymous=False),
            lambda r: r["checks"][0].update(tls_valid=False),
            lambda r: r["checks"][0].update(no_redirect=False),
            lambda r: r["checks"][0].update(body_sha256="0" * 64),
            lambda r: r["checks"][0].update(content_type="application/json"),
            lambda r: r["checks"][0].update(url="https://example.org/wrong"),
        ):
            bad = copy.deepcopy(receipt)
            mutate(bad)
            with self.assertRaises(phase2.Invalid):
                phase2.validate_public_receipt(bad, manifest)


if __name__ == "__main__":
    unittest.main()
