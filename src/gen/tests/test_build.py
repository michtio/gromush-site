"""Unit tests for the generator: base-path helpers, data rules, flags, routes, a full build.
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
from gen.template import wrap  # noqa: E402

SITE = wrap({"origin": "https://michtio.github.io", "strings": {"skip_link": "Ga naar inhoud"}})
IMAGES = wrap([
    {"id": "logo", "source": "src/static/img/logo-gromush.png", "width": 264, "height": 132, "alt": "GroMush"},
    {"id": "nog-geen-alt", "source": "src/static/img/x.png", "width": 1, "height": 1, "alt": None},
    {"id": "pijplijn", "source": ".impeccable/x.webp", "width": 1, "height": 1, "alt": "x"},
])


class Urls(unittest.TestCase):
    def test_url_under_subpath(self):
        h = b.make_helpers(SITE, "/gromush-site/", IMAGES)
        self.assertEqual(h["url"]("/"), "/gromush-site/")
        self.assertEqual(h["url"]("/zwammen/gele-oesterzwam/"), "/gromush-site/zwammen/gele-oesterzwam/")
        self.assertEqual(h["url"]("/proefbox/?soort=blauwe#formulier"), "/gromush-site/proefbox/?soort=blauwe#formulier")

    def test_url_at_domain_root(self):
        h = b.make_helpers(SITE, "/", IMAGES)
        self.assertEqual(h["url"]("/"), "/")
        self.assertEqual(h["url"]("/zwammen/"), "/zwammen/")

    def test_base_is_normalized(self):
        for given in ("gromush-site", "/gromush-site", "gromush-site/", "/gromush-site/"):
            self.assertEqual(b.normalize_base(given), "/gromush-site/")
        self.assertEqual(b.normalize_base("/"), "/")

    def test_url_rejects_relative_and_protocol_relative(self):
        h = b.make_helpers(SITE, "/", IMAGES)
        for bad in ("zwammen/", "//cdn.example/x", "https://x.be/"):
            with self.assertRaises(ValueError):
                h["url"](bad)

    def test_abs_url_both_bases(self):
        self.assertEqual(b.make_helpers(SITE, "/gromush-site/", IMAGES)["abs_url"]("/zwammen/"),
                         "https://michtio.github.io/gromush-site/zwammen/")
        self.assertEqual(b.make_helpers(SITE, "/", IMAGES)["abs_url"]("/zwammen/"), "https://michtio.github.io/zwammen/")

    def test_t_and_missing_string(self):
        h = b.make_helpers(SITE, "/", IMAGES)
        self.assertEqual(h["t"]("skip_link"), "Ga naar inhoud")
        with self.assertRaises(KeyError):
            h["t"]("bestaat-niet")

    def test_picture_uses_rendered_files(self):  # S3: real picture(), the details are in test_picture.py
        h = b.make_helpers(SITE, "/gromush-site/", IMAGES)
        out = h["picture"]("logo")
        self.assertTrue(out.startswith("<picture>"))
        self.assertIn('src="/gromush-site/img/r/logo-264.png"', out)
        self.assertIn('alt="GroMush"', out)
        self.assertIn('width="264" height="132"', out)
        with self.assertRaises(ValueError):
            h["picture"]("nog-geen-alt")
        with self.assertRaises(ValueError):
            h["picture"]("pijplijn")  # not rendered
        with self.assertRaises(KeyError):
            h["picture"]("bestaat-niet")


class DataRules(unittest.TestCase):
    def test_audience_cards_use_anthonys_photos(self):  # v2 R21, AC15 (S2)
        """Each audience card shows the photo Anthony assigned in 'Aanpassing - voor wie pagina' (2026-11-22). Two are
        new in the register; Grootkeukens and Speciaalzaken were already there from his earlier material (the same
        kitchen photo, and the shop photo with its price boards cropped off)."""
        assigned = {"chefs": "doelgroep-chef", "grootkeukens": "grootkeuken-kratten",
                    "speciaalzaken": "speciaalzaak-groenteboer", "thuis": "doelgroep-mushlove"}
        data = b.load_data()
        images = {i.id: i for i in data.images.images}
        self.assertEqual({a.key: a.card.get("image") for a in data.audiences}, assigned)
        for key, image_id in assigned.items():
            self.assertIn(image_id, images, key)
            self.assertTrue(images[image_id].alt, key)
        for image_id in ("doelgroep-chef", "doelgroep-mushlove"):
            self.assertIn("aanpassing-voor-wie-pagina", images[image_id].source)

    def test_real_data_loads_and_validates(self):
        data = b.load_data()
        self.assertEqual(data.site.name, "GroMush")
        self.assertEqual(len(data.varieties), 39)  # v2 S7: Classic 9, Select 12, Exclusive 18
        self.assertEqual(len(b.in_range(data.varieties)), 6)  # the v1 range blocks

    def test_in_range_filters_and_orders(self):
        vs = wrap([{"slug": "b", "in_range": True, "nav_order": 2}, {"slug": "grijze", "in_range": False, "nav_order": 1},
                   {"slug": "a", "in_range": True, "nav_order": 1}])
        self.assertEqual([v.slug for v in b.in_range(vs)], ["a", "b"])

    def test_brand_hits(self):
        self.assertEqual(b.brand_hits("GroMush, info@gromush.be, instagram.com/gromush.be"), [])
        self.assertEqual(b.brand_hits("Gromush GRO MUSH GroMUSH GROmush"), ["Gromush", "GRO MUSH", "GroMUSH", "GROmush"])


class FullBuild(unittest.TestCase):
    """Builds into a temp dir from a temp copy of the data, so the real data and docs/ stay untouched."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.data = self.tmp / "data"
        shutil.copytree(b.DATA, self.data)
        self.out = self.tmp / "docs"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, name, fn):
        path = self.data / f"{name}.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        fn(value)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def run_build(self, base="/gromush-site/"):
        b.build(base=base, out=self.out, data_dir=self.data)
        return (self.out / "index.html").read_text(encoding="utf-8")

    def test_writes_shell_files(self):
        html = self.run_build()
        for rel in (".nojekyll", "404.html", "index.html", "css/site.css", "img/logo-gromush.png"):
            self.assertTrue((self.out / rel).is_file(), rel)
        self.assertIn('class="skip" href="#inhoud"', html)
        self.assertIn('<html lang="nl-BE">', html)

    def test_no_off_base_links_at_either_base(self):
        sub = self.run_build("/gromush-site/")
        self.assertIn('href="/gromush-site/css/site.css"', sub)
        self.assertNotIn('href="/css', sub)
        root = self.run_build("/")
        self.assertNotIn("/gromush-site/", root)
        self.assertIn('href="/css/site.css"', root)
        self.assertIn('<link rel="canonical" href="https://gromush.be/">', root)

    def test_taste_words_change_once_shows_on_page(self):  # AC6 at S1 scope
        self.edit("varieties", lambda vs: vs[0].update(taste_words=["Proefwoord", "twee", "drie"]))
        self.assertIn("Proefwoord · twee · drie", self.run_build())

    def test_out_of_range_variety_disappears(self):  # R17 at S1 scope
        self.edit("varieties", lambda vs: [v.update(in_range=False) for v in vs if v.get("key") == "grijze"])
        self.assertNotIn("Grijze oesterzwam", self.run_build())

    def test_phone_flag(self):  # AC5
        self.assertIn('href="tel:', self.run_build())
        self.edit("flags", lambda f: f.update(phone_published=False))
        html = self.run_build()
        self.assertNotIn("tel:", html)
        self.assertNotIn("wa.me", html)

    def test_nav_from_data(self):  # S4: R5, R6, AD19; v2 S3: R1 (seven items in order)
        html = self.run_build()
        header = html.split('<header class="site-header"', 1)[1].split("</header>", 1)[0]
        top = re.findall(r'<a class="nav-link" href="[^"]*"[^>]*>([^<]+)(?:<span class="nav-count".*?</span></span>)?</a>', header)
        self.assertEqual(top, ["Zwammen", "Voor wie", "Inspiratie", "Bestel", "Kwekerij", "Verkooppunten", "Contact"])
        for label in ("Alle zwammen", "Thuis &amp; MushLove", "In de keuken", "ProefBox", "De kweker",
                      "Binnenkweek", "Buitenkweek", "Adopteer", "Polderveld", "Regio’s"):
            self.assertIn(f">{label}</a>", header)
        self.assertIn('href="/gromush-site/bestel/">Bestel<span class="nav-count" data-preorder-count', header)  # v2 S9
        bestel = header.split('>Bestel<span', 1)[1].split("</ul>", 1)[0]  # v2 S9, S12, R1: Pre-order, Horeca, ProefBox, Adopteer
        self.assertEqual(re.findall(r'<li><a href="([^"]+)"', bestel),
                         ["/gromush-site/bestel/", "/gromush-site/bestel/horeca/", "/gromush-site/proefbox/",
                          "/gromush-site/bestel/adopteer/"])
        self.assertNotIn("/kwekerij/adopteer/", header)
        self.assertIn('<a class="btn-cta" href="/gromush-site/proefbox/">ProefBox</a>', header)
        self.assertEqual(header.count('class="nav-item'), 7)
        self.assertEqual(header.count('class="sub-toggle"'), 6)
        zwammen = header.split('>Zwammen</a>', 1)[1].split("</ul>", 1)[0]  # v2 S11, R5: the tier pages
        self.assertEqual(re.findall(r'<li><a href="([^"]+)"', zwammen),
                         ["/gromush-site/zwammen/", "/gromush-site/zwammen/classic/", "/gromush-site/zwammen/select/",
                          "/gromush-site/zwammen/exclusive/"])

    def test_nav_rules(self):  # R5, R6; v2 R1: at most seven items
        self.edit("nav", lambda n: n["main"].append({"label": "X", "path": "/x/"}))
        with self.assertRaisesRegex(b.BuildError, "8 items.*R1"):
            self.run_build()
        shutil.copy(b.DATA / "nav.json", self.data / "nav.json")
        for label in ("ChefBox", "Gratis ProefBox"):  # R5; v2 R13: the box is paid, the v1 label is refused
            shutil.copy(b.DATA / "nav.json", self.data / "nav.json")
            self.edit("nav", lambda n: n["cta"].update(label=label))
            with self.assertRaisesRegex(b.BuildError, "R5"):
                self.run_build()

    def test_footer_r9(self):  # R9 from site.json, towns.json and nav.json
        html = self.run_build()
        footer = html.split('<footer class="footer">', 1)[1].split("</footer>", 1)[0]
        for needle in ('href="mailto:info@gromush.be"', 'href="tel:+32499242359"', 'href="https://wa.me/32499242359"',
                       "Westkapelle", 'href="https://www.instagram.com/gromush.be/"',
                       'href="https://www.facebook.com/profile.php?id=61590322125848"',
                       'href="/gromush-site/privacy/"', 'href="/gromush-site/cookies/"', 'href="/gromush-site/voorwaarden/"',
                       'href="/gromush-site/verkooppunten/blankenberge/"', 'href="/gromush-site/bestel/adopteer/"'):
            self.assertIn(needle, footer)
        self.assertNotIn("61594707453474", footer)  # the MushLove page belongs on Thuis (S14), not the footer

    def test_promo_never_on_proefbox_or_contact(self):  # R35 template condition (AD15)
        tpl = self.tmp / "templates"
        shutil.copytree(b.TEMPLATES, tpl)
        page = ('{% extends "layouts/base.html" %}{% block title %}{{ page.path }} · GroMush{% endblock %}'
                '{% block description %}Testpagina {{ page.path }}.{% endblock %}{% block main %}<p>x</p>{% endblock %}')
        for slug in ("proefbox", "contact", "voor-wie/thuis-test"):
            (tpl / "pages" / slug).mkdir()
            (tpl / "pages" / slug / "index.html").write_text(page)
        b.build(base="/gromush-site/", out=self.out, data_dir=self.data, templates=tpl)
        read = lambda rel: (self.out / rel).read_text(encoding="utf-8")
        self.assertIn('<dialog class="promo" id="promo"', read("index.html"))
        self.assertIn('<dialog class="promo" id="promo"', read("voor-wie/thuis-test/index.html"))
        self.assertIn('data-never-on="/gromush-site/proefbox/ /gromush-site/voor-wie/thuis/ /gromush-site/contact/ /gromush-site/voor-wie/grootkeukens/ /gromush-site/voor-wie/speciaalzaken/ /gromush-site/privacy/ /gromush-site/cookies/ /gromush-site/voorwaarden/"', read("index.html"))
        for rel in ("proefbox/index.html", "contact/index.html"):
            self.assertNotIn('id="promo"', read(rel), rel)
            self.assertIn("/js/site.js", read(rel))
        self.assertNotRegex(read("index.html").split('id="promo"', 1)[1].split("</dialog>", 1)[0], "(?i)chef ?box")

    def test_flags_must_be_booleans(self):
        self.edit("flags", lambda f: f.update(startup_phase="ja"))
        with self.assertRaisesRegex(b.BuildError, "startup_phase"):
            self.run_build()

    def test_wrong_brand_spelling_in_data_fails(self):  # R1
        self.edit("site", lambda s: s.update(baseline="Gromush kweekt."))
        with self.assertRaisesRegex(b.BuildError, "R1"):
            self.run_build()

    def test_three_taste_words_required(self):  # R4
        self.edit("varieties", lambda vs: vs[0].update(taste_words=["een", "twee"]))
        with self.assertRaisesRegex(b.BuildError, "three taste words"):
            self.run_build()

    def test_refuses_foreign_out_dir(self):
        self.out.mkdir()
        (self.out / "iets.html").write_text("niet van ons")
        with self.assertRaisesRegex(b.BuildError, "refusing"):
            self.run_build()

    def test_routes_follow_url_scheme(self):
        paths = {path for _, _, path in b.routes()}
        self.assertIn("/", paths)
        self.assertIn("/404.html", paths)
        self.assertIn("/_dev/componenten/", paths)
        for p in paths - {"/404.html"}:
            if p.startswith(b.DEV_PREFIX):  # only the explicit /_dev/ segment may break the slug rule
                p = "/" + p[len(b.DEV_PREFIX):]
            self.assertRegex(p, b.PAGE_PATH)

    def test_underscore_only_allowed_as_dev_prefix(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "pages" / "_geheim").mkdir(parents=True)
            (tmp / "pages" / "_geheim" / "index.html").write_text("x")
            with self.assertRaisesRegex(b.BuildError, "URL scheme"):
                b.routes(tmp)
            shutil.rmtree(tmp / "pages" / "_geheim")
            (tmp / "pages" / "_dev" / "Fout").mkdir(parents=True)
            (tmp / "pages" / "_dev" / "Fout" / "index.html").write_text("x")
            with self.assertRaisesRegex(b.BuildError, "URL scheme"):
                b.routes(tmp)
        finally:
            shutil.rmtree(tmp)

    def test_dev_page_is_noindex(self):
        b.build(base="/gromush-site/", out=self.out, data_dir=self.data)
        html = (self.out / "_dev" / "componenten" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<meta name="robots" content="noindex', html)


    def test_every_v1_url_lands_on_a_v2_page(self):  # v2 R2, AC2 (S3, AD25)
        """Every URL of the v1 sitemap (fixture v1_urls.txt, taken from docs/sitemap.xml before S3) is a v2 page in
        the sitemap, or a noindex forward page whose refresh and canonical point at one; the sitemap holds no
        forward path."""
        b.build(base="/gromush-site/", out=self.out, data_dir=self.data)
        origin = "https://gromush.be/gromush-site"
        sitemap = set(re.findall(r"<loc>([^<]+)</loc>", (self.out / "sitemap.xml").read_text(encoding="utf-8")))
        v1 = [line.strip() for line in (Path(__file__).parent / "v1_urls.txt").read_text().splitlines() if line.strip()]
        self.assertEqual(len(v1), 29)
        forwards = moved = 0
        redirects = (self.out / "_redirects").read_text(encoding="utf-8").splitlines()
        for path in v1:
            three01 = [line.split()[1] for line in redirects if line.split()[0] == "/gromush-site" + path]
            if three01 and not (self.out / path.lstrip("/") / "index.html").exists():
                # v2 S8: a moved product URL is a real 301 only (varieties.json former_slugs)
                moved += 1
                self.assertIn("https://gromush.be" + three01[0], sitemap, f"{path} 301s to {three01[0]}, not a v2 page")
                self.assertNotIn(origin + path, sitemap, path)
                continue
            html = (self.out / path.lstrip("/") / "index.html").read_text(encoding="utf-8")
            refresh = re.search(r'<meta http-equiv="refresh" content="0; url=/gromush-site(/[^"]*)">', html)
            if refresh is None:
                self.assertIn(origin + path, sitemap, path)
                continue
            forwards += 1
            target = refresh.group(1)
            self.assertIn('<meta name="robots" content="noindex">', html, path)
            self.assertIn(f'<link rel="canonical" href="{origin}{target}">', html, path)
            self.assertIn(f'<a href="/gromush-site{target}">', html, path)
            self.assertIn(origin + target, sitemap, f"{path} forwards to {target}, not a v2 sitemap page")
            self.assertNotIn(origin + path, sitemap, path)
            self.assertNotIn('http-equiv="refresh"', (self.out / target.lstrip("/") / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(forwards, 10)  # ons-verhaal (4), leveringsregio (6); v2 S14: /inspiratie/ is the hub again (R3)
        self.assertEqual(moved, 6)  # the six v1 product pages (v2 S8: /zwammen/<sales-name>/)
        self.assertFalse([u for u in sitemap if re.search(r"/(?:ons-verhaal|leveringsregio)/", u)])

    def test_audience_checklist_strike_hooks(self):  # v2 R17, AD24 (S1)
        """Every question on the four audience notes links to an element of the same page (the pen strike watches its
        section), the list carries data-strike, strike.js is loaded, and nothing is struck in the HTML (no JS: unstruck)."""
        b.build(base="/gromush-site/", out=self.out, data_dir=self.data)
        for slug in ("chefs", "grootkeukens", "speciaalzaken", "thuis"):
            html = (self.out / "voor-wie" / slug / "index.html").read_text(encoding="utf-8")
            note = re.search(r'<ul class="aud-questions" data-strike>(.*?)</ul>', html, re.S)
            self.assertIsNotNone(note, slug)
            anchors = re.findall(r'<a href="#([^"]+)">', note.group(1))
            self.assertEqual(len(anchors), note.group(1).count("<li>"), f"{slug}: a question without a target")
            for anchor in anchors:
                self.assertIn(f'id="{anchor}"', html, f"{slug}: #{anchor} is not on the page")
            self.assertIn('<script src="/gromush-site/js/strike.js" defer></script>', html, slug)
            self.assertNotIn("is-struck", html, slug)
            self.assertNotIn("strike-svg", html, slug)

    def test_forward_target_must_be_built(self):  # v2 R2: a redirect to a page that does not exist fails the build
        self.edit("redirects", lambda r: r["redirects"].append({"from": "/oud/", "to": "/bestaat-niet/", "label": "X"}))
        with self.assertRaisesRegex(b.BuildError, "forward target /bestaat-niet/"):
            self.run_build()


if __name__ == "__main__":
    unittest.main()
