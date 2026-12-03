import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[2] / "ui"


class InAppLegalReferenceTest(unittest.TestCase):
    def test_reference_components_remain_product_scoped_and_offline(self):
        kotlin = (HERE / "compose" / "FactoryLegalAccessSection.kt").read_text(
            encoding="utf-8"
        )
        flutter = (HERE / "flutter" / "factory_legal_access_tile.dart").read_text(
            encoding="utf-8"
        )
        for source in (kotlin, flutter):
            self.assertNotIn("https://", source)
            self.assertNotIn("http://", source)
            self.assertNotIn("api_key", source.lower())
            self.assertNotIn("RELEASE_READY", source)
            self.assertIn("provisionalNotice", source)
            self.assertIn("supportUrl", source)
        self.assertIn("onOpenSupportSafely", kotlin)
        self.assertIn("SelectionContainer", kotlin)
        self.assertIn("SelectableText", flutter)
        self.assertIn("Clipboard.setData", flutter)


if __name__ == "__main__":
    unittest.main()
