import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ExtensionStaticTests(unittest.TestCase):
    def test_manifest_is_mv3_and_scoped_to_supported_shops(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["manifest_version"], 3)
        self.assertIn("storage", manifest["permissions"])

        matches = manifest["content_scripts"][0]["matches"]
        joined = "\n".join(matches)
        for host in ["momoshop", "pchome", "shopee", "yahoo", "books"]:
            self.assertIn(host, joined)
        self.assertNotIn("<all_urls>", joined)

    def test_storage_contract_avoids_product_identity(self):
        background = (ROOT / "background.js").read_text(encoding="utf-8")
        self.assertRegex(background, r"amountTwd")
        self.assertRegex(background, r"savedAt")
        self.assertNotRegex(background, r"product(Name|Title|Url|URL)")

    def test_content_uses_adapter_selectors(self):
        content = (ROOT / "content.js").read_text(encoding="utf-8")
        self.assertIn("ADAPTERS", content)
        self.assertIn("MAX_BADGES_PER_PAGE", content)
        self.assertIn("NEGATIVE_CONTEXT_PATTERN", content)

    def test_common_can_parse_expected_price_patterns(self):
        common = (ROOT / "src" / "common.js").read_text(encoding="utf-8")
        self.assertIn("parseTwdPrice", common)
        self.assertIn("priceImpactPercent", common)
        self.assertTrue(re.search(r"50\s*&&\s*value\s*<=\s*99999999", common))


if __name__ == "__main__":
    unittest.main()
