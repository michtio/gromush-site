"""Unit tests for the form engine (S5; PRD R31, R33, R34; plan AD7, AD10): the mailto() helper and the
/proefbox/ page rendered from forms.json. v2 S6: the Adopteer options and the adopt_logs flag (v2 R15, AC11), the
privacy lines (v2 R20). v2 S17: the paid ProefBox boxes (v2 R13, R6, AC10; plan AD28), replacing the S6 gram builder. Run: python3 -I -m unittest discover -s src/gen/tests"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gen import build as b  # noqa: E402
from gen.template import wrap  # noqa: E402


class Mailto(unittest.TestCase):
    def test_subject_is_percent_encoded(self):  # RFC 6068: spaces %20, & %26, non-ASCII as UTF-8
        h = b.make_helpers(wrap({"origin": "https://x.be", "form_recipient": "info@gromush.be", "strings": {}}), "/", [])
        self.assertEqual(h["mailto"]("ProefBox-aanvraag"), "mailto:info@gromush.be?subject=ProefBox-aanvraag")
        self.assertEqual(h["mailto"]("Café & co"), "mailto:info@gromush.be?subject=Caf%C3%A9%20%26%20co")


class ProefBoxPage(unittest.TestCase):
    """Builds from a temp copy of the data into a temp dir; the real data and docs/ stay untouched."""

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

    def page(self):
        b.build(base="/gromush-site/", out=self.out, data_dir=self.data)
        return (self.out / "proefbox" / "index.html").read_text(encoding="utf-8")

    def test_native_mailto_action(self):  # AC28a
        form = re.search(r"<form [^>]*>", self.page()).group(0)
        self.assertIn('action="mailto:info@gromush.be?subject=ProefBox-aanvraag"', form)
        self.assertIn('method="post"', form)
        self.assertIn('enctype="text/plain"', form)

    def test_r31_fields(self):  # R31; v2 R13: business name, horeca type, email, town, optional phone, box, varieties
        html = self.page()
        for name in ("naam", "zaak", "type", "email", "gemeente", "box", "soorten", "bericht"):
            self.assertIn(f'name="{name}"', html)
        self.assertRegex(html, r'<input id="f-zaak" name="zaak" type="text"[^>]*required')
        self.assertRegex(html, r'<input id="f-tel" name="tel" type="tel"(?![^>]*required)[^>]*>')
        self.assertIn('<option value="Restaurant / chef">', html)  # the Chefs page pre-selects it (?type=)
        self.assertNotIn('<option value="Grootkeuken">', html)  # horeca only (v2 R13)
        self.assertIn("Voor horeca in onze leveringsregio", html)

    def test_options_from_data(self):  # towns and the varieties on offer come from data (R17, AD2)
        self.edit("varieties", lambda vs: [v.update(status="binnenkort") for v in vs if v.get("key") == "grijze"])
        html = self.page()  # v2 S7: on offer = beschikbaar or beperkt (R4)
        self.assertNotIn("Prince Mush", html)
        self.assertNotIn('id="chk-grijze"', html)
        self.assertIn('data-key="blauwe"', html)
        for town in ("Knokke-Heist", "Damme", "Sluis", "Brugge", "Blankenberge"):
            self.assertIn(f'<option value="{town}">', html)

    def test_privacy_line_and_no_claims(self):  # R34, AC29, AC32
        html = self.page()
        self.assertIn('href="/gromush-site/privacy/"', html)
        self.assertNotRegex(html.lower(), r"is ontvangen|is verstuurd|captcha")
        self.assertIn('href="mailto:info@gromush.be"', html)

    def test_phone_flag_hides_phone(self):  # AC5 on the form page
        self.edit("flags", lambda f: f.update(phone_published=False))
        html = self.page()
        self.assertNotIn('href="tel:', html)
        self.assertNotIn("wa.me", html)

    # ---------- v2 S17 (v2 PRD R13, R6, AC10; plan AD28): the paid discovery boxes ----------
    def group(self, html, marker):
        return re.search(r'<fieldset [^>]*' + marker + r'[^>]*>.*?</fieldset>', html, re.S).group(0)

    def test_page_never_says_free(self):  # AC10: the page contains no "gratis"
        html = self.page().lower()
        for word in ("gratis", "kosteloos", "free"):
            self.assertNotIn(word, html)
        self.assertNotIn("chefbox", html)  # the box is never called ChefBox (R13, R14)

    def test_boxes_come_from_forms_json(self):  # AD28: prices from data, labelled excl. btw (R6)
        html = self.page()
        boxes = self.group(html, "data-boxes")
        radios = re.findall(r'<input type="radio" name="box" value="([^"]+)" id="box-([a-z-]+)" data-slug="[a-z-]+" '
                            r'data-name="([^"]+)" data-count="(\d+)" required>', boxes)
        self.assertEqual(radios, [
            ("Mini Discovery (400 g, 2 soorten), € 15 excl. btw · richtprijs", "mini-discovery", "Mini Discovery", "2"),
            ("Chef Discovery (750 g, 4 soorten), € 25 excl. btw · richtprijs", "chef-discovery", "Chef Discovery", "4"),
        ])
        self.assertIn("<legend>Kies je ProefBox", boxes)
        self.assertIn('<p class="err" id="err-box"></p>', boxes)
        head = html.split('id="formulier"', 1)[0]
        self.assertIn('<h2 class="pb-box-name">Mini Discovery</h2>', head)
        self.assertIn("€ 25 excl. btw · richtprijs", head)
        self.assertEqual(len(re.findall(r"€ \d+(?:,\d+)?(?![\d,]| excl\. btw)", html)), 0)  # every price says excl. btw
        self.edit("forms", lambda f: f["forms"]["proefbox"]["boxes"]["items"][0].update(price_excl_vat=17.5))
        html = self.page()
        self.assertIn("€ 17,50 excl. btw · richtprijs", html)
        self.assertNotIn("€ 15", html)

    def test_varieties_rule_and_messages(self):  # R13: the rule without JS; the refusal with a reason (js/forms.js)
        pick = self.group(self.page(), "data-box-varieties")
        self.assertIn("Kies precies zoveel soorten als je box bevat: 2 bij de Mini Discovery en 4 bij de Chef Discovery.", pick)
        self.assertIn('aria-describedby="rule-soorten"', pick)
        self.assertRegex(pick, r'data-refuse="De \{box\} bevat \{n\} soorten\.')
        self.assertIn('data-too-few="De {box} bevat {n} soorten. Kies er nog {missing}."', pick)
        self.assertIn('<p class="box-status" aria-live="polite" aria-atomic="true" data-box-status hidden></p>', pick)
        self.assertIn('<p class="box-msg" aria-live="polite" data-box-msg></p>', pick)
        self.assertIn('<p class="err" id="err-soorten"></p>', pick)
        slugs = re.findall(r'<input type="checkbox" name="soorten" value="[^"]+" data-key="[a-z-]+" data-slug="([a-z-]+)"', pick)
        self.assertEqual(slugs, [v.slug for v in b.on_offer(b.load_data(self.data).varieties)])  # v2 S7: by status

    def test_only_varieties_on_offer(self):  # AC10: one place decides what is on offer (S7 switches it to the status)
        real = b.on_offer
        with mock.patch.object(b, "on_offer", lambda vs: real(vs)[:4]):
            pick = self.group(self.page(), "data-box-varieties")
        self.assertEqual(len(re.findall(r'name="soorten"', pick)), 4)

    def test_settlement_on_the_page_and_in_the_mail(self):  # R13: Anthony's settlement rule
        html = self.page()
        rule = ("De prijs van je ProefBox trekken we af van je eerstvolgende bestelling binnen de maand. "
                "Bestel je in de volgende maand niet, dan factureren we de ProefBox zonder korting.")
        self.assertIn(f'<p class="pb-settle">{rule}</p>', html)
        self.assertIn(f'data-note-label="Verrekening" data-note="{rule}"', html)

    def test_box_data_is_checked(self):  # AD28: a box needs every field and cannot hold more than is on offer
        self.edit("forms", lambda f: f["forms"]["proefbox"]["boxes"]["items"][1].update(varieties=99))
        with self.assertRaisesRegex(b.BuildError, "chef-discovery holds 99 varieties"):
            self.page()
        self.edit("forms", lambda f: f["forms"]["proefbox"]["boxes"]["items"][1].pop("price_excl_vat"))
        with self.assertRaisesRegex(b.BuildError, "misses price_excl_vat"):
            self.page()

    def test_promo_cannot_call_the_box_free(self):  # v2 R13
        self.edit("site", lambda s: s["promo"].update(title="Proef GroMush. Helemaal gratis."))
        with self.assertRaisesRegex(b.BuildError, "free"):
            self.page()

    def test_homepage_teaser_has_no_price_and_no_form(self):  # R6: the homepage is read by consumers too
        self.page()
        home = (self.out / "index.html").read_text(encoding="utf-8")
        block = re.search(r'<section [^>]*id="proefbox".*?</section>', home, re.S).group(0)
        self.assertNotIn("<form", block)
        self.assertNotIn("€", block)
        self.assertIn('<h3 class="pb-box-name">Chef Discovery</h3>', block)
        self.assertIn('href="/gromush-site/proefbox/#formulier"', block)
        self.assertNotIn("forms.js", home)
        self.assertNotIn("gratis", home.lower())


class AdoptPage(unittest.TestCase):
    """v2 S6 (v2 PRD R15, AC11): the adoption options and the logs flag (OQ7). Temp data, temp output."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.data = self.tmp / "data"
        shutil.copytree(b.DATA, self.data)
        self.out = self.tmp / "docs"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def page(self, logs):
        path = self.data / "flags.json"
        flags = json.loads(path.read_text(encoding="utf-8"))
        flags["adopt_logs"] = logs
        path.write_text(json.dumps(flags), encoding="utf-8")
        b.build(base="/gromush-site/", out=self.out, data_dir=self.data)
        return (self.out / "bestel" / "adopteer" / "index.html").read_text(encoding="utf-8")

    def form(self, html):
        return re.search(r'<form [^>]*data-form="adoptie".*?</form>', html, re.S).group(0)

    def test_ac11_both_options_incl_btw_and_the_bucket_discount(self):  # AC11 (v2 R15, OQ19, A16; extra fix 17 Dec)
        flags = json.loads((b.DATA / "flags.json").read_text(encoding="utf-8"))
        self.assertTrue(flags["adopt_logs"])  # A7: the logs exist
        html = self.page(True)
        self.assertEqual(re.findall(r'data-option="([a-z]+)"', html), ["emmer", "boomstam"])
        self.assertIn('€ 79</strong> / emmer <span class="pf-vat">incl. btw</span>', html)
        self.assertIn('€ 89</strong> / boomstam <span class="pf-vat">incl. btw</span>', html)
        self.assertIn("<strong>3 tot 5 emmers:</strong> 15% korting", html)
        self.assertIn("<strong>Meer dan 5 emmers:</strong> 30% korting", html)
        self.assertIn("Op boomstammen geldt geen volumekorting.", html)
        self.assertNotRegex(html, r"10% korting|20% korting|boomstammen:</strong>")
        self.assertNotIn("gepland voor 2027", html)
        form = self.form(html)
        self.assertRegex(form, r'<select id="f-traject" name="traject" required')
        self.assertIn('<option value="Kweekemmer (€ 79 / emmer, incl. btw)">', form)
        self.assertIn('<option value="Boomstam (€ 89 / boomstam, incl. btw)">', form)
        self.assertIn('data-subject-field="traject"', form)
        self.assertIn('action="mailto:info@gromush.be?subject=Adoptie"', form)
        self.assertIn("Aantal emmers of boomstammen", form)
        self.assertIn("3 tot 5 emmers 15% korting, meer dan 5 emmers 30% korting. Op boomstammen geldt geen volumekorting.", form)
        self.assertEqual(form.count('name="aantal"'), 1)
        self.assertEqual(form.count('name="soort"'), 1)

    def test_logs_flag_off_shows_only_the_bucket(self):  # the flag still works, should logs go off sale
        html = self.page(False)
        self.assertEqual(re.findall(r'data-option="([a-z]+)"', html), ["emmer"])
        self.assertIn("<strong>3 tot 5 emmers:</strong> 15% korting", html)
        self.assertNotRegex(html.lower(), r"boomstam|€ 89|loofhout")
        form = self.form(html)
        self.assertNotIn('name="traject"', form)
        self.assertIn('action="mailto:info@gromush.be?subject=Adoptie%20emmer"', form)
        self.assertIn("Voor particulieren: 3 tot 5 emmers 15% korting, meer dan 5 emmers 30% korting.", form)

    def test_privacy_names_the_new_fields(self):  # v2 R20 (form part)
        self.page(False)
        privacy = (self.out / "privacy" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Bij een ProefBox staat erin welke box en welke soorten je kiest", privacy)
        self.assertIn("bij een adoptie wat je kiest en hoeveel", privacy)
        self.assertIn("het leveringsritme en het geschatte volume", privacy)  # Horeca (S12)
        self.assertIn("hoe je wil samenwerken", privacy)  # Verkooppunt (S13)

    def test_privacy_names_the_real_host(self):  # extra fix 17 Dec: Cloudflare, not GitHub Pages
        self.page(True)
        privacy = (self.out / "privacy" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("GitHub", privacy)
        self.assertIn("De site staat bij Cloudflare (Cloudflare, Inc.)", privacy)
        self.assertIn("de site zelf zet geen cookies", privacy)
        self.assertIn("IP-adres", privacy)
        self.assertNotIn("[e-mailprovider]", privacy)
        self.assertNotIn("[hosting", privacy)


if __name__ == "__main__":
    unittest.main()
