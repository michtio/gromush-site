"""v2 S14: the Inspiratie hub, Lekker gezond, De paddenstoel, Voedselbos, Buitenkweek and Binnenkweek per Anthony's
10 Dec doc (PRD R3, R16, R18 roots, R22, R1; A7). The S14 gate: the nutrition table test (one unit per nutrient, a
source line naming every food's FDC record, on every page of the built site) and the roots in reduced motion (the CSS
side here; the browser side is tools/roots.js). Run: python3 -I -m unittest discover -s src/gen/tests"""
import copy
import html as html_lib
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gen import build as b  # noqa: E402

UNITS = ("kcal", "g", "mg", "µg")


def text(html):
    return html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))).strip()


class Content(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "docs"
        b.build(base="/", out=cls.out)
        cls.pages = {"/" + p.parent.relative_to(cls.out).as_posix().strip(".").strip("/") + "/": p.read_text(encoding="utf-8")
                     for p in cls.out.rglob("index.html")}
        cls.pages = {k.replace("//", "/"): v for k, v in cls.pages.items()}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def main(self, path):
        return self.pages[path].split('<main id="inhoud">', 1)[1].split("</main>", 1)[0]

    # ---------- R16: nutrition tables ----------
    def test_r16_every_nutrition_table_has_one_unit_per_nutrient_and_a_source(self):
        units_by_label, tables = {}, 0
        for path, html in self.pages.items():
            for fig in re.findall(r'<figure class="[^"]*\bnutri\b[^"]*">(.*?)</figure>', html, re.S):
                tables += 1
                foods = re.findall(r'<th scope="col">([^<]+)</th>', fig)
                rows = re.findall(r'<tr><th scope="row">([^<]+)</th>((?:<td>[^<]*</td>)+)</tr>', fig)
                self.assertTrue(foods and rows, path)
                for label, cells in rows:
                    m = re.fullmatch(r"(.+) \((kcal|g|mg|µg)\)", label)
                    self.assertIsNotNone(m, f"{path}: row {label!r} has no unit")
                    self.assertEqual(units_by_label.setdefault(m.group(1), m.group(2)), m.group(2),
                                     f"{path}: {m.group(1)} in two units")
                    values = re.findall(r"<td>([^<]*)</td>", cells)
                    self.assertEqual(len(values), len(foods), f"{path}: {label}")
                    for v in values:
                        self.assertRegex(v, r"^\d+(?:,\d+)?$", f"{path}: {label} value {v!r}")
                source = re.search(r'<figcaption class="[^"]*\bnutri-source\b[^"]*">([^<]+)</figcaption>', fig)
                self.assertIsNotNone(source, f"{path}: nutrition table without a source line")
                self.assertTrue(source.group(1).startswith("Bron: USDA FoodData Central"), path)
                self.assertEqual(len(re.findall(r"\(FDC \d+\)", source.group(1))), len(foods), path)
        self.assertGreaterEqual(tables, 2)  # the homepage and Lekker gezond

    def test_r16_no_unit_table_outside_the_nutrition_partial(self):
        for path, html in self.pages.items():
            for table in re.findall(r"<table\b[^>]*>.*?</table>", html, re.S):
                if re.search(r"\((?:kcal|mg|µg)\)|\bper 100\s?g", table):
                    self.assertIn("nutri-table", table.split(">", 1)[0], f"{path}: a nutrition table not from nutrition.json")

    def test_r16_lekker_gezond_table_and_no_claims(self):
        main = self.main("/inspiratie/lekker-gezond/")
        t = text(main)
        self.assertIn("Oesterzwam: per 100 gram, rauw", t)
        self.assertIn("Bron: USDA FoodData Central, SR Legacy (2019): Mushrooms, oyster, raw (FDC 168580).", t)
        self.assertEqual(len(re.findall(r'<tr><th scope="row">', main)), 11)
        for claim in ("antioxidant", "bioactie", "voedzaam", "waardevolle aanvulling", "interessante voedingswaarde",
                      "plantaardig", "boordevol", "superfood", "functionele", "hartvriendelijk", "bron van"):
            self.assertNotIn(claim, t.lower(), claim)

    def test_r16_nutrition_data_is_validated(self):
        data = json.loads((b.DATA / "nutrition.json").read_text(encoding="utf-8"))

        def problems(edit):
            d = copy.deepcopy(data)
            edit(d)
            return b.validate_nutrition(b.wrap(d))
        self.assertEqual(problems(lambda d: None), [])
        self.assertTrue(problems(lambda d: d["nutrients"]["vet"].update(unit="gram")))
        self.assertTrue(problems(lambda d: d["foods"]["kipfilet"]["values"].pop("vet")))
        self.assertTrue(problems(lambda d: d["foods"]["oesterzwam"].pop("fdc")))
        self.assertTrue(problems(lambda d: d.update(source="")))
        self.assertTrue(problems(lambda d: d["tables"]["home"]["nutrients"].append("suiker")))

    # ---------- R3: the hub ----------
    def test_r3_hub_serves_at_inspiratie_and_links_every_topic(self):
        html = self.pages["/inspiratie/"]
        self.assertNotIn('http-equiv="refresh"', html)
        self.assertIn('<link rel="canonical" href="https://gromush.be/inspiratie/">', html)
        main = self.main("/inspiratie/")
        for path in ("/inspiratie/lekker-gezond/", "/in-de-keuken/", "/zwammen/", "/inspiratie/de-paddenstoel/",
                     "/kwekerij/voedselbos/", "/voor-wie/thuis/"):
            self.assertIn(f'href="{path}"', main, path)
            self.assertIn(path, self.pages, path)
        sitemap = (self.out / "sitemap.xml").read_text(encoding="utf-8")
        for path in ("/inspiratie/", "/inspiratie/lekker-gezond/", "/inspiratie/de-paddenstoel/", "/kwekerij/voedselbos/"):
            self.assertIn(f"https://gromush.be{path}", sitemap)
        redirects = (self.out / "_redirects").read_text(encoding="utf-8")
        self.assertNotRegex(redirects, r"(?m)^/inspiratie/? ")

    def test_r16a_names_from_the_catalogue(self):
        hub, padd = text(self.main("/inspiratie/")), text(self.main("/inspiratie/de-paddenstoel/"))
        self.assertNotIn("Royal Mush", hub + padd)
        self.assertIn("Lion Mush", padd)
        self.assertIn("Hericium erinaceus", padd)
        self.assertNotIn("Pleurotus columbinus (binnenkweek)", padd)

    # ---------- R1: navigation ----------
    def test_r1_kwekerij_and_inspiratie_submenus(self):
        header = self.pages["/"].split('<header class="site-header"', 1)[1].split("</header>", 1)[0]

        def submenu(label):
            part = header.split(f'">{label}</a>', 1)[1].split("</ul>", 1)[0]
            return [(h, html_lib.unescape(t)) for h, t in re.findall(r'<li><a href="([^"]+)">([^<]+)', part)]
        self.assertEqual(submenu("Kwekerij"), [("/kwekerij/", "De kweker"), ("/kwekerij/binnenkweek/", "Binnenkweek"),
                                               ("/kwekerij/buitenkweek/", "Buitenkweek"), ("/kwekerij/voedselbos/", "Voedselbos")])
        self.assertEqual(submenu("Inspiratie"), [("/inspiratie/", "Alle inspiratie"), ("/in-de-keuken/", "In de keuken"),
                                                 ("/inspiratie/lekker-gezond/", "Lekker gezond"),
                                                 ("/inspiratie/de-paddenstoel/", "De paddenstoel")])

    # ---------- A7, R22: outdoor growing is today ----------
    def test_a7_no_page_calls_outdoor_growing_a_plan(self):
        for path, html in self.pages.items():
            body = text(html.split("<body", 1)[1])
            for line in ("gepland voor 2027", "nog een plan", "nog geen kwekerij"):
                self.assertNotIn(line, body, path)

    def test_r22_buitenkweek_per_the_10_dec_doc(self):
        main = self.main("/kwekerij/buitenkweek/")
        hero = main.split('data-section="hero"', 1)[1].split("</section>", 1)[0]
        self.assertIn("hangende-stammen-400.avif", hero)  # block 1: his photo (OQ24)
        order = re.findall(r'data-section="([a-z]+)"', main)
        self.assertEqual(order, ["hero", "voedselbos", "methode", "kringloop", "soorten", "interesse"])
        t = text(main)
        self.assertIn("Van binnenkweek naar buitenleven.", t)
        self.assertIn("Beuk, eik, berk, wilg en populier vormen de basis voor nieuwe teeltmogelijkheden op boomstammen.", t)
        self.assertIn("Van emmer naar paddenstoelenbed. Van boomstam naar voedselbos. Samen bouwen we aan een levend ecosysteem.", t)
        self.assertIn("Soorten voor later.", t)
        self.assertIn('id="form-interesse-buitenkweek"', main)
        self.assertIn('action="mailto:info@gromush.be?subject=Interesse%20buitenkweek"', main)

    def test_r4_later_species_follow_the_catalogue(self):
        later = [v for v in b.catalogue(b.load_data().varieties) if list(v.growing) == ["buiten"] and not b.orderable(v)]
        self.assertTrue(later)
        for path in ("/kwekerij/buitenkweek/", "/kwekerij/voedselbos/"):
            main = self.main(path)
            row = main.split('<ul class="bk-species-list">', 1)[1].split("</ul>", 1)[0]
            self.assertEqual(re.findall(r'<a href="/zwammen/([a-z0-9-]+)/">', row), [v.slug for v in later], path)
            self.assertNotIn("€", row)

    def test_r22_thuis_links_the_new_pages(self):
        main = self.main("/voor-wie/thuis/")
        self.assertIn('id="voedselbos"', main)
        self.assertIn('href="#voedselbos"', main)  # the note item the pen strike watches (R17)
        self.assertIn('href="/kwekerij/voedselbos/"', main)
        self.assertIn('href="/inspiratie/de-paddenstoel/"', main)

    # ---------- R18: the roots ----------
    def test_r18_roots_markup_and_script(self):
        html = self.pages["/kwekerij/voedselbos/"]
        fig = html.split('<figure class="roots" data-roots>', 1)[1].split("</figure>", 1)[0]
        self.assertIn('<svg class="roots-svg" viewBox="0 0 800 420" aria-hidden="true" focusable="false">', fig)
        grow = re.findall(r'<path class="roots-(?:root|hypha)" [^>]*pathLength="1"', fig)
        self.assertGreaterEqual(len(grow), 20)
        self.assertIn('<figcaption class="roots-caption">', fig)
        self.assertNotIn("is-grown", html)  # drawn by js/roots.js, never in the HTML
        self.assertIn('<script src="/js/roots.js" defer></script>', html)

    def test_r18_roots_reduced_motion_css(self):
        """The undrawn start state exists only with motion allowed and JS on; under reduced motion no transition."""
        css = (b.STATIC / "css" / "natuur.css").read_text(encoding="utf-8")
        hidden = re.findall(r"([^{}]*)\{[^{}]*stroke-dashoffset:1[;}]", css)
        self.assertTrue(hidden)
        no_pref = css.split("@media (prefers-reduced-motion:no-preference){", 1)[1].split("\n}", 1)[0]
        for sel in hidden:
            self.assertIn(sel.strip(), no_pref)
            self.assertIn(".js .roots:not(.is-grown)", sel)
        reduce = css.split("@media (prefers-reduced-motion:reduce){", 1)[1].split("\n}", 1)[0]
        self.assertIn(".roots-root,.roots-hypha,.roots-meet circle{transition:none}", reduce)
        js = (b.STATIC / "js" / "roots.js").read_text(encoding="utf-8")
        self.assertIn("prefers-reduced-motion: reduce", js)


if __name__ == "__main__":
    unittest.main()
