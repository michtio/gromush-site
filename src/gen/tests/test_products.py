"""Unit tests for the v2 catalogue (plan S7) and product pages (plan S8): AD21 fields, R4 status, R6 VAT, R7 ranges
(AC5), R12a notify request (AC3), R16d "niet rauw" (AC19), R2 moved product URLs.
Run: python3 -I -m unittest discover -s src/gen/tests"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gen import build as b  # noqa: E402
from gen.template import AttrDict, wrap  # noqa: E402


def varieties():
    return json.loads((b.DATA / "varieties.json").read_text(encoding="utf-8"))


class PriceRules(unittest.TestCase):
    """S7: consumer price and tier ranges come from varieties.json only (R6, R7)."""

    def test_consumer_price_is_excl_times_106_rounded_to_cents(self):  # R6, AD21
        self.assertEqual(b.consumer_price(21, 6), Decimal("22.26"))
        self.assertEqual(b.consumer_price(25, 6), Decimal("26.50"))
        self.assertEqual(b.consumer_price(27, 6), Decimal("28.62"))
        self.assertEqual(b.consumer_price(33, 6), Decimal("34.98"))
        self.assertEqual(b.consumer_price("10.25", 6), Decimal("10.87"))  # 10.865: half up, not banker's rounding
        for v in varieties():
            expected = (Decimal(v["price_kg_excl"]) * Decimal("1.06")).quantize(Decimal("0.01"))
            self.assertEqual(b.consumer_price(v["price_kg_excl"], 6), expected, v["slug"])

    def test_euro_notation(self):
        self.assertEqual(b.euro(Decimal("22.26")), "€ 22,26")
        self.assertEqual(b.euro(Decimal("26.50")), "€ 26,50")
        self.assertEqual(b.euro(21), "€ 21")

    def test_range_equals_min_and_max_per_tier(self):  # AC5
        vs = wrap(varieties())
        ranges = b.tier_ranges(vs, 6)
        self.assertEqual(set(ranges), set(b.TIERS))
        for tier in b.TIERS:
            prices = [v.price_kg_excl for v in vs if v.tier == tier]
            self.assertEqual((ranges[tier].min_excl, ranges[tier].max_excl), (min(prices), max(prices)), tier)
            self.assertEqual(ranges[tier].min_incl, b.consumer_price(min(prices), 6))
            self.assertEqual(ranges[tier].max_incl, b.consumer_price(max(prices), 6))
        # Anthony's ranges (A1, 10 Dec) follow from the data, never typed in
        self.assertEqual((ranges["classic"].min_excl, ranges["classic"].max_excl), (21, 25))
        self.assertEqual((ranges["select"].min_excl, ranges["select"].max_excl), (25, 29))
        self.assertEqual((ranges["exclusive"].min_excl, ranges["exclusive"].max_excl), (29, 75))

    def test_range_follows_a_price_change(self):  # AC5: one source
        vs = wrap(varieties())
        next(v for v in vs if v.tier == "select").price_kg_excl = 31
        self.assertEqual(b.tier_ranges(vs, 6)["select"].max_excl, 31)

    def test_tier_range_text(self):
        site = AttrDict(catalogue=AttrDict(vat_percent=6))
        helpers = b.price_helpers(site, wrap(varieties()))
        self.assertEqual(helpers["tier_range"]("classic", excl=True), "€ 21 – € 25")
        self.assertEqual(helpers["tier_range"]("classic"), "€ 22,26 – € 26,50")

    def test_on_offer_is_beschikbaar_or_beperkt(self):  # R4, R13
        vs = wrap(varieties())
        offer = b.on_offer(vs)
        self.assertTrue(offer)
        self.assertTrue(all(v.status in ("beschikbaar", "beperkt") for v in offer))
        self.assertFalse([v for v in vs if v.status == "binnenkort" and v in offer])

    def test_hand_typed_range_is_found(self):  # AC5
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "pages").mkdir()
            (tmp / "pages" / "x.html").write_text("<p>Select: € 25–29 per kg</p>\n<p>21-25 €/kg</p>\n<p>€ 25 per kg</p>\n")
            hits = b.hand_typed_ranges(tmp)
            self.assertEqual([h[1] for h in hits], [1, 2])
        finally:
            shutil.rmtree(tmp)
        self.assertEqual(b.hand_typed_ranges(), [])  # the real templates type none


class FeaturedForHome(unittest.TestCase):
    """R24 (AC21 to AC23): two featured varieties per tier, never one that cannot be ordered."""

    def vs(self, rows):
        return wrap([{"slug": s, "tier": t, "status": st, **({"featured": True} if f else {})} for s, t, st, f in rows])

    def slugs(self, vs):
        return {t: [v.slug for v in chosen] for t, chosen in b.featured_for_home(vs).items()}

    def test_featured_and_orderable_are_shown(self):  # AC21
        vs = self.vs([("a", "classic", "beschikbaar", True), ("b", "classic", "beschikbaar", False),
                      ("c", "classic", "beperkt", True), ("d", "select", "beschikbaar", True),
                      ("e", "select", "beschikbaar", True), ("f", "exclusive", "beschikbaar", True),
                      ("g", "exclusive", "beschikbaar", True)])
        self.assertEqual(self.slugs(vs), {"classic": ["a", "c"], "select": ["d", "e"], "exclusive": ["f", "g"]})

    def test_binnenkort_featured_gives_its_place_to_the_next_orderable(self):  # AC22
        vs = self.vs([("a", "classic", "beschikbaar", True), ("b", "classic", "binnenkort", True),
                      ("c", "classic", "binnenkort", False), ("d", "classic", "beschikbaar", False),
                      ("e", "classic", "beschikbaar", False)])
        self.assertEqual(self.slugs(vs)["classic"], ["a", "d"])
        vs = self.vs([("x", "select", "beschikbaar", False), ("y", "select", "binnenkort", True),
                      ("z", "select", "beschikbaar", True)])
        self.assertEqual(self.slugs(vs)["select"], ["z", "x"])  # wraps round, never z twice

    def test_tier_with_one_or_no_orderable(self):  # AC23
        vs = self.vs([("a", "classic", "binnenkort", True), ("b", "classic", "beschikbaar", False),
                      ("c", "classic", "binnenkort", True), ("d", "exclusive", "binnenkort", True)])
        self.assertEqual(self.slugs(vs), {"classic": ["b"], "select": [], "exclusive": []})

    def test_real_data(self):  # the initial picks (decisions log 17 Dec)
        chosen = b.featured_for_home(wrap(varieties()))
        for tier, vs in chosen.items():
            self.assertTrue(all(v.status in ("beschikbaar", "beperkt") for v in vs), tier)
        self.assertEqual([v.slug for v in chosen["classic"]], ["blanco-mush", "prince-mush"])
        self.assertEqual([v.slug for v in chosen["select"]], ["azurri-mush", "king-mush"])
        self.assertEqual(chosen["exclusive"], [])  # every Exclusive variety is binnenkort for now


class Catalogue(unittest.TestCase):
    """S7: varieties.json per AD21."""

    def test_every_variety_has_the_catalogue_fields(self):  # AD21, R4, R16a
        vs = varieties()
        for v in vs:
            for k in b.VARIETY_KEYS:
                self.assertIn(k, v, v["slug"])
            self.assertIn(v["status"], b.STATUSES)
            self.assertIn(v["tier"], b.TIERS)
        self.assertEqual(len({v["slug"] for v in vs}), len(vs))

    def test_lion_is_hericium_and_royal_is_gone(self):  # R16a, decisions log
        by_name = {v["sales_name"]: v for v in varieties()}
        self.assertEqual(by_name["Lion Mush"]["latin"], "Hericium erinaceus")
        for gone in ("Royal Mush", "Tasty Mush", "Black Pearl Mush"):
            self.assertNotIn(gone, by_name)


class ProductPages(unittest.TestCase):
    """S8: builds into a temp dir from a temp copy of the data."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "docs"
        b.build(base="/", out=cls.out)
        cls.vs = varieties()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def page(self, slug):
        return (self.out / "zwammen" / slug / "index.html").read_text(encoding="utf-8")

    def main(self, html):
        return html.split('<main id="inhoud">', 1)[1].split("</main>", 1)[0]

    def first(self, status):
        return next(v for v in self.vs if v["status"] == status)

    def test_one_page_per_variety(self):  # R4: every variety, orderable or not
        for v in self.vs:
            html = self.page(v["slug"])
            self.assertIn('data-template="product"', html, v["slug"])
            self.assertIn(f"<h1 id=\"pd-title\">{v['sales_name']}</h1>", html, v["slug"])
            self.assertIn(f'data-status="{v["status"]}"', html)

    def test_binnenkort_page(self):  # AC3, R12a
        for v in [v for v in self.vs if v["status"] == "binnenkort"]:
            main = self.main(self.page(v["slug"]))
            self.assertIn("Binnenkort", main, v["slug"])
            self.assertNotIn("€", main, v["slug"])
            self.assertNotIn("data-preorder-toggle", main, v["slug"])
            self.assertIn('id="form-laat-me-weten"', main, v["slug"])
            self.assertIn("action=\"mailto:info@gromush.be?subject=Laat%20me%20weten%3A%20"
                          + v["sales_name"].replace(" ", "%20") + '"', main, v["slug"])

    def test_status_note_shows(self):  # AC3: with its start season if set
        v = next(v for v in self.vs if v.get("status_note"))
        self.assertIn(f"Binnenkort · {v['status_note']}", self.page(v["slug"]))

    def test_orderable_page(self):  # R4, R6
        for v in [v for v in self.vs if v["status"] in ("beschikbaar", "beperkt")]:
            main = self.main(self.page(v["slug"]))
            incl = b.euro(b.consumer_price(v["price_kg_excl"], 6))
            self.assertIn(f'{incl}</span> per kg <span class="pd-price-vat">incl. btw', main, v["slug"])
            self.assertIn(f"{b.euro(v['price_kg_excl'])} per kg excl. btw", main, v["slug"])
            self.assertIn(f'data-preorder-toggle data-slug="{v["slug"]}"', main)
            self.assertIn(">Zet op mijn pre-order<", main)
            self.assertNotIn('id="form-laat-me-weten"', main)
            for season in v["season"].values():
                self.assertIn(season, main)
            # consumer price first (R6)
            self.assertLess(main.index("incl. btw"), main.index("excl. btw"))

    def test_every_euro_amount_is_labelled(self):  # AC4 on product pages
        for v in self.vs:
            text = re.sub(r"<[^>]+>", "", self.main(self.page(v["slug"])))
            for m in re.finditer(r"€\s?\d[\d.,]*", text):
                self.assertRegex(text[m.end():m.end() + 30], r"(incl|excl)\. btw", f"{v['slug']}: {m.group(0)}")

    def test_niet_rauw_on_every_product_page_and_in_de_keuken(self):  # AC19, R16d
        for v in self.vs:
            html = self.page(v["slug"])
            self.assertIn("niet rauw", html.lower(), v["slug"])
            self.assertEqual(html.count("data-raw-note"), 1, v["slug"])
        keuken = (self.out / "in-de-keuken" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(self.main(keuken).lower().count("niet rauw"), 1)

    def test_origin_says_lokaal_gekweekt(self):  # R16c
        for v in self.vs:
            html = self.page(v["slug"])
            self.assertIn("Lokaal gekweekt door GroMush", html, v["slug"])
            if v["growing"] != ["binnen"]:
                self.assertNotIn("Lokaal gekweekt door GroMush in Knokke-Heist", html, v["slug"])

    def test_former_urls_are_301s_without_a_page(self):  # R2, AD25 (v2 S8: real redirects)
        redirects = (self.out / "_redirects").read_text(encoding="utf-8").splitlines()
        sitemap = (self.out / "sitemap.xml").read_text(encoding="utf-8")
        moved = [(old, v["slug"]) for v in self.vs for old in v.get("former_slugs", [])]
        self.assertEqual(len(moved), 7)  # +azure-mush → azurri-mush (17 Dec)
        for old, new in moved:
            self.assertIn(f"/zwammen/{old}/ /zwammen/{new}/ 301", redirects)
            self.assertIn(f"/zwammen/{old} /zwammen/{new}/ 301", redirects)
            self.assertFalse((self.out / "zwammen" / old).exists(), old)
            self.assertNotIn(f"/zwammen/{old}/", sitemap)

    def test_every_product_is_in_the_sitemap_and_linked_from_zwammen(self):  # R7 depth
        sitemap = (self.out / "sitemap.xml").read_text(encoding="utf-8")
        zwammen = (self.out / "zwammen" / "index.html").read_text(encoding="utf-8")
        for v in self.vs:
            self.assertIn(f"https://gromush.be/zwammen/{v['slug']}/", sitemap)
            self.assertIn(f'href="/zwammen/{v["slug"]}/"', zwammen)

    def test_product_jsonld_without_offer(self):  # AD18
        html = self.page(self.first("beschikbaar")["slug"])
        jsonld = html.split('"@type": "Product"', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("offers", jsonld)
        self.assertNotIn("price", jsonld.lower())


class BuildFailures(unittest.TestCase):
    """S7: the build refuses incomplete catalogue data."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.data = self.tmp / "data"
        shutil.copytree(b.DATA, self.data)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, fn):
        path = self.data / "varieties.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        fn(value)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def test_missing_required_field_fails(self):
        for key in b.VARIETY_KEYS:
            with self.subTest(key=key):
                self.tearDown()
                self.setUp()
                self.edit(lambda vs: vs[3].pop(key))
                with self.assertRaisesRegex(b.BuildError, rf"misses {key}"):
                    b.load_data(self.data)

    def test_unknown_status_fails(self):  # R4
        self.edit(lambda vs: vs[0].update(status="vanaf 2027"))
        with self.assertRaisesRegex(b.BuildError, "status 'vanaf 2027' is not one of"):
            b.load_data(self.data)

    def test_price_must_be_a_whole_positive_number(self):
        self.edit(lambda vs: vs[0].update(price_kg_excl="21"))
        with self.assertRaisesRegex(b.BuildError, "price_kg_excl must be a positive whole number"):
            b.load_data(self.data)

    def test_missing_copy_fails(self):
        (self.data / "copy" / "lion-mush.json").unlink()
        with self.assertRaisesRegex(b.BuildError, "lion-mush has no product copy"):
            b.load_data(self.data)

    def test_three_featured_in_a_tier_fails(self):  # AC23
        self.edit(lambda vs: [v.update(featured=True) for v in vs if v["tier"] == "select"][:0] or
                  [v.update(featured=True) for v in [w for w in vs if w["tier"] == "select"][:3]])
        with self.assertRaisesRegex(b.BuildError, r"select has \d+ featured varieties"):
            b.load_data(self.data)

    def test_former_slug_cannot_be_a_current_slug(self):
        self.edit(lambda vs: vs[0].update(former_slugs=[vs[1]["slug"]]))
        with self.assertRaisesRegex(b.BuildError, "is also a current slug"):
            b.load_data(self.data)


if __name__ == "__main__":
    unittest.main()
