"""v2 S10: the commercial blocks of the homepage, Zwammen and the audience pages (PRD R4, R5, R6, R7, R18, R22, R24;
AC4, AC5, AC21 to AC23). The selection function featured_for_home() is tested in test_products.py (since S7); this
file checks what the built pages show. Run: python3 -I -m unittest discover -s src/gen/tests"""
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


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


class Built(unittest.TestCase):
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

    def main(self, path, out=None):
        html = ((out or self.out) / path.strip("/") / "index.html").read_text(encoding="utf-8")
        return html.split('<main id="inhoud">', 1)[1].split("</main>", 1)[0]

    def block(self, main, scene, nxt):
        return main[main.index(f'data-scene="{scene}"'):main.index(f'data-scene="{nxt}"')]

    def rebuild(self, edit_flags=None, edit_varieties=None):
        data = self.tmp / "data2"
        shutil.rmtree(data, ignore_errors=True)
        shutil.copytree(self.data, data)
        for name, fn in (("flags", edit_flags), ("varieties", edit_varieties)):
            if fn:
                path = data / f"{name}.json"
                value = json.loads(path.read_text(encoding="utf-8"))
                fn(value)
                path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        out = self.tmp / "out2"
        shutil.rmtree(out, ignore_errors=True)
        b.build(base="/", out=out, data_dir=data)
        return out

    # ---------- homepage block 2 (R24) ----------
    def test_ac21_homepage_shows_the_featured_grouped_by_tier(self):
        block = self.block(self.main("/"), "assortiment", "wist-je-dat")
        self.assertEqual(re.findall(r'data-card="([a-z-]+)"', block), ["blanco-mush", "prince-mush", "azurri-mush", "king-mush"])
        self.assertEqual(re.findall(r'<h3 class="cat-h">(\w+) ', block), ["Classic", "Select"])  # Exclusive: nothing orderable
        self.assertIn('href="/zwammen/"', block)

    def test_ac22_binnenkort_featured_is_replaced(self):
        def edit(vs):
            for v in vs:
                if v["slug"] == "prince-mush":
                    v["status"] = "binnenkort"
        block = self.block(self.main("/", self.rebuild(edit_varieties=edit)), "assortiment", "wist-je-dat")
        cards = re.findall(r'data-card="([a-z-]+)"', block)
        self.assertNotIn("prince-mush", cards)
        self.assertEqual(len(cards), len(set(cards)))
        self.assertEqual(cards[:2], ["blanco-mush", "alba-mush"])  # the next orderable Classic after Prince

    def test_ac23_featured_exclusive_once_orderable(self):
        def edit(vs):
            for v in vs:
                if v["slug"] in ("mai-take-mush", "smokey-mush"):
                    v["status"] = "beschikbaar"
                if v["slug"] == "smokey-mush":
                    v["featured"] = True
        block = self.block(self.main("/", self.rebuild(edit_varieties=edit)), "assortiment", "wist-je-dat")
        self.assertIn('<h3 class="cat-h">Exclusive ', block)
        # one featured, orderable Exclusive variety: the tier shows that one (no filler for an unpicked place)
        self.assertEqual(re.findall(r'data-card="([a-z-]+)"', block)[-2:], ["king-mush", "smokey-mush"])

    def test_cards_carry_price_season_toggle_and_product_link(self):  # R6, R10; Anthony's block 2
        block = self.block(self.main("/"), "assortiment", "wist-je-dat")
        card = block[block.index('data-card="prince-mush"'):block.index('data-card="azurri-mush"')]
        self.assertIn("€ 22,26</strong> per kg incl. btw", card)
        self.assertIn("<dt>Oogst binnenkweek</dt><dd>januari – december</dd>", card)
        self.assertIn("<dt>Houdbaarheid</dt><dd>Maximaal 4 à 5 dagen op koelkasttemperatuur.</dd>", card)
        self.assertRegex(card, r'data-preorder-toggle data-slug="prince-mush"[^>]* hidden>')
        self.assertIn('href="/zwammen/prince-mush/"', card)
        self.assertIn("Zilvergrijze oesterzwam", card)
        self.assertNotIn("excl. btw", block)
        self.assertNotIn("autoplay", block)  # a grid of cards, every card turned by its own button (WCAG 2.2.2)

    # ---------- homepage block 4 (R5, R6, R7) ----------
    def test_tier_cards_have_derived_ranges(self):  # AC5: derived from the orderable varieties' prices
        block = self.block(self.main("/"), "formules", "levering")
        for tier in ("classic", "select"):
            prices = [v["price_kg_excl"] for v in self.vs if v["tier"] == tier and v["status"] in b.ORDERABLE]
            lo, hi = min(prices), max(prices)
            incl = f"{b.euro(b.consumer_price(lo, 6))} – {b.euro(b.consumer_price(hi, 6))}"
            self.assertIn(f"<strong>{incl}</strong> per kg incl. btw", block)
            self.assertIn(f"Horeca: {b.euro(lo)} – {b.euro(hi)} per kg excl. btw", block)
        exclusive = block[block.index("hf-tiercard--exclusive"):]
        self.assertNotIn("€", exclusive.split("</li>", 1)[0])  # R4: nothing orderable, no price
        self.assertIn("Binnenkort", exclusive)

    def test_range_follows_a_price_change(self):  # AC5: one source
        def edit(vs):
            for v in vs:
                if v["slug"] == "blanco-mush":
                    v["price_kg_excl"] = 19
        block = self.block(self.main("/", self.rebuild(edit_varieties=edit)), "formules", "levering")
        self.assertIn("<strong>€ 20,14 – € 26,50</strong>", block)

    def test_every_homepage_price_is_labelled(self):  # AC4: consumer price first (incl.), horeca excl. labelled
        main = text(self.main("/"))
        amounts = re.findall(r"€ [\d,]+[^€]*?btw", main)
        self.assertTrue(amounts)
        for a in amounts:
            self.assertRegex(a, r"per kg (incl|excl)\. btw$", a)

    # ---------- R18 map scatter flag ----------
    def test_map_scatter_follows_the_flag(self):
        self.assertIn('class="lv1-scatter" aria-hidden="true"', self.main("/"))
        off = self.rebuild(edit_flags=lambda f: f.update(map_scatter=False))
        self.assertNotIn("lv1-scatter", self.main("/", off))

    # ---------- Zwammen (R5 overview, R11, R12) ----------
    def test_zwammen_tier_overview(self):
        main = self.main("/zwammen/")
        overview = main[main.index('id="reeksen"'):main.index('id="hoe-bestel-je"')]
        for v in self.vs:  # every variety linked; a price only when orderable
            item = re.search(rf'<li><a href="/zwammen/{v["slug"]}/">.*?</li>', overview, re.S)
            self.assertIsNotNone(item, v["slug"])
            if v["status"] in b.ORDERABLE:
                self.assertIn("per kg incl. btw", item.group(0), v["slug"])
            else:
                self.assertNotIn("€", item.group(0), v["slug"])
        for tier in ("classic", "select", "exclusive"):
            self.assertIn(f'id="reeks-{tier}"', overview)
        self.assertIn("Horeca en speciaalzaken: € 21 – € 25 per kg excl. btw", overview)

    def test_zwammen_how_to_order(self):  # R11 countdown in the "Hoe bestel je" block, R12 copy
        block = self.main("/zwammen/")
        block = block[block.index('id="hoe-bestel-je"'):]
        block = block[:block.index("</section>")]
        self.assertIn("data-countdown", block)
        self.assertIn('href="/bestel/"', block)
        for promise in ("wordt geregistreerd", "worden verzameld", "bevestiging per e-mail"):
            self.assertNotIn(promise, block)
        self.assertIn("Anthony bevestigt je bestelling persoonlijk", block)

    # ---------- audience pages (R6, R22) ----------
    def test_professional_pages_show_excl_btw_only(self):  # R6: professional-only pages, labelled excl. btw
        for path in ("/voor-wie/chefs/", "/voor-wie/speciaalzaken/"):
            main = text(self.main(path))
            amounts = re.findall(r"€ [\d,]+[^€]*?btw", main)
            self.assertTrue(amounts, path)
            for a in amounts:
                self.assertRegex(a, r"per kg excl\. btw$", f"{path}: {a}")
            self.assertIn("Ons seizoensaanbod", main)
        chefs = self.main("/voor-wie/chefs/")
        self.assertIn('href="/bestel/#formulier"', chefs)
        self.assertNotIn('href="/bestel/horeca/"', chefs)  # S12 not built: the contact form instead


if __name__ == "__main__":
    unittest.main()
