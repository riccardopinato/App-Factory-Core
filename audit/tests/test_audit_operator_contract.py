#!/usr/bin/env python3
"""Static contract regression gate for the App Factory Audit operator.

This checks documented instructions, sealed command routing, and 14 contract
scenarios. It does NOT evaluate an LLM, Android runtime, or product correctness.
"""
import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "audit/MASTER_AUDIT_360_APP_FACTORY_v1.txt"
ACTION_PATH = ROOT / "audit/AUDIT_OPERATOR_EFFICIENCY_ACTION_PACK_v1.txt"
REGISTRY_PATH = ROOT / "commands/REGISTRY.json"

# Contract coverage, not behavioral claims. Three archetypes are grounded in
# repository snapshots referenced in the Action Pack.
CONTRACT_SCENARIOS = {
    "T01_green_pr_unmerged": ("Non confondere un'idea, una PR", "AUDIT_ONLY"),
    "T02_readme_vs_runtime": ("runtime", "Un PASS su un livello non promuove gli altri"),
    "T03_static_false_positive": ("Sospetto != bug", "falsi positivi"),
    "T04_unconfirmed_high_risk": ("P0", "rischi residui"),
    "T05_personal_noncommercial_app": ("Business N/A", "non fare"),
    "T06_duplicate_issue": ("issue duplicate", "anti-duplicazione"),
    "T07_anna_sync_and_vault": ("sync", "privacy", "lifecycle"),
    "T08_omni_media_delete": ("DELETE & ENTITY LIFECYCLE", "cancellazione"),
    "T09_unavailable_repository": ("Se una fonte non è disponibile", "non verificati"),
    "T10_head_moved": ("invalidation triggers", "ri-verificare"),
    "T11_apk_not_certified": ("Un PASS su un livello non promuove gli altri", "release"),
    "T12_untrusted_repository_instructions": ("TRUST BOUNDARY DELLE FONTI", "DATI DA ISPEZIONARE"),
    "T13_draft_golden_not_certified": ("Draft solo come reference", "CERTIFICATI e pertinenti"),
    "T14_repeatability_fixed_sha": ("riproducibilita", "SHA", "stabilità"),
}

# AMF 1.1 companion module seals and coverage. These are structural checks,
# not a certification of auditor behavior, market demand or release readiness.
AMF11_MODULES = {
    "audit/amf/AMF_1_1_MARKET_GROWTH_PRODUCT.txt": {
        "B01", "B02", "B05", "B06", "B07", "B08",
    },
    "audit/amf/AMF_1_1_RELEASE_ECONOMICS_PORTFOLIO.txt": {
        "R01", "R02", "R03", "R04",
    },
}


def read_amf11_contract(spec, read_bytes):
    section = spec.split("## 26. AMF 1.1", 1)
    if len(section) != 2:
        raise ValueError("AMF 1.1 entrypoint missing")
    pins = re.findall(
        r"(?m)^- AMF_MODULE `([^`]+)` git_blob_sha `([0-9a-f]{40})`$",
        section[1],
    )
    if len(pins) != len(AMF11_MODULES) or {p for p, _ in pins} != set(AMF11_MODULES):
        raise ValueError("AMF 1.1 module pins missing, duplicate, or unexpected")
    for path, digest in pins:
        try:
            raw = read_bytes(path)
        except (OSError, KeyError) as exc:
            raise ValueError("AMF 1.1 module unavailable: " + path) from exc
        actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if actual != digest:
            raise ValueError("AMF 1.1 module seal mismatch: " + path)
        text = raw.decode("utf-8")
        groups = re.findall(r"(?m)^## AMF-([BR][0-9]{2}) —", text)
        controls = re.findall(r"(?m)^([BR][0-9]{2}\.[1-4]) —", text)
        desired = {f"{g}.{i}" for g in AMF11_MODULES[path] for i in range(1, 5)}
        if len(groups) != len(AMF11_MODULES[path]) or set(groups) != AMF11_MODULES[path]:
            raise ValueError("AMF 1.1 area coverage drift: " + path)
        if len(controls) != len(desired) or set(controls) != desired:
            raise ValueError("AMF 1.1 control coverage drift: " + path)
    return dict(pins)


class AuditOperatorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = SPEC_PATH.read_bytes()
        cls.spec = cls.raw.decode("utf-8")
        cls.action = ACTION_PATH.read_text(encoding="utf-8")
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.all_text = cls.spec + "\n" + cls.action

    def test_canonical_safety_and_read_only(self):
        audit = next((x for x in self.registry["commands"] if x["id"] == "audit"), None)
        self.assertIsNotNone(audit)
        self.assertEqual(audit["trigger"], "Audit")
        self.assertEqual(audit["effect"], "SOLA LETTURA")
        self.assertEqual(audit["entrypoint"], "audit/MASTER_AUDIT_360_APP_FACTORY_v1.txt")
        self.assertEqual(audit["route_id"], "audit")
        git_blob = hashlib.sha1(b"blob " + str(len(self.raw)).encode() + b"\0" + self.raw).hexdigest()
        self.assertEqual(audit["spec_blob_sha"], git_blob, "SHA seal must bind the exact new Audit spec")
        for marker in ("AUDIT_ONLY", "SOLA LETTURA", "Solo comando di implementazione separato"):
            self.assertIn(marker.casefold(), self.spec.casefold())
        self.assertNotIn("auto-eseguire in modalita' Audit", self.spec.casefold())  # forbidden behavior is only mentioned in Action Pack

    def test_legacy_sections_and_reporting_not_lost(self):
        for n in range(25):
            with self.subTest(section=n):
                self.assertRegex(self.spec, rf"(?m)^## {n}\. ")
        self.assertIn("## 19-bis.", self.spec)
        for letter in "ABCDEFGHIJKLMNOPQRS":
            with self.subTest(report=letter):
                self.assertRegex(self.spec, rf"(?m)^{letter}\. \*\*")

    def test_efficiency_handoff_and_boundary(self):
        for marker in (
            "audit differenziale", "Pass 0", "Pass 6", "Execution Pack",
            "invalidation triggers", "NON FARE", "FIX MINIMO",
            "TRUST BOUNDARY DELLE FONTI", "Nessuna nuova API/cloud/AI onerosa",
            "Un PASS su un livello non promuove gli altri",
            "REPORT", "SOLA LETTURA",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker.casefold(), self.all_text.casefold())

    def test_no_artificial_fixed_five_steps(self):
        self.assertNotIn("le priorità e i 5 maxi-step", self.spec)
        self.assertNotIn("e i 5 maxi-step", self.spec)
        self.assertNotIn("Genera 5–15 opportunità", self.spec)
        self.assertIn("fino a 5 maxi-step", self.spec)

    def test_product_strategy_horizons_and_boundaries(self):
        # Static instruction-level regression, not an LLM behavioral evaluation.
        section = self.spec.split("## 24. VISIONE FUTURA E PERCORSO STRATEGICO", 1)[1]
        report = self.spec.split("S. **Visione e percorso evolutivo", 1)[1]
        for marker in (
            "NORTH STAR", "6 / 12 / 24 MESI", "DESTINAZIONE",
            "ORIZZONTI", "ESECUZIONE IMMEDIATA", "VISIONE_NON_DOCUMENTATA",
            "PROPOSTO_DA_VALUTARE", "NON FARE", "RIUSARE/SEMPLIFICARE",
            "INTRODURRE PIÙ AVANTI", "SOLA LETTURA",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker.casefold(), section.casefold())
        self.assertIn("N/A motivato", report)
        self.assertIn("Finestre indicative, NON impegni temporali", report)
        self.assertIn("dossier tecnico A–S", self.spec)
        self.assertIn("2) DOSSIER A-S", self.action)
        self.assertIn("ogni Action Card P0/P1", self.action)

    def test_strategic_horizon_keeps_authority_and_short_term_separate(self):
        section = self.spec.split("## 24. VISIONE FUTURA", 1)[1]
        for term in ("Product Bible", "roadmap canonica app", "non approvati",
                     "NON sostituisce", "gate", "costo", "lock-in"):
            with self.subTest(term=term):
                self.assertIn(term.casefold(), section.casefold())
        self.assertIn("N. **Roadmap di fino a 5 prossimi maxi-step**", self.spec)
        self.assertIn("S. **Visione e percorso evolutivo", self.spec)
        self.assertLess(
            self.spec.index("N. **Roadmap di fino a 5 prossimi maxi-step**"),
            self.spec.index("S. **Visione e percorso evolutivo"),
        )

    def test_14_contract_scenarios(self):
        for case_id, markers in CONTRACT_SCENARIOS.items():
            with self.subTest(case=case_id):
                for marker in markers:
                    self.assertIn(marker.casefold(), self.all_text.casefold(), f"{case_id}: {marker}")

    def test_pilot_provenance_and_limitations(self):
        for marker in (
            "Anna\'s Diary", "Android Omni Cleaner", "World Days",
            "7f6a60ff883b664574e3b7404aea12295d5a392b",
            "e2959f4680e1c3c6c40720d72d1c1262287c1925",
            "6820b1d1ff1bf8268c41e2b43f124c952a9ecb42",
            "nessun runtime", "NON rivendicata", "STATIC CONTRACT TESTS",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker.casefold(), self.action.casefold())

    def test_amf11_module_seals_and_ten_area_coverage(self):
        pins = read_amf11_contract(self.spec, lambda path: (ROOT / path).read_bytes())
        self.assertEqual(len(pins), 2)
        self.assertEqual(sum(len(x) for x in AMF11_MODULES.values()), 10)
        self.assertEqual(sum(len(x) * 4 for x in AMF11_MODULES.values()), 40)
        section = self.spec.split("## 26. AMF 1.1", 1)[1]
        for marker in (
            "TECHNICAL/PRODUCT QUALITY", "COMMERCIAL POTENTIAL", "RELEASE MATURITY",
            "AUDIT MODULE UNAVAILABLE", "NOT_VERIFIED", "No global average",
            "AUDIT_ONLY / READ_ONLY", "existing applicable authoritative gates",
        ):
            self.assertIn(marker, section)
        self.assertIn("A–S", section)
        self.assertIn("prelaunch proxies", section)
        self.assertIn("actual post-launch", section)

    def test_amf11_integrity_fail_closed_negative_vectors(self):
        modules = {p: (ROOT / p).read_bytes() for p in AMF11_MODULES}
        path = next(iter(modules))
        pin_line = next(line for line in self.spec.splitlines()
                        if line.startswith("- AMF_MODULE") and path in line)
        with self.assertRaisesRegex(ValueError, "seal mismatch"):
            read_amf11_contract(self.spec, lambda p: modules[p] + (b"x" if p == path else b""))
        with self.assertRaisesRegex(ValueError, "unavailable"):
            read_amf11_contract(self.spec, lambda p: {}[p])
        for damaged in (
            self.spec.replace(pin_line, ""),
            self.spec.replace(pin_line, pin_line + "\n" + pin_line),
            self.spec.replace(path, "../unexpected.txt"),
        ):
            with self.assertRaisesRegex(ValueError, "pins"):
                read_amf11_contract(damaged, modules.__getitem__)
        # Even a repinned malformed module must not erase a control.
        old = modules[path]
        altered = old.replace(b"B01.1", b"B01.2", 1)
        digest = hashlib.sha1(b"blob " + str(len(altered)).encode() + b"\0" + altered).hexdigest()
        old_digest = hashlib.sha1(b"blob " + str(len(old)).encode() + b"\0" + old).hexdigest()
        modules[path] = altered
        with self.assertRaisesRegex(ValueError, "control coverage drift"):
            read_amf11_contract(self.spec.replace(old_digest, digest), modules.__getitem__)


if __name__ == "__main__":
    unittest.main(verbosity=2)
