"""Synthetic evidence only: no admission, owner approval, network or deployment."""
from contextlib import redirect_stderr
import copy
import io
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

PORTAL = Path(__file__).resolve().parents[1]
G = runpy.run_path(str(PORTAL / "phase2" / "incremental.py"))
M = G["strict_registry"].__globals__
L = M["LEGACY"]
CATALOG = L["read_json"](PORTAL / "catalog.json")
REGISTRY = L["read_json"](PORTAL / "phase2" / "admitted_candidates.json")
REF = "https://github.com/example/review/issues/1"
digest = M["digest"]


def first_registry_fixture():
    # Historical first-release roster, independent of future real admissions
    # or the active live custody mode. No synthetic evidence is published.
    first = M["FIRST_RELEASE"]
    return {
        "schema_version": 1,
        "state": L["DRAFT_STATE"],
        "previous": {
            "release_id": first["release_id"],
            "hosting_version": first["hosting_version"],
            "manifest_sha256": None,
            "receipt_sha256": None,
            "published": {k: v["name"] for k, v in L["CANDIDATES"].items()},
            "files": {"index.html": first["index_sha256"], **M["FIRST_IMMUTABLE"]},
        },
        "admitted": [],
        "recovery_anchor": None,
    }


class IncrementalTests(unittest.TestCase):
    def setUp(self):
        # Synthetic prior bytes, not a reconstruction of actual published pages.
        self.old = {"index.html": "old index", "style.css": "old CSS", "robots.txt": "old robots",
                    "tabletop-motion-alarm.html": "old tabletop", "rotate-180.html": "old rotate"}
        self.hashes = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in self.old.items()}
        self.first_registry = first_registry_fixture()
        self.registry = copy.deepcopy(self.first_registry)
        self.anchor = self.registry["previous"]
        self.anchor["files"] = self.hashes
        self.patch = patch.dict(M, {"FIRST_IMMUTABLE": {k: v for k, v in self.hashes.items()
                                                     if k != "index.html"},
                                     "FIRST_RELEASE": {"release_id": self.anchor["release_id"],
                                                       "hosting_version": self.anchor["hosting_version"],
                                                       "index_sha256": self.hashes["index.html"]}})
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.manifest = {"state": "LOCAL_LEGAL_SITE_PLAN_NOT_DEPLOYED", "site_origin": M["ORIGIN"],
                         "files": self.hashes, "records": [{"slug": k} for k in self.anchor["published"]]}
        self.receipt = self.receipt_for(self.manifest)
        self.anchor["manifest_sha256"] = digest(self.manifest)
        self.anchor["receipt_sha256"] = digest(self.receipt)
        self.inventory = {k: copy.deepcopy(self.anchor[k]) for k in ("release_id", "hosting_version", "files")}
        self.inventory.update(observed_reference=REF, rollback_reference=REF)
        # Synthetic app identity and artefact/evidence strings for validator tests only.
        staged = next(a for a in CATALOG["apps"] if a["slug"] == "cooking-anime")
        doc = {"title": "Synthetic & fixture", "sections": [
            {"heading": f"Synthetic section {i}", "paragraphs": ["Not an approved policy <example>."]}
            for i in range(3)]}
        d = {k: staged[k] for k in ("slug", "name", "repository", "package_id")}
        d.update(source_sha="a"*40, apk_sha256="b"*64, aab_sha256="c"*64,
                 version_name="0.0.1-fixture", version_code=1, signing_scope="INTERNAL",
                 candidate_evidence_url="https://github.com/"+staged["repository"]+"/actions/runs/123",
                 legal_operator="Synthetic controller", privacy_contact="example@example.com",
                 effective_date=None, review_reference=None, publication_url=None,
                 open_gates=["Physical QA OPEN"], policy={"it": doc, "en": doc},
                 final_policy={"it": doc, "en": doc}, candidate_scope_review_reference=REF,
                 hold_scope_review_reference=REF, admission_review_reference=REF)
        self.registry["admitted"] = [d]
        self.admission = d
        self.record = {k: d[k] for k in M["IDENTITIES"]}
        self.record.update({k: REF for k in M["APP_REFS"]})
        self.record.update(slug=d["slug"], draft_sha256=digest({k:d[k] for k in L["DRAFT_FIELDS"]}),
                           final_policy_sha256=digest(d["final_policy"]), admission_sha256=digest(d),
                           effective_date="2027-01-01", publication_url=M["ORIGIN"]+"/"+d["slug"]+".html")
        self.record["release_review_sha256"] = digest(self.record)
        site = {"project_id": L["SITE_ID"], "site_id": L["SITE_ID"], "origin": M["ORIGIN"],
                "plan": "SPARK", "hosting_service": "FIREBASE_HOSTING", "analytics_enabled": False}
        site.update({k: REF for k in M["SITE_REFS"]})
        self.packet = {"schema_version": 2, "state": M["STATE"], "site": site,
                       "previous_inventory_sha256": digest(self.inventory),
                       "previous_manifest_sha256": self.anchor["manifest_sha256"],
                       "previous_receipt_sha256": self.anchor["receipt_sha256"], "records": [self.record]}
        self.packet["release_packet_sha256"] = digest(self.packet)

    def receipt_for(self, manifest):
        return {"state":"OBSERVED_PUBLIC_HTTPS", "manifest_sha256":digest(manifest),
                "hosting_release_reference":REF, "review_reference":REF,
                "checks":[{"path":name,"url":M["ORIGIN"]+("/" if name=="index.html" else "/"+name),
                           "status":200,"body_sha256":h,"content_type":"text/html" if name.endswith(".html")
                           else ("text/css" if name.endswith(".css") else "text/plain"),
                           "anonymous":True,"tls_valid":True,"no_redirect":True}
                          for name,h in manifest["files"].items()]}

    def reseal(self):
        self.record["release_review_sha256"] = digest({k:v for k,v in self.record.items()
                                                       if k!="release_review_sha256"})
        self.packet["release_packet_sha256"] = digest({k:v for k,v in self.packet.items()
                                                        if k!="release_packet_sha256"})

    def validated(self):
        anchor, admitted = M["strict_registry"](self.registry, CATALOG)
        previous = M["validate_previous"](anchor, self.manifest, self.receipt, self.inventory)
        approved = M["validate_packet"](self.packet, anchor, admitted, self.inventory)
        return anchor, previous, approved

    def test_initial_empty_registry(self):
        self.patch.stop()
        anchor, admitted = M["strict_registry"](self.first_registry, CATALOG)
        self.assertEqual(admitted, {})
        self.assertIsNone(anchor["manifest_sha256"])
        self.assertIsNone(anchor["receipt_sha256"])
        with patch.dict(L, {"read_json": lambda p: self.first_registry if p.name == "admitted_candidates.json" else CATALOG}):
            self.assertEqual(M["main"](["--check-admissions"]), 0)
            self.assertEqual(M["main"](["--publish"]), 3)
            self.assertNotEqual(M["main"](["--export-release"]), 0)

    def test_checked_in_registry_is_valid(self):
        self.patch.stop()
        original = copy.deepcopy(REGISTRY)
        anchor, admitted = M["strict_registry"](REGISTRY, CATALOG)
        self.assertEqual(anchor, original["previous"])
        self.assertEqual(set(admitted), {d["slug"] for d in original["admitted"]})
        self.assertEqual(M["main"](["--check-admissions"]), 0)
        self.assertEqual(REGISTRY, original)

    def test_versioned_recovery_anchor_cannot_mix_original_custody(self):
        self.patch.stop()
        original = copy.deepcopy(REGISTRY)
        pin = original.get("recovery_anchor")
        if pin is None:
            self.assertIsNone(M["strict_recovery_pin"](pin, original["previous"]))
            return
        self.assertEqual(M["strict_recovery_pin"](pin, original["previous"]), pin)
        self.assertEqual(pin["manifest_recovery"], "NOT_RECOVERED")
        for field in ("manifest_sha256", "receipt_sha256"):
            with self.subTest(field=field):
                mixed = copy.deepcopy(original)
                mixed["previous"][field] = "e" * 64
                with self.assertRaises(M["Invalid"]):
                    M["strict_registry"](mixed, CATALOG)
        self.assertEqual(REGISTRY, original)

    def test_first_observed_release_anchor_immutable(self):
        self.patch.stop()
        for field in ("release_id", "hosting_version", "index.html"):
            with self.subTest(field=field):
                altered=copy.deepcopy(self.first_registry)
                if field=="index.html":
                    altered["previous"]["files"][field]="e"*64
                else:
                    altered["previous"][field]="unexpected"
                with self.assertRaises(M["Invalid"]):
                    M["strict_registry"](altered,CATALOG)
        # A reviewed later release can have a new index and Hosting version,
        # but not a changed original policy/static page.
        later=copy.deepcopy(self.first_registry)
        prev=later["previous"]
        prev["published"]["cooking-anime"]="Cooking Anime"
        prev["files"]["cooking-anime.html"]="f"*64
        prev["files"]["index.html"]="e"*64
        prev["release_id"]="later-release"
        prev["hosting_version"]="later-version"
        M["strict_registry"](later,CATALOG)
        prev["files"]["rotate-180.html"]="d"*64
        with self.assertRaises(M["Invalid"]):
            M["strict_registry"](later,CATALOG)

    def test_add_only_plan(self):
        anchor, previous, approved = self.validated()
        files, manifest = M["make_plan"](self.packet, anchor, previous, self.old, approved)
        self.assertEqual(set(files), set(self.old)|{"cooking-anime.html"})
        for name,value in self.old.items():
            if name != "index.html":
                self.assertEqual(files[name], value)
        for k in ("rotate-180", "tabletop-motion-alarm", "cooking-anime"):
            self.assertIn(k+".html", files["index.html"])
        self.assertIn("&lt;example&gt;", files["cooking-anime.html"])
        self.assertNotIn("<example>", files["cooking-anime.html"])
        self.assertNotIn(REF, files["cooking-anime.html"])
        self.assertFalse(manifest["deployment_performed"])
        self.assertFalse(manifest["approval_authenticity_verified"])
        L["validate_public_receipt"](self.receipt_for(manifest), manifest)

    def test_preexisting_byte_change_rejected(self):
        anchor, previous, approved = self.validated()
        self.old["rotate-180.html"] += "tamper"
        with self.assertRaises(M["Invalid"]):
            M["make_plan"](self.packet,anchor,previous,self.old,approved)

    def test_admission_failures(self):
        mutations = {"source_sha":"0"*40,"apk_sha256":"0"*64,"aab_sha256":"b"*64,
                     "signing_scope":"QA","package_id":"com.example.qa","slug":"../bad",
                     "candidate_evidence_url":REF,"hold_scope_review_reference":"",
                     "effective_date":"2027-01-01","admission_review_reference":"",
                     "final_policy":{}}
        original = copy.deepcopy(self.admission)
        for field,value in mutations.items():
            with self.subTest(field=field):
                self.admission.clear(); self.admission.update(copy.deepcopy(original))
                self.admission[field]=value
                with self.assertRaises(M["Invalid"]):
                    M["strict_registry"](self.registry,CATALOG)
        self.admission.clear(); self.admission.update(original)
        self.registry["admitted"].append(copy.deepcopy(original))
        with self.assertRaises(M["Invalid"]):
            M["strict_registry"](self.registry,CATALOG)

    def test_missing_custody_and_immutable_hash(self):
        self.anchor["manifest_sha256"]=None
        with self.assertRaises(M["Invalid"]):
            M["strict_registry"](self.registry,CATALOG)
        self.anchor["manifest_sha256"]=digest(self.manifest)
        self.anchor["files"]["robots.txt"]="d"*64
        with self.assertRaises(M["Invalid"]):
            M["strict_registry"](self.registry,CATALOG)

    def test_wrong_live_inventory_and_receipt(self):
        self.inventory["hosting_version"]="other"
        with self.assertRaises(M["Invalid"]):
            M["validate_previous"](self.anchor,self.manifest,self.receipt,self.inventory)
        self.inventory["hosting_version"]=self.anchor["hosting_version"]
        self.receipt["checks"].pop()
        # Even if the attacker reseals a synthetic receipt, coverage remains mandatory.
        self.anchor["receipt_sha256"]=digest(self.receipt)
        with self.assertRaises(M["Invalid"]):
            M["validate_previous"](self.anchor,self.manifest,self.receipt,self.inventory)

    def test_review_failures_even_resealed(self):
        original=copy.deepcopy(self.record)
        for field,value in {"slug":"rotate-180","final_policy_sha256":"e"*64,
                            "apk_sha256":"e"*64,"admission_sha256":"e"*64,
                            "owner_final_text_approval_reference":"",
                            "effective_date":"2027-02-30","publication_url":M["ORIGIN"]+"/wrong.html"}.items():
            with self.subTest(field=field):
                self.record.clear(); self.record.update(copy.deepcopy(original))
                self.record[field]=value; self.reseal()
                with self.assertRaises(M["Invalid"]):
                    self.validated()
        self.record.clear(); self.record.update(original); self.reseal()
        self.packet["site"]["analytics_enabled"]=True; self.reseal()
        with self.assertRaises(M["Invalid"]):
            self.validated()

    def test_receipt_postdeploy_requires_all_bytes(self):
        anchor, previous, approved = self.validated()
        _, manifest=M["make_plan"](self.packet,anchor,previous,self.old,approved)
        for field,value in {"anonymous":False,"tls_valid":False,"no_redirect":False,
                            "status":302,"body_sha256":"e"*64,"content_type":"application/json"}.items():
            with self.subTest(field=field):
                receipt=self.receipt_for(manifest)
                receipt["checks"][0][field]=value
                with self.assertRaises(M["Invalid"]):
                    L["validate_public_receipt"](receipt,manifest)

    def test_export_rejects_symlink_parent(self):
        with tempfile.TemporaryDirectory() as root:
            directory=Path(root)/"real"; directory.mkdir()
            linked=Path(root)/"linked"
            try:
                linked.symlink_to(directory, target_is_directory=True)
            except OSError:
                self.skipTest("directory symlinks unavailable on this platform")
            out=linked/"fresh"
            inputs=[str(Path(root)/k) for k in ("manifest","receipt","prior","inventory","approval")]
            args=["--export-release","--previous-manifest",inputs[0],"--previous-receipt",inputs[1],
                  "--previous-files",inputs[2],"--inventory",inputs[3],"--approval",inputs[4],"--out",str(out)]
            anchor,previous,approved=self.validated()
            fixtures={Path(inputs[0]):self.manifest,Path(inputs[1]):self.receipt,
                      Path(inputs[3]):self.inventory,Path(inputs[4]):self.packet}
            # Keep actual validation/plan logic; only use in-memory metadata/parent
            # bytes for this focused output boundary, never fabricate deployed evidence.
            with patch.dict(M,{"strict_registry":lambda *_:(anchor,{self.admission["slug"]:self.admission}),
                               "json_external":lambda p:fixtures[p],"previous_files":lambda *_:self.old}):
                with patch.dict(L,{"read_json": lambda p: self.registry if p.name == "admitted_candidates.json" else CATALOG,
                                   "write_preview":lambda *_:self.fail("legacy writer reached through symlink")}):
                    errors = io.StringIO()
                    with redirect_stderr(errors):
                        self.assertEqual(M["main"](args),2)
                    self.assertIn("symlink in private input path", errors.getvalue())
            self.assertFalse((directory/"fresh").exists())


    def recovery_fixture(self):
        # Synthetic observations/approvals only: never substitute these for
        # the lost historical manifest or actual original receipt.
        self.anchor["manifest_sha256"] = None
        self.anchor["receipt_sha256"] = None
        raw = json.dumps(self.receipt, sort_keys=True).encode("utf-8")
        historical = {"HISTORICAL_RECEIPT_SHA256": digest(self.receipt),
                      "HISTORICAL_RECEIPT_RAW_SHA256": hashlib.sha256(raw).hexdigest(),
                      "HISTORICAL_ATTESTED_MANIFEST_SHA256": self.receipt["manifest_sha256"]}
        p = patch.dict(M, historical)
        p.start()
        self.addCleanup(p.stop)
        drafts = L["validate_drafts"](
            L["read_json"](PORTAL / "phase2" / "draft_policies.json"), CATALOG)
        inventory = {"project_id": L["SITE_ID"], "site_id": L["SITE_ID"], "origin": M["ORIGIN"],
                     "plan": "SPARK", "hosting_service": "FIREBASE_HOSTING", "analytics_enabled": False,
                     "release_id": self.anchor["release_id"], "hosting_version": self.anchor["hosting_version"],
                     "authenticated": True, "complete_inventory": True,
                     "observed_file_count": 5, "files": copy.deepcopy(self.hashes),
                     "provider_metadata": [], "rollback_release_id": self.anchor["release_id"],
                     "rollback_hosting_version": self.anchor["hosting_version"]}
        inventory.update({k: REF for k in M["RECOVERY_INVENTORY_REFS"]})
        evidence = {"schema_version": 1, "type": M["RECOVERY_TYPE"], "manifest_recovery": "NOT_RECOVERED",
                    "historical_attested_manifest_sha256": historical["HISTORICAL_ATTESTED_MANIFEST_SHA256"],
                    "original_receipt_sha256": historical["HISTORICAL_RECEIPT_SHA256"],
                    "original_receipt_raw_sha256": historical["HISTORICAL_RECEIPT_RAW_SHA256"],
                    "inventory_sha256": digest(inventory), "site_origin": M["ORIGIN"],
                    "release_id": self.anchor["release_id"], "hosting_version": self.anchor["hosting_version"],
                    "files": copy.deepcopy(self.hashes), "records": M["historical_policy_records"](drafts)}
        evidence.update({k: REF for k in M["RECOVERY_REFS"]})
        receipt = {"schema_version": 1, "type": M["RECOVERY_TYPE"],
                   "state": "RECERTIFICATION_EVIDENCE_REVIEWED_NOT_ORIGINAL_RECEIPT",
                   "evidence_sha256": digest(evidence), "inventory_sha256": digest(inventory),
                   "review_reference": REF, "owner_reference": REF}
        pin = {"type": M["RECOVERY_TYPE"], "manifest_recovery": "NOT_RECOVERED",
               "evidence_sha256": digest(evidence), "receipt_sha256": digest(receipt)}
        self.registry["recovery_anchor"] = pin
        return pin, evidence, receipt, raw, inventory, drafts

    def test_recovery_requires_distinct_version_controlled_pin_and_plan(self):
        pin, evidence, receipt, raw, inventory, drafts = self.recovery_fixture()
        anchor, admitted = M["strict_registry"](self.registry, CATALOG)
        records = M["validate_recovery"](pin, anchor, evidence, receipt, raw, inventory, drafts)
        self.assertEqual(len(records), 2)
        self.assertTrue(all(r["original_release_review_sha256"] is None for r in records))
        self.assertTrue(all("NOT_ORIGINAL_MANIFEST" in r["provenance"] for r in records))
        packet = copy.deepcopy(self.packet)
        for k in ("previous_manifest_sha256", "previous_receipt_sha256"):
            del packet[k]
        packet.update(schema_version=3, state=M["RECOVERY_STATE"],
                      previous_inventory_sha256=digest(inventory),
                      recovery_evidence_sha256=pin["evidence_sha256"],
                      recovery_receipt_sha256=pin["receipt_sha256"])
        packet["release_packet_sha256"] = digest({k:v for k,v in packet.items() if k!="release_packet_sha256"})
        approved = M["validate_packet"](packet, anchor, admitted, inventory, pin)
        files, manifest = M["make_plan"](packet, anchor, records, self.old, approved, pin)
        self.assertEqual(set(files), set(self.old)|{"cooking-anime.html"})
        for name,value in self.old.items():
            if name != "index.html": self.assertEqual(files[name], value)
        self.assertIsNone(manifest["previous_manifest_sha256"])
        self.assertIsNone(manifest["previous_receipt_sha256"])
        self.assertEqual(manifest["historical_recovery"]["manifest_recovery"], "NOT_RECOVERED")
        self.assertFalse(manifest["deployment_performed"])
        self.assertFalse(manifest["approval_authenticity_verified"])
        L["validate_public_receipt"](self.receipt_for(manifest), manifest)
        with self.assertRaises(M["Invalid"]):
            M["validate_packet"](packet, anchor, admitted, inventory)
        self.registry["recovery_anchor"] = None
        with self.assertRaises(M["Invalid"]):
            M["strict_registry"](self.registry, CATALOG)
        self.registry["recovery_anchor"] = pin
        self.anchor["manifest_sha256"] = digest(self.manifest)
        with self.assertRaises(M["Invalid"]):
            M["strict_registry"](self.registry, CATALOG)

    def test_recovery_historical_receipt_and_policy_mutations_rejected(self):
        pin, evidence, receipt, raw, inventory, drafts = self.recovery_fixture()
        self.assertRaises(M["Invalid"], M["validate_recovery"], pin,self.anchor,evidence,receipt,raw+b" ",inventory,drafts)
        # Re-sealing synthetic recovery evidence/pin still cannot alter the historical facts.
        mutations = [
            ("manifest_recovery", "RECOVERED"),
            ("historical_attested_manifest_sha256", "e"*64),
            ("original_receipt_sha256", "e"*64),
            ("original_receipt_raw_sha256", "e"*64),
            ("records", []),
            ("records", [evidence["records"][0], evidence["records"][0]]),
            ("owner_recertification_reference", ""),
            ("independent_review_reference", ""),
        ]
        for field in ("source_sha", "apk_sha256", "final_policy_sha256", "effective_date", "package_id"):
            recs = copy.deepcopy(evidence["records"])
            recs[0][field] = "changed"
            mutations.append(("records", recs))
        for field,value in mutations:
            with self.subTest(field=field):
                e = copy.deepcopy(evidence); e[field] = value
                rr = copy.deepcopy(receipt); rr["evidence_sha256"] = digest(e)
                p = dict(pin, evidence_sha256=digest(e),receipt_sha256=digest(rr))
                with self.assertRaises(M["Invalid"]):
                    M["validate_recovery"](p,self.anchor,e,rr,raw,inventory,drafts)

        for name,value in (("state","wrong"),("review_reference",""),("owner_reference","")):
            rr=copy.deepcopy(receipt); rr[name]=value
            p=dict(pin,receipt_sha256=digest(rr))
            with self.assertRaises(M["Invalid"]):
                M["validate_recovery"](p,self.anchor,evidence,rr,raw,inventory,drafts)
        for mutation in ("missing","duplicate","extra","hash","anonymous","mime"):
            bad=copy.deepcopy(self.receipt)
            if mutation=="missing": bad["checks"].pop()
            elif mutation=="duplicate": bad["checks"][1]=copy.deepcopy(bad["checks"][0])
            elif mutation=="extra":
                bad["checks"][0]["path"]="extra.html"
            elif mutation=="hash": bad["checks"][0]["body_sha256"]="e"*64
            elif mutation=="anonymous": bad["checks"][0]["anonymous"]=False
            elif mutation=="mime": bad["checks"][0]["content_type"]="application/json"
            bad_raw=json.dumps(bad,sort_keys=True).encode()
            with patch.dict(M,{"HISTORICAL_RECEIPT_SHA256":digest(bad),
                              "HISTORICAL_RECEIPT_RAW_SHA256":hashlib.sha256(bad_raw).hexdigest()}):
                with self.assertRaises(M["Invalid"]):
                    M["validate_historical_receipt"](bad_raw,self.anchor)
        tampered = copy.deepcopy(self.receipt); tampered["manifest_sha256"] = "e"*64
        tampered_raw = json.dumps(tampered,sort_keys=True).encode()
        with patch.dict(M,{"HISTORICAL_RECEIPT_SHA256":digest(tampered),
                          "HISTORICAL_RECEIPT_RAW_SHA256":hashlib.sha256(tampered_raw).hexdigest()}):
            with self.assertRaises(M["Invalid"]):
                M["validate_historical_receipt"](tampered_raw,self.anchor)

    def test_recovery_requires_complete_authenticated_live_roster_and_rollback(self):
        pin, evidence, receipt, raw, inventory, drafts = self.recovery_fixture()
        for field,value in {"observed_file_count":7,"authenticated":False,"complete_inventory":False,
                            "release_id":"other","hosting_version":"other","rollback_hosting_version":"other",
                            "rollback_review_reference":"","project_id":"other","plan":"BLAZE",
                            "files": {"index.html": self.hashes["index.html"]},
                            "analytics_enabled": True}.items():
            with self.subTest(field=field):
                i = copy.deepcopy(inventory); i[field] = value
                with self.assertRaises(M["Invalid"]):
                    M["validate_recovery_inventory"](i,self.anchor)
        i = copy.deepcopy(inventory); i["files"]["unaccounted.html"] = "e"*64
        i["observed_file_count"] = 6
        with self.assertRaises(M["Invalid"]): M["validate_recovery_inventory"](i,self.anchor)
        i = copy.deepcopy(inventory); i["files"]["index.html"]="e"*64
        with self.assertRaises(M["Invalid"]): M["validate_recovery_inventory"](i,self.anchor)
        # Synthetic separate provider metadata proof is not an allowed public file.
        i = copy.deepcopy(inventory)
        i["provider_metadata"] = [{"path":"metadata/example", "sha256":"e"*64,
                                   "classification":"PROVIDER_GENERATED_NOT_PUBLIC_EXPORT",
                                   "provider_reference":REF,"review_reference":REF}]
        i["observed_file_count"] = 6
        M["validate_recovery_inventory"](i,self.anchor)
        i["provider_metadata"][0]["classification"] = "unverified"
        with self.assertRaises(M["Invalid"]): M["validate_recovery_inventory"](i,self.anchor)
        i["provider_metadata"][0]["classification"] = "PROVIDER_GENERATED_NOT_PUBLIC_EXPORT"
        i["provider_metadata"][0]["path"] = "../extra"
        with self.assertRaises(M["Invalid"]): M["validate_recovery_inventory"](i,self.anchor)

    def test_recovery_cli_mixed_modes_and_publish_blocked(self):
        self.recovery_fixture()
        with patch.dict(L, {"read_json": lambda p: self.registry if p.name == "admitted_candidates.json" else CATALOG}):
            common = ["--previous-receipt","/private/receipt.json","--previous-files","/private/prior",
                      "--inventory","/private/inventory.json","--approval","/private/packet.json"]
            with patch.dict(M, {"json_external": lambda *_: self.fail("mixed mode reached private input")}):
                self.assertEqual(M["main"](["--check-release",*common,"--previous-manifest","/private/old.json",
                                          "--previous-recovery","/private/recovery.json",
                                          "--recovery-receipt","/private/review.json"]),2)
                self.assertEqual(M["main"](["--check-release",*common,"--previous-manifest","/private/old.json"]),2)
                self.assertEqual(M["main"](["--publish"]),3)

    def local_pair_fixture(self):
        # Synthetic only; never a real owner dossier, signature, CI or approval.
        d = self.admission
        source_run = d["candidate_evidence_url"]
        dossier = "https://drive.google.com/file/d/synthetic_fixture_123/view"
        attestation = "https://github.com/"+d["repository"]+"/issues/987"
        d.update(candidate_evidence_type=M["LOCAL_TYPE"], candidate_evidence_url=attestation,
                 source_ci_run_url=source_run, upload_cert_sha256="7"*64,
                 signer_role=M["LOCAL_ROLE"],
                 candidate_scope_review_reference=attestation+"#candidate-scope",
                 hold_scope_review_reference=attestation+"#hold-scope",
                 admission_review_reference=attestation+"#admission-review")
        receipt = {f: d[f] for f in M["LOCAL_RECEIPT_IDENTITY"]}
        receipt["private_dossier_url"] = dossier
        receipt.update({f: dossier+"#"+f for f in M["LOCAL_RECEIPT_REFS"]
                        if f not in ("candidate_evidence_url", "private_dossier_url")})
        receipt.update(schema_version=1, type=M["LOCAL_TYPE"],
                       state="OWNER_LOCAL_SIGNED_PAIR_INDEPENDENTLY_REVIEWED",
                       private_custody_visibility="OWNER_ONLY_PRIVATE",
                       build_environment="OWNER_CONTROLLED_LOCAL_WORKSTATION",
                       source_tree_sha="8"*40, build_inputs_sha256="9"*64,
                       build_variant="release", local_build_timestamp_utc="2027-01-01T10:00:00Z",
                       unsigned_apk_sha256="d"*64, unsigned_aab_sha256="e"*64,
                       unsigned_apk_bytes=100, unsigned_aab_bytes=200, apk_bytes=110, aab_bytes=210,
                       google_app_signing_cert_sha256="6"*64, source_ci_source_sha=d["source_sha"],
                       source_ci_result="SUCCESS", source_ci_role=M["SOURCE_CI_ROLE"],
                       verification_checks={f: True for f in M["LOCAL_REQUIRED_CHECKS"]},
                       r8_check="VERIFIED", native_alignment_check="NOT_APPLICABLE_REVIEWED")
        d["local_receipt_sha256"] = digest(receipt)
        self.record.update({f: d[f] for f in M["IDENTITIES"] | M["LOCAL_PROFILE_FIELDS"]})
        self.record["admission_sha256"] = digest(d)
        self.record["draft_sha256"] = digest({f: d[f] for f in L["DRAFT_FIELDS"]})
        self.reseal()
        return d, receipt, {"schema_version": 1, "receipts": [receipt]}

    def test_local_signed_pair_requires_private_receipt_and_keeps_public_export_clean(self):
        d, receipt, bundle = self.local_pair_fixture()
        anchor, admitted = M["strict_registry"](self.registry, CATALOG)
        previous = M["validate_previous"](anchor, self.manifest, self.receipt, self.inventory)
        with self.assertRaises(M["Invalid"]):
            M["validate_packet"](self.packet, anchor, admitted, self.inventory)
        approved = M["validate_packet"](self.packet, anchor, admitted, self.inventory,
                                        local_evidence=bundle)
        files, manifest = M["make_plan"](self.packet, anchor, previous, self.old, approved)
        self.assertEqual(set(files), set(self.old)|{"cooking-anime.html"})
        for name, value in self.old.items():
            if name != "index.html":
                self.assertEqual(files[name], value)
        rendered = "\n".join(files.values())
        for value in (d["candidate_evidence_url"], receipt["private_dossier_url"],
                      d["local_receipt_sha256"], d["source_ci_run_url"], d["upload_cert_sha256"],
                      receipt["owner_authorization_reference"], receipt["local_build_reference"],
                      "OWNER_LOCAL_SIGNED_PAIR_V1"):
            self.assertNotIn(value, rendered)
        record = next(r for r in manifest["records"] if r["slug"] == d["slug"])
        self.assertEqual(record["local_receipt_sha256"], d["local_receipt_sha256"])
        self.assertEqual(record["candidate_evidence_type"], M["LOCAL_TYPE"])
        self.assertNotIn(receipt["private_dossier_url"], json.dumps(d, ensure_ascii=False))
        self.assertNotIn(receipt["private_dossier_url"], json.dumps(manifest, ensure_ascii=False))
        self.assertFalse(manifest["deployment_performed"])
        self.assertFalse(manifest["approval_authenticity_verified"])
        L["validate_public_receipt"](self.receipt_for(manifest), manifest)

    def test_local_profile_and_receipt_fail_closed(self):
        d, receipt, bundle = self.local_pair_fixture()
        original = copy.deepcopy(d)
        for field, value in (
            ("candidate_evidence_type", "UNKNOWN"),
            ("candidate_evidence_url", d["source_ci_run_url"]),
            ("candidate_evidence_url", receipt["private_dossier_url"]),
            ("candidate_evidence_url", "https://github.com/example/other/issues/123"),
            ("candidate_evidence_url", d["candidate_evidence_url"]+"?token=fake"),
            ("candidate_scope_review_reference", receipt["private_dossier_url"]+"#scope"),
            ("hold_scope_review_reference", "https://github.com/example/other/issues/12"),
            ("admission_review_reference", receipt["private_dossier_url"]),
            ("name", receipt["private_dossier_url"]),
            ("source_ci_run_url", "https://github.com/example/other/actions/runs/123"),
            ("local_receipt_sha256", "0"*64),
            ("signer_role", "QA"),
            ("signing_scope", "QA"),
        ):
            with self.subTest(field=field, value=value):
                d.clear(); d.update(copy.deepcopy(original)); d[field] = value
                with self.assertRaises(M["Invalid"]):
                    M["strict_registry"](self.registry, CATALOG)
        for field in M["LOCAL_PROFILE_FIELDS"]:
            d.clear(); d.update(copy.deepcopy(original)); del d[field]
            with self.subTest(missing=field), self.assertRaises(M["Invalid"]):
                M["strict_registry"](self.registry, CATALOG)
        d.clear(); d.update(copy.deepcopy(original))
        d["final_policy"]["it"]["sections"][0]["paragraphs"].append(receipt["private_dossier_url"])
        with self.assertRaises(M["Invalid"]):
            M["strict_registry"](self.registry, CATALOG)
        d.clear(); d.update(copy.deepcopy(original))
        self.assertRaises(M["Invalid"], M["validate_local_receipt"], dict(receipt, apk_bytes=999), d)
        changes = {
            "source_sha": "f"*40, "source_ci_source_sha": "f"*40,
            "source_ci_result": "FAILURE", "source_ci_role": "ARTIFACT_PRODUCER",
            "source_tree_sha": "0"*40, "build_inputs_sha256": "0"*64,
            "apk_sha256": "f"*64, "aab_sha256": "f"*64, "package_id": "com.example.qa",
            "version_code": True, "signing_scope": "QA", "upload_cert_sha256": "f"*64,
            "google_app_signing_cert_sha256": d["upload_cert_sha256"],
            "unsigned_apk_sha256": receipt["apk_sha256"], "unsigned_apk_bytes": 0,
            "apk_bytes": True, "local_build_timestamp_utc": "2027-02-30T00:00:00Z",
            "build_variant": "debugRelease", "build_environment": "UNKNOWN",
            "private_custody_visibility": "PUBLIC",
            "private_dossier_url": d["candidate_evidence_url"],
            "local_build_reference": d["source_ci_run_url"],
            "candidate_evidence_url": receipt["private_dossier_url"],
            "owner_authorization_reference": receipt["independent_binary_review_reference"],
            "r8_check": "UNVERIFIED", "native_alignment_check": "UNVERIFIED",
        }
        for field, value in changes.items():
            with self.subTest(field=field):
                bad = dict(receipt, **{field: value})
                resealed = dict(d, local_receipt_sha256=digest(bad))
                with self.assertRaises(M["Invalid"]):
                    M["validate_local_receipt"](bad, resealed)
        for check in M["LOCAL_REQUIRED_CHECKS"]:
            bad = copy.deepcopy(receipt); bad["verification_checks"][check] = False
            with self.subTest(check=check), self.assertRaises(M["Invalid"]):
                M["validate_local_receipt"](bad, dict(d, local_receipt_sha256=digest(bad)))
        for mutation in ("missing", "extra"):
            bad = copy.deepcopy(receipt)
            if mutation == "missing":
                del bad["owner_authorization_reference"]
            else:
                bad["private_key"] = "synthetic forbidden field"
            with self.subTest(mutation=mutation), self.assertRaises(M["Invalid"]):
                M["validate_local_receipt"](bad, dict(d, local_receipt_sha256=digest(bad)))

    def test_local_review_profile_bundle_and_legacy_mixing_rejected(self):
        legacy_packet = copy.deepcopy(self.packet)
        legacy_registry = copy.deepcopy(self.registry)
        d, receipt, bundle = self.local_pair_fixture()
        anchor, admitted = M["strict_registry"](self.registry, CATALOG)
        for bad in (None, {"schema_version": 1, "receipts": []},
                    {"schema_version": 1, "receipts": [receipt, receipt]},
                    {"schema_version": 1, "receipts": [dict(receipt, slug="phone-guard")]}):
            with self.assertRaises(M["Invalid"]):
                M["validate_packet"](self.packet, anchor, admitted, self.inventory, local_evidence=bad)
        original = copy.deepcopy(self.record)
        for field in M["LOCAL_PROFILE_FIELDS"]:
            self.record.clear(); self.record.update(original); self.record[field] = "changed"
            self.reseal()
            with self.subTest(field=field), self.assertRaises(M["Invalid"]):
                M["validate_packet"](self.packet, anchor, admitted, self.inventory, local_evidence=bundle)
        self.record.clear(); self.record.update(original); self.reseal()
        legacy_anchor, legacy_admitted = M["strict_registry"](legacy_registry, CATALOG)
        M["validate_packet"](legacy_packet, legacy_anchor, legacy_admitted, self.inventory)
        with self.assertRaises(M["Invalid"]):
            M["validate_packet"](legacy_packet, legacy_anchor, legacy_admitted, self.inventory,
                                 local_evidence=bundle)
        with self.assertRaises(M["Invalid"]):
            M["validate_packet"](self.packet, legacy_anchor, legacy_admitted, self.inventory,
                                 local_evidence=bundle)

    def test_local_signed_pair_with_historical_recovery(self):
        pin, evidence, historical_receipt, raw, inventory, drafts = self.recovery_fixture()
        d, receipt, bundle = self.local_pair_fixture()
        anchor, admitted = M["strict_registry"](self.registry, CATALOG)
        records = M["validate_recovery"](pin, anchor, evidence, historical_receipt, raw, inventory, drafts)
        packet = copy.deepcopy(self.packet)
        for k in ("previous_manifest_sha256", "previous_receipt_sha256"):
            del packet[k]
        packet.update(schema_version=3, state=M["RECOVERY_STATE"],
                      previous_inventory_sha256=digest(inventory),
                      recovery_evidence_sha256=pin["evidence_sha256"],
                      recovery_receipt_sha256=pin["receipt_sha256"])
        packet["release_packet_sha256"] = digest({k:v for k,v in packet.items() if k!="release_packet_sha256"})
        approved = M["validate_packet"](packet, anchor, admitted, inventory, pin, bundle)
        files, manifest = M["make_plan"](packet, anchor, records, self.old, approved, pin)
        self.assertEqual(manifest["historical_recovery"]["manifest_recovery"], "NOT_RECOVERED")
        self.assertIsNone(manifest["previous_manifest_sha256"])
        self.assertNotIn(d["candidate_evidence_url"], "\n".join(files.values()))
        self.assertNotIn(receipt["private_dossier_url"], "\n".join(files.values()))
        self.assertNotIn(receipt["private_dossier_url"], json.dumps(manifest, ensure_ascii=False))
        with self.assertRaises(M["Invalid"]):
            M["validate_packet"](packet, anchor, admitted, inventory, pin)
        bad = copy.deepcopy(inventory); bad["rollback_hosting_version"] = "other"
        with self.assertRaises(M["Invalid"]):
            M["validate_recovery_inventory"](bad, anchor)

    def test_local_cli_requires_external_selected_receipt(self):
        _, _, bundle = self.local_pair_fixture()
        paths = {name: Path("/private")/name for name in
                 ("manifest", "receipt", "prior", "inventory", "approval", "local")}
        args = ["--check-release", "--previous-manifest", str(paths["manifest"]),
                "--previous-receipt", str(paths["receipt"]), "--previous-files", str(paths["prior"]),
                "--inventory", str(paths["inventory"]), "--approval", str(paths["approval"])]
        fixtures = {paths["manifest"]: self.manifest, paths["receipt"]: self.receipt,
                    paths["inventory"]: self.inventory, paths["approval"]: self.packet,
                    paths["local"]: bundle}
        with patch.dict(L, {"read_json": lambda p: self.registry if p.name == "admitted_candidates.json" else CATALOG}):
            with patch.dict(M, {"json_external": lambda p: fixtures[p], "previous_files": lambda *_: self.old}):
                self.assertEqual(M["main"](args), 2)
                self.assertEqual(M["main"](args+["--local-evidence", str(paths["local"])]), 0)
                self.assertEqual(M["main"](["--check-admissions", "--local-evidence", str(paths["local"])]), 2)
                self.assertEqual(M["main"](["--publish"]), 3)


    def test_external_files_and_atomic_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            directory=Path(root)/"prior"; directory.mkdir()
            for k,v in self.old.items():
                (directory/k).write_bytes(v.encode())
            self.assertEqual(M["previous_files"](directory,self.hashes),self.old)
            (directory/"unexpected").write_text("extra")
            with self.assertRaises(M["Invalid"]):
                M["previous_files"](directory,self.hashes)
            (directory/"unexpected").unlink()
            (directory/"rotate-180.html").write_text("modified")
            with self.assertRaises(M["Invalid"]):
                M["previous_files"](directory,self.hashes)
            (directory/"rotate-180.html").unlink()
            (directory/"rotate-180.html").write_bytes(self.old["rotate-180.html"].encode())
            if hasattr(__import__("os"),"symlink"):
                (directory/"rotate-180.html").unlink()
                try:
                    (directory/"rotate-180.html").symlink_to(directory/"tabletop-motion-alarm.html")
                except OSError:
                    pass
                else:
                    with self.assertRaises(M["Invalid"]):
                        M["previous_files"](directory,self.hashes)
            out=Path(root)/"fresh"
            L["write_preview"](out, {"index.html":"test"})
            with self.assertRaises(M["Blocked"]):
                L["write_preview"](out, {"index.html":"replacement"})
            self.assertEqual((out/"index.html").read_bytes(),b"test")


if __name__=="__main__":
    unittest.main()
