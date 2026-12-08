"""Unit tests for the form engine (S5; PRD R31, R33, R34; plan AD7, AD10): the mailto() helper and the
/proefbox/ page rendered from forms.json. v2 S6: the ProefBox builder (v2 R13), the Adopteer options and the
adopt_logs flag (v2 R15, AC11), the privacy lines (v2 R20). Run: python3 -I -m unittest discover -s src/gen/tests"""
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

    def test_r31_fields(self):  # R31: name, business, type, email, town, optional phone, varieties, message
        html = self.page()
        for name in ("naam", "zaak", "type", "email", "gemeente", "bericht"):
            self.assertIn(f'name="{name}"', html)
        self.assertRegex(html, r'<input id="f-tel" name="tel" type="tel"(?![^>]*required)[^>]*>')
        self.assertIn('<fieldset class="soorten builder', html)
        self.assertIn("<legend>Stel je ProefBox samen</legend>", html)
        self.assertIn("gratis", html)
        self.assertIn("professionele klanten in onze leveringsregio", html)

    def test_options_from_data(self):  # towns and in-range varieties come from data (R17, AD2)
        self.edit("varieties", lambda vs: [v.update(in_range=False) for v in vs if v["key"] == "grijze"])
        html = self.page()
        self.assertNotIn("Grijze oesterzwam", html)
        self.assertNotIn('id="g-grijze"', html)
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

    # ---------- v2 S6 (v2 PRD R13): the ProefBox builder ----------
    def builder(self, html):
        return re.search(r'<fieldset class="soorten builder[^"]*"[^>]*>.*?</fieldset>', html, re.S).group(0)

    def test_builder_one_select_per_variety_in_100g_steps(self):  # R13
        box = self.builder(self.page())
        varieties = [v for v in json.loads((self.data / "varieties.json").read_text(encoding="utf-8")) if v["in_range"]]
        selects = re.findall(r'<select class="builder-select" id="g-([a-z]+)" name="([^"]+)"', box)
        self.assertEqual([k for k, _ in selects], [v["key"] for v in sorted(varieties, key=lambda v: v["nav_order"])])
        self.assertEqual([n for _, n in selects], [v["name"] for v in sorted(varieties, key=lambda v: v["nav_order"])])
        for key, _ in selects:  # every select has a visible label (R38)
            self.assertIn(f'<label class="builder-name" for="g-{key}">', box)
        first = re.search(r'<select class="builder-select".*?</select>', box, re.S).group(0)
        self.assertEqual(re.findall(r'<option value="([^"]+)">', first), ["0 g", "100 g", "200 g", "300 g", "400 g", "500 g"])
        self.assertNotIn("required", first)  # the minimum is checked as a total, never per variety

    def test_builder_states_the_rule_and_carries_its_messages(self):  # R13: no-JS states 500 g; JS refuses with a reason
        box = self.builder(self.page())
        self.assertIn('data-max="500"', box)
        self.assertIn('data-step="100"', box)
        self.assertIn('data-min="100"', box)
        rule = re.search(r'<p class="builder-rule" id="rule-box">([^<]+)</p>', box).group(1)
        self.assertIn("maximaal 500 g", rule)
        self.assertIn("stappen van 100 g", rule)
        self.assertIn('aria-describedby="rule-box"', box)
        self.assertRegex(box, r'data-refuse="[^"]*maximaal \{max\} g')
        self.assertIn('<p class="builder-msg" aria-live="polite" data-builder-msg></p>', box)
        self.assertRegex(box, r'<div class="builder-total" data-builder-total hidden>')  # the running total needs JS
        self.assertIn('<p class="err" id="err-box"></p>', box)

    def test_builder_follows_the_variety_list(self):  # data-driven: S7 swaps the list without template changes
        self.edit("varieties", lambda vs: [v.update(in_range=False) for v in vs if v["key"] in ("grijze", "roze")])
        box = self.builder(self.page())
        self.assertEqual(len(re.findall(r'<select class="builder-select"', box)), 4)
        self.assertNotIn("Roze oesterzwam", box)

    def test_homepage_embeds_the_same_builder(self):  # form-proefbox appears on / and /proefbox/
        pb = self.builder(self.page())
        home = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertEqual(self.builder(home), pb)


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
        return (self.out / "kwekerij" / "adopteer" / "index.html").read_text(encoding="utf-8")

    def form(self, html):
        return re.search(r'<form [^>]*data-form="adoptie".*?</form>', html, re.S).group(0)

    def test_ac11_logs_flag_off_shows_only_the_bucket(self):  # AC11
        html = self.page(False)
        self.assertEqual(re.findall(r'data-option="([a-z]+)"', html), ["emmer"])
        self.assertIn("€ 79</strong> / emmer", html)
        self.assertIn("Indicatieve oogst: ongeveer 3 kg per maand.", html)
        self.assertIn("<strong>2 emmers:</strong> 10% korting", html)
        self.assertIn("<strong>3 of meer:</strong> 20% korting", html)
        self.assertNotRegex(html.lower(), r"boomstam|€ 89|loofhout")
        form = self.form(html)
        self.assertNotIn('name="traject"', form)
        self.assertIn('action="mailto:info@gromush.be?subject=Adoptie%20emmer"', form)
        self.assertRegex(form, r'<select id="f-aantal" name="aantal" required')
        self.assertIn("2 emmers: 10% korting. 3 of meer: 20% korting.", form)
        self.assertNotIn("btw", html.lower())  # VAT wording waits for Anthony's answer

    def test_logs_flag_on_adds_the_log_option(self):
        html = self.page(True)
        self.assertEqual(re.findall(r'data-option="([a-z]+)"', html), ["emmer", "boomstam"])
        self.assertIn("€ 89</strong> / boomstam", html)
        self.assertIn("<strong>2 boomstammen:</strong> 10% korting", html)
        form = self.form(html)
        self.assertRegex(form, r'<select id="f-traject" name="traject" required')
        self.assertIn('<option value="Boomstam (€ 89 / boomstam)">', form)
        self.assertIn('data-subject-field="traject"', form)
        self.assertIn('action="mailto:info@gromush.be?subject=Adoptie"', form)
        self.assertIn("Aantal emmers of boomstammen", form)
        self.assertEqual(form.count('name="aantal"'), 1)
        self.assertEqual(form.count('name="soort"'), 1)

    def test_privacy_names_the_new_fields(self):  # v2 R20 (form part)
        self.page(False)
        privacy = (self.out / "privacy" / "index.html").read_text(encoding="utf-8")
        self.assertIn("hoeveel gram je van elke soort wil proeven", privacy)
        self.assertIn("bij een adoptie wat je kiest en hoeveel", privacy)


if __name__ == "__main__":
    unittest.main()
