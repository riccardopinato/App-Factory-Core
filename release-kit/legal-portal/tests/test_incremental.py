"""Synthetic evidence only: no admission, owner approval, network or deployment."""
import copy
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


class IncrementalTests(unittest.TestCase):
    def setUp(self):
        # Synthetic prior bytes, not a reconstruction of actual published pages.
        self.old = {"index.html": "old index", "style.css": "old CSS", "robots.txt": "old robots",
                    "tabletop-motion-alarm.html": "old tabletop", "rotate-180.html": "old rotate"}
        self.hashes = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in self.old.items()}
        self.registry = copy.deepcopy(REGISTRY)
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
        anchor, admitted = M["strict_registry"](REGISTRY, CATALOG)
        self.assertEqual(admitted, {})
        self.assertIsNone(anchor["manifest_sha256"])
        self.assertEqual(M["main"](["--check-admissions"]), 0)
        self.assertEqual(M["main"](["--publish"]), 3)
        self.assertNotEqual(M["main"](["--export-release"]), 0)

    def test_first_observed_release_anchor_immutable(self):
        self.patch.stop()
        for field in ("release_id", "hosting_version", "index.html"):
            with self.subTest(field=field):
                altered=copy.deepcopy(REGISTRY)
                if field=="index.html":
                    altered["previous"]["files"][field]="e"*64
                else:
                    altered["previous"][field]="unexpected"
                with self.assertRaises(M["Invalid"]):
                    M["strict_registry"](altered,CATALOG)
        # A reviewed later release can have a new index and Hosting version,
        # but not a changed original policy/static page.
        later=copy.deepcopy(REGISTRY)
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
                with patch.dict(L,{"write_preview":lambda *_:self.fail("legacy writer reached through symlink")}):
                    self.assertEqual(M["main"](args),2)
            self.assertFalse((directory/"fresh").exists())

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
