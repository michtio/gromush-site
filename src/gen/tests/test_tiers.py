"""v2 S11: the tier pages /zwammen/classic/, /zwammen/select/ and /zwammen/exclusive/ (PRD R5, R4, R6, R7; AC3, AC4,
AC5). layouts/tier.html and partials/tier_card.html, copy in site.json catalogue.tier_pages.
Run: python3 -I -m unittest discover -s src/gen/tests"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gen import build as b  # noqa: E402

EURO = re.compile(r"€ [\d,]+(?: – € [\d,]+)?(?:</strong>)? per kg (incl|excl)\. btw")
TIERS = ("classic", "select", "exclusive")


class TierPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.data = cls.tmp / "data"
        shutil.copytree(b.DATA, cls.data)
        cls.out = cls.tmp / "docs"
        b.build(base="/", out=cls.out, data_dir=cls.data)
        cls.vs = json.loads((b.DATA / "varieties.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def page(self, path, out=None):
        return ((out or self.out) / path.strip("/") / "index.html").read_text(encoding="utf-8")

    def main(self, path, out=None):
        return self.page(path, out).split('<main id="inhoud">', 1)[1].split("</main>", 1)[0]

    def cards(self, main):
        return dict(re.findall(r'<li class="rk-card[^"]*" data-variety="([^"]+)" data-status="[^"]+">(.*?)\n</li>', main, re.S))

    def test_r5_each_tier_lists_its_varieties_in_catalogue_order(self):
        for tier in TIERS:
            main = self.main(f"/zwammen/{tier}/")
            want = [v["slug"] for v in self.vs if v["tier"] == tier]
            self.assertEqual(re.findall(r'data-variety="([^"]+)"', main), want, tier)
            for slug in want:  # every card links to its product page (R4: every variety has one)
                self.assertIn(f'<a href="/zwammen/{slug}/">', main)
            self.assertIn('id="hoe-bestel-je"', main)  # the shared blocks (R5)
            self.assertIn("Elk seizoen z’n eigen paddenstoel.", main)
            self.assertIn("data-countdown", main)

    def test_r5_tier_copy(self):
        classic = self.main("/zwammen/classic/")
        self.assertIn("De basis van ons paddenstoelenassortiment.", classic)
        note = classic[classic.index("data-strike"):]
        self.assertEqual(note[:note.index("</ul>")].count("<li>"), 4)  # his Boodschappenlijstje (R17)
        self.assertIn("Voor de culinaire ontdekker.", self.main("/zwammen/select/"))
        exclusive = self.main("/zwammen/exclusive/")
        site = json.loads((b.DATA / "site.json").read_text(encoding="utf-8"))
        self.assertIn(site["catalogue"]["tier_copy"]["exclusive"], exclusive)
        self.assertNotIn("data-strike", exclusive)  # no list of his own yet

    def test_ac3_binnenkort_cards_show_status_no_price_no_toggle(self):
        seen = 0
        for tier in TIERS:
            for slug, card in self.cards(self.main(f"/zwammen/{tier}/")).items():
                v = next(x for x in self.vs if x["slug"] == slug)
                if v["status"] == "binnenkort":
                    seen += 1
                    self.assertIn("Binnenkort", card, slug)
                    if v.get("status_note"):
                        self.assertIn(v["status_note"], card)
                    self.assertNotIn("€", card, slug)
                    self.assertNotIn("data-preorder-toggle", card, slug)
                    self.assertIn(f'href="/zwammen/{slug}/#bestellen"', card)  # the notify request (R12a)
                else:
                    self.assertIn("data-preorder-toggle", card, slug)
                    self.assertEqual(EURO.findall(card), ["incl", "excl"], slug)  # consumer first (R6)
        self.assertGreater(seen, 0)

    def test_ac3_exclusive_page(self):
        main = self.main("/zwammen/exclusive/")
        exclusive = [v for v in self.vs if v["tier"] == "exclusive"]
        if all(v["status"] == "binnenkort" for v in exclusive):
            self.assertNotIn("€", main)
            self.assertNotIn("data-preorder-toggle", main)
            self.assertIn('<p class="rk-range-main"><strong>Binnenkort</strong></p>', main)
            self.assertIn("Nog geen Exclusive-soorten te bestellen.", main)
            self.assertNotIn('href="/bestel/#formulier">Plaats je pre-order', main)

    def test_ac4_ac5_every_price_labelled_and_range_derived(self):
        vat = json.loads((b.DATA / "site.json").read_text(encoding="utf-8"))["catalogue"]["vat_percent"]
        for tier in ("classic", "select"):
            main = self.main(f"/zwammen/{tier}/")
            self.assertEqual(main.count("€"), len(EURO.findall(main)) + main.count("– €"), tier)
            prices = [v["price_kg_excl"] for v in self.vs if v["tier"] == tier and v["status"] != "binnenkort"]
            lo, hi = b.consumer_price(min(prices), vat), b.consumer_price(max(prices), vat)
            rng = b.euro(lo) if lo == hi else f"{b.euro(lo)} – {b.euro(hi)}"
            self.assertIn(f'<p class="rk-range-main"><strong>{rng}</strong> per kg incl. btw</p>', main)

    def test_exclusive_shows_a_price_once_a_variety_is_orderable(self):
        data = self.tmp / "data2"
        shutil.copytree(self.data, data)
        path = data / "varieties.json"
        vs = json.loads(path.read_text(encoding="utf-8"))
        first = next(v for v in vs if v["tier"] == "exclusive")
        first["status"] = "beschikbaar"
        first.pop("status_note", None)
        path.write_text(json.dumps(vs, ensure_ascii=False), encoding="utf-8")
        out = self.tmp / "out2"
        b.build(base="/", out=out, data_dir=data)
        card = self.cards(self.main("/zwammen/exclusive/", out))[first["slug"]]
        self.assertIn("data-preorder-toggle", card)
        self.assertEqual(EURO.findall(card), ["incl", "excl"])
        self.assertIn("per kg incl. btw", self.main("/zwammen/exclusive/", out).split('class="rk-range"', 1)[1][:300])

    def test_tier_pages_are_linked(self):  # S10 links switch by themselves (has_page), nav (R5 children)
        home = self.main("/")
        zwammen = self.main("/zwammen/")
        header = self.page("/").split('<header class="site-header"', 1)[1].split("</header>", 1)[0]
        for tier in TIERS:
            self.assertIn(f'href="/zwammen/{tier}/">Ontdek ', home)
            self.assertNotIn(f"/zwammen/#reeks-{tier}", home)
            self.assertIn(f'<a href="/zwammen/{tier}/">', zwammen)
            self.assertIn(f'<a href="/zwammen/{tier}/">', header)
        product = self.main("/zwammen/azurri-mush/")
        self.assertIn('<li><a href="/zwammen/select/">Select</a></li>', product)  # crumbs
        sitemap = (self.out / "sitemap.xml").read_text(encoding="utf-8")
        for tier in TIERS:
            self.assertIn(f"/zwammen/{tier}/</loc>", sitemap)


if __name__ == "__main__":
    unittest.main()
