"""Cloudflare Pages host files (gromush.be spec R1, R3; v2 R2): _redirects and _headers."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gen import build as b  # noqa: E402
from gen.template import AttrDict  # noqa: E402


class HostRulesTest(unittest.TestCase):
    def rules(self, base="/"):
        varieties = [AttrDict(slug="azure-mush", former_slugs=["blauwe-oesterzwam"]), AttrDict(slug="lion-mush")]
        redirects = [AttrDict({"from": "/ons-verhaal/", "to": "/kwekerij/", "label": "De kweker"})]
        return b.host_rules(varieties, redirects, base)

    def test_redirects_are_301_with_and_without_slash(self):
        lines = self.rules()["_redirects"].splitlines()
        self.assertIn("/ons-verhaal /kwekerij/ 301", lines)
        self.assertIn("/ons-verhaal/ /kwekerij/ 301", lines)
        self.assertIn("/zwammen/blauwe-oesterzwam/ /zwammen/azure-mush/ 301", lines)  # v2 S8: moved product URL
        self.assertIn("/zwammen/blauwe-oesterzwam /zwammen/azure-mush/ 301", lines)
        self.assertFalse(any("lion-mush" in line for line in lines))

    def test_redirects_follow_the_base(self):
        self.assertIn("/gromush-site/ons-verhaal/ /gromush-site/kwekerij/ 301", self.rules("/gromush-site/")["_redirects"])

    def test_pages_dev_is_noindex(self):
        headers = self.rules()["_headers"]
        self.assertIn("https://:project.pages.dev/*\n  X-Robots-Tag: noindex", headers)
        self.assertIn("https://:version.:project.pages.dev/*\n  X-Robots-Tag: noindex", headers)

    def test_build_writes_both_files(self):
        root = Path(b.__file__).resolve().parents[2] / "docs"
        for name in ("_redirects", "_headers"):
            self.assertTrue((root / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
