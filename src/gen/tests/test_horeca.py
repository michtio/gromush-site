"""v2 S12: Horeca, vaste afname at /bestel/horeca/ (PRD R14, R8, R6, R1; AC17, AC18). The form's mailto in the browser
is checked by tools/func_horeca.js. Run: python3 -I -m unittest discover -s src/gen/tests"""
import html as html_lib
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gen import build as b  # noqa: E402


def text(html):
    return html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)))


class Horeca(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "docs"
        b.build(base="/", out=cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def main(self, path):
        html = (self.out / path.strip("/") / "index.html").read_text(encoding="utf-8")
        return html.split('<main id="inhoud">', 1)[1].split("</main>", 1)[0]

    def test_r14_vaste_afname_and_three_formulas(self):
        t = text(self.main("/bestel/horeca/"))
        for line in ("Persoonlijk contact met de kweker.", "Afgesproken hoeveelheden.", "Individuele prijsafspraken.",
                     "Gereserveerde productiecapaciteit.", "Vaste lever­momenten in onderling overleg."):
            self.assertIn(line, t)
        for name, audience in (("ChefBox", "Voor restaurants & bistro’s"),
                               ("BistroBox", "Voor speciaalwinkels & delicatessen"),
                               ("ProBox", "Voor grootkeukens, hotels & catering")):
            self.assertIn(f"{name} {audience}", t)
            self.assertIn(f'href="/bestel/horeca/?formule={name}#formulier"', self.main("/bestel/horeca/"))

    def test_r8_terms_on_request_and_no_price(self):
        main = self.main("/bestel/horeca/")
        t = text(main)
        self.assertIn("Voorwaarden op aanvraag.", t)
        self.assertIn("Volumekorting is mogelijk.", t)
        self.assertNotIn("€", main)
        self.assertNotRegex(t, r"(?i)\d\s?%|winkelmarge|vanaf\s+\d+\s*kg")

    def test_ac17_no_terms_anywhere_but_adopteer(self):
        pattern = re.compile(r"(?i)\d+(?:[.,]\d+)?\s?%\s*korting|winkelmarge|vanaf\s+\d+(?:[.,]\d+)?\s*kg")
        for page in self.out.rglob("index.html"):
            rel = "/" + page.parent.relative_to(self.out).as_posix().strip(".") + "/"
            if rel.replace("//", "/") == "/bestel/adopteer/":
                continue
            html = page.read_text(encoding="utf-8")
            self.assertIsNone(pattern.search(text(html.split("<body", 1)[1])), rel)

    def test_r14_form_fields_and_native_mailto(self):
        main = self.main("/bestel/horeca/")
        form = main.split('<form class="req-form" id="form-horeca"', 1)[1].split("</form>", 1)[0]
        self.assertIn('action="mailto:info@gromush.be?subject=Aanvraag%20partnerformule"', form)
        self.assertIn('data-subject-field="formule"', form)
        for name in ("formule", "zaak", "ritme", "volume", "naam", "email"):
            self.assertRegex(form, rf'name="{name}"[^>]* required', name)
        self.assertIn('name="tel"', form)
        ritme = form.split('id="f-ritme"', 1)[1].split("</select>", 1)[0]
        self.assertEqual(re.findall(r'<option value="([^"]+)"', ritme), ["Wekelijks", "Tweewekelijks", "Maandelijks"])
        formule = form.split('id="f-formule"', 1)[1].split("</select>", 1)[0]
        self.assertEqual(re.findall(r'<option value="([^"]+)"', formule)[:3], ["ChefBox", "BistroBox", "ProBox"])
        self.assertIn('data-prefill="formule"', formule)

    def test_r1_bestel_submenu_and_links_to_horeca(self):  # R1, AC18, Chefs block 4
        header = (self.out / "index.html").read_text(encoding="utf-8").split('<header class="site-header"', 1)[1]
        bestel = header.split('>Bestel<span', 1)[1].split("</ul>", 1)[0]
        self.assertEqual(re.findall(r'<li><a href="([^"]+)">([^<]+)', bestel),
                         [("/bestel/", "Pre-order"), ("/bestel/horeca/", "Horeca"), ("/proefbox/", "ProefBox"),
                          ("/bestel/adopteer/", "Adopteer")])
        for path in ("/bestel/", "/", "/voor-wie/chefs/"):
            self.assertRegex(self.main(path), r'href="/bestel/horeca/"[^>]*>(?:<span>)?Meer over vaste afname', path)
        self.assertIn("Partners krijgen als eerste toegang tot nieuwe soorten", text(self.main("/voor-wie/chefs/")))


if __name__ == "__main__":
    unittest.main()
