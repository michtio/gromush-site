"""v2 S9: the Bestel pre-order (PRD R1, R2, R9, R9a, R10, R11, R12, R20; plan AD22, AD23). The round computation
across both DST changes and February (plan S9 gate), the Bestel page as built (AC6 fields, AC18, R12 copy, prices
incl. btw), the product page toggle, the Adopteer move (R2: forward page and 301) and the privacy lines (R20).
The browser side (AC6 to AC9, AC18, no-JS) is tools/func_preorder.py. Run: python3 -I -m unittest discover -s src/gen/tests"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gen import build as b  # noqa: E402
from gen.template import wrap  # noqa: E402

RULE = wrap({"type": "semi_monthly", "close_days": [15, 30], "close_time": "23:59", "timezone": "Europe/Brussels"})
NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)  # the build's clock in the page tests


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


def closes(now, n=2):
    return [c.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M") for c in b.next_closes(RULE, now, n)]


class Rounds(unittest.TestCase):
    """AD23: rounds close on the 15th and the 30th at 23:59 Brussels time; February on its last day."""

    def test_spring_forward(self):  # last Sunday of March 2027 (28 Mar): 15 Mar is CET, 30 Mar CEST
        self.assertEqual(closes(utc(2027, 3, 10)), ["2027-03-15 22:59", "2027-03-30 21:59"])
        self.assertEqual(closes(utc(2027, 3, 28, 0, 30)), ["2027-03-30 21:59", "2027-04-15 21:59"])

    def test_fall_back(self):  # last Sunday of October 2026 (25 Oct): 15 Oct is CEST, 30 Oct CET
        self.assertEqual(closes(utc(2026, 10, 1)), ["2026-10-15 21:59", "2026-10-30 22:59"])
        self.assertEqual(closes(utc(2026, 10, 25, 0, 30)), ["2026-10-30 22:59", "2026-11-15 22:59"])

    def test_wall_clock_stays_2359(self):
        for c in b.next_closes(RULE, utc(2026, 1, 1), 24):
            self.assertEqual((c.hour, c.minute), (23, 59))

    def test_february_closes_on_its_last_day(self):
        self.assertEqual(closes(utc(2027, 2, 16)), ["2027-02-28 22:59", "2027-03-15 22:59"])
        self.assertEqual(closes(utc(2028, 2, 16)), ["2028-02-29 22:59", "2028-03-15 22:59"])  # leap year

    def test_strictly_after_now_and_over_the_year_end(self):
        self.assertEqual(closes(utc(2026, 12, 30, 22, 59)), ["2027-01-15 22:59", "2027-01-30 22:59"])
        self.assertEqual(closes(utc(2026, 12, 30, 22, 58)), ["2026-12-30 22:59", "2027-01-15 22:59"])

    def test_close_day_31_and_duplicates(self):  # a day past the month end falls on its last day, counted once
        rule = wrap({**RULE, "close_days": [30, 31]})
        self.assertEqual([c.day for c in b.next_closes(rule, utc(2027, 2, 1), 3)], [28, 30, 31])

    def test_labels_and_rule_text(self):
        c = b.next_closes(RULE, NOW, 1)[0]
        self.assertEqual(b.close_label(c), "woensdag 30 december 2026")
        self.assertEqual(b.close_label(c, year=False), "woensdag 30 december")
        self.assertEqual(b.round_rule_text(RULE), "Een bestelronde sluit telkens op de 15de en de 30ste van de maand "
                                                  "om 23:59 (in februari op de laatste dag).")
        self.assertEqual([b.ordinal_nl(n) for n in (1, 2, 8, 15, 20, 28, 30)],
                         ["1ste", "2de", "8ste", "15de", "20ste", "28ste", "30ste"])

    def test_bad_rules_fail_validation(self):
        self.assertEqual(b.validate_rounds(RULE), [])
        for bad in ({"close_days": [0, 15]}, {"close_days": []}, {"close_days": [15, 15]}, {"close_time": "24:00"},
                    {"timezone": "Europa/Brussel"}, {"type": "weekly"}):
            self.assertTrue(b.validate_rounds(wrap({**RULE, **bad})), bad)
        self.assertTrue(b.validate_rounds(None))


class BestelPage(unittest.TestCase):
    """The built site with the build clock at NOW."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "docs"
        b.build(base="/", out=cls.out, now=NOW)
        cls.data = b.load_data()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def read(self, path):
        return (self.out / path.strip("/") / "index.html").read_text(encoding="utf-8")

    def main(self, html):
        return html.split('<main id="inhoud">', 1)[1].split("</main>", 1)[0]

    def text(self, html):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))

    def test_ac18_channels_and_links(self):  # R9, R9a
        main = self.main(self.read("/bestel/"))
        self.assertIn("Kanaal 1", main)
        self.assertIn("Vaste afname", main)
        self.assertIn(f'href="{self.data.site.whatsapp}"', main)
        self.assertIn(f'href="{self.data.site.lekker_van_hier.url}"', main)
        # AC18: the vaste-afname channel links to Horeca (S12)
        self.assertTrue((self.out / "bestel" / "horeca" / "index.html").exists())
        self.assertIn('href="/bestel/horeca/"', main)
        self.assertNotIn('href="/contact/?reden=chef-restaurant#formulier"', main)

    def test_vaste_afname_links_to_horeca_once_it_exists(self):  # AC18, R1: has_page()
        tpl = self.tmp / "templates"
        shutil.copytree(b.TEMPLATES, tpl)
        (tpl / "pages" / "bestel" / "horeca.html").write_text(
            '{% extends "layouts/base.html" %}{% block title %}Horeca · GroMush{% endblock %}'
            '{% block description %}Horeca bij GroMush.{% endblock %}{% block main %}<p>x</p>{% endblock %}', encoding="utf-8")
        out = self.tmp / "out-horeca"
        b.build(base="/", out=out, templates=tpl, now=NOW)
        main = self.main((out / "bestel" / "index.html").read_text(encoding="utf-8"))
        self.assertIn('href="/bestel/horeca/"', main)

    def test_r12_copy(self):  # AC6: no promise of automatic confirmation; Anthony confirms; how payment works
        text = self.text(self.main(self.read("/bestel/")))
        for promise in ("bevestiging per e-mail", "bevestiging per mail", "automatisch", "wordt geregistreerd",
                        "ontvang je een bevestiging", "je ontvangt een bevestiging"):
            self.assertNotIn(promise, text.lower())
        self.assertIn("Anthony bevestigt", text)
        self.assertIn("overschrijving of cash", text)

    def test_form_fields_and_native_mailto(self):  # R9, AC6; no-JS: the form posts to mailto
        main = self.main(self.read("/bestel/"))
        form = main.split('<form class="req-form" id="form-preorder"', 1)[1].split("</form>", 1)[0]
        self.assertIn('action="mailto:info@gromush.be?subject=Pre-order"', form)
        self.assertIn('enctype="text/plain"', form)
        for name, required in (("hoeveelheid", True), ("levering", True), ("naam", True), ("email", True),
                               ("tel", False), ("bericht", False)):
            tag = re.search(rf'<(?:input|select|textarea) id="f-{name}"[^>]*>', form).group(0)
            self.assertEqual(" required" in tag, required, name)
        self.assertIn(">Afhalen bij Polderveld (particulieren)</option>", form)  # Anthony, 17 Dec
        self.assertIn(">Persoonlijke levering (zelfstandigen en zaken)</option>", form)
        self.assertNotIn("Een afhaalpunt van Lekker van Hier", form)
        hoeveelheid = form.split('id="f-hoeveelheid"', 1)[1].split("</select>", 1)[0]
        self.assertEqual(re.findall(r'<option value="([^"]+)"', hoeveelheid), ["500 g", "1 kg", "Grotere hoeveelheid"])
        self.assertIn("Minimale bestelling: 500 gram.", self.text(main))
        self.assertIn('data-note-label="Bestelronde"', form)
        self.assertIn('data-note="sluit op woensdag 30 december 2026 om 23:59"', form)

    def test_varieties_grouped_by_tier_only_on_offer(self):  # R9, R4: only beschikbaar/beperkt can be picked
        main = self.main(self.read("/bestel/"))
        pick = main.split("data-preorder-pick>", 1)[1].split('<p class="po-tools"', 1)[0]
        tiers = re.findall(r'<legend class="po-tier-name">([^<]+)</legend>', pick)
        self.assertEqual(tiers, ["Classic", "Select", "Exclusive"])
        offer = [v.slug for v in b.on_offer(self.data.varieties)]
        self.assertEqual(re.findall(r'type="checkbox" name="soorten" value="[^"]+" id="po-([a-z0-9-]+)"', pick), offer)
        for slug in offer:  # each variety links to its product page
            self.assertIn(f'href="/zwammen/{slug}/"', pick)
        self.assertIn("Nu nog geen Exclusive-soorten te bestellen.", pick)  # every Exclusive variety is binnenkort
        self.assertNotIn("solar-mush", pick)

    def test_every_price_includes_vat(self):  # R6, AC4: Bestel is a consumer page
        text = self.text(self.main(self.read("/bestel/")))
        amounts = re.findall(r"€ [\d,]+[^€]{0,20}", text)
        self.assertTrue(amounts)
        for a in amounts:
            self.assertRegex(a, r"^€ [\d,]+ per kg incl\. btw", a)
        self.assertNotIn("excl. btw", text)

    def test_no_js_close_date_and_countdown_markup(self):  # R11, AD23
        main = self.main(self.read("/bestel/"))
        self.assertIn("Bestel nog tot <strong data-cd-date>woensdag 30 december 2026</strong> om 23:59.", main)
        self.assertIn('data-close-days="15,30" data-close-time="23:59" data-tz="Europe/Brussels"', main)
        self.assertRegex(main, r'data-cd-digits aria-hidden="true" hidden')
        self.assertEqual(re.findall(r'data-cd-round="\d">([^<]+)<', main),
                         ["woensdag 30 december", "vrijdag 15 januari", "zaterdag 30 januari"])
        self.assertIn("Een bestelronde sluit telkens op de 15de en de 30ste van de maand om 23:59", main)
        self.assertNotIn("Levering op", main)  # no computed delivery date (OQ18)

    def test_nav_badge_and_script_on_every_page(self):  # R10, AD22
        offer = ",".join(v.slug for v in b.on_offer(self.data.varieties))
        for path in ("/", "/bestel/", "/zwammen/blanco-mush/", "/contact/"):
            html = self.read(path)
            self.assertIn(f'data-preorder-count data-orderable="{offer}" hidden>', html, path)
            self.assertIn('<script src="/js/preorder.js" defer></script>', html, path)

    def test_product_toggle_and_order_link(self):  # R10 (AD22), S8 slot wired
        html = self.main(self.read("/zwammen/blanco-mush/"))
        self.assertRegex(html, r'<button class="btn-primary pd-toggle" type="button" data-preorder-toggle '
                               r'data-slug="blanco-mush"[^>]* hidden>Zet op mijn pre-order</button>')
        self.assertIn('href="/bestel/?soort=blanco-mush#formulier"', html)
        self.assertIn("staat op je pre-order", html)
        binnenkort = self.main(self.read("/zwammen/solar-mush/"))
        self.assertNotIn("data-preorder-toggle", binnenkort)
        self.assertNotIn("/bestel/?soort=", binnenkort)

    def test_adopteer_moved_with_301_and_forward(self):  # R1, R2
        self.assertIn("Adopteer een emmer", self.read("/bestel/adopteer/"))
        fwd = self.read("/kwekerij/adopteer/")
        self.assertIn('http-equiv="refresh" content="0; url=/bestel/adopteer/"', fwd)
        redirects = (self.out / "_redirects").read_text(encoding="utf-8").splitlines()
        for frm in ("/kwekerij/adopteer", "/kwekerij/adopteer/", "/ons-verhaal/adopteer", "/ons-verhaal/adopteer/"):
            self.assertIn(f"{frm} /bestel/adopteer/ 301", redirects)
        sitemap = (self.out / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("https://gromush.be/bestel/adopteer/", sitemap)
        self.assertIn("https://gromush.be/bestel/", sitemap)
        self.assertNotIn("/kwekerij/adopteer/", sitemap)
        for path in ("/", "/voor-wie/thuis/", "/kwekerij/binnenkweek/", "/bestel/adopteer/"):  # no internal link to the old URL
            self.assertNotIn('href="/kwekerij/adopteer/', self.read(path), path)

    def test_privacy_and_cookies_name_the_list(self):  # R20
        for path in ("/privacy/", "/cookies/"):
            text = self.text(self.main(self.read(path)))
            self.assertIn("gromush.preorder.v1", text, path)
            self.assertIn("localStorage", text, path)
            self.assertIn("Wis mijn keuze", text, path)  # how to clear
        self.assertIn("pre-order je soorten, de gewenste hoeveelheid, of je afhaalt of geleverd wordt",
                      self.text(self.read("/privacy/")))


if __name__ == "__main__":
    unittest.main()
