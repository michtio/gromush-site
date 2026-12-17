"""v2 S13: Verkooppunten from src/data/points.json (PRD R15a, R9, R1). The hub /verkooppunten/, the Verkooppunten
submenu and the Bestel pick-up select all read points.json. Run: python3 -I -m unittest discover -s src/gen/tests"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gen import build as b  # noqa: E402


class Points(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "docs"
        b.build(base="/", out=cls.out)
        cls.points = json.loads((b.DATA / "points.json").read_text(encoding="utf-8"))["points"]
        cls.site = json.loads((b.DATA / "site.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def page(self, path):
        return (self.out / path.strip("/") / "index.html").read_text(encoding="utf-8")

    def main(self, path):
        return self.page(path).split('<main id="inhoud">', 1)[1].split("</main>", 1)[0]

    def test_r9_bestel_pickup_select_equals_points(self):  # the plan's S13 gate (pick-up options from points.json)
        form = self.main("/bestel/").split('id="form-preorder"', 1)[1].split("</form>", 1)[0]
        select = form.split('id="f-levering"', 1)[1].split("</select>", 1)[0]
        options = [o for o in re.findall(r'<option value="([^"]*)"', select) if o]
        forms = json.loads((b.DATA / "forms.json").read_text(encoding="utf-8"))
        field = next(f for f in forms["forms"]["preorder"]["fields"] if f.get("name") == "levering")
        self.assertEqual(options, [p["pickup_label"] for p in self.points if "pickup_label" in p] + field["extra_options"])
        # Anthony, 17 Dec: private customers pick up at Polderveld, businesses get personal delivery; Lekker van Hier
        # is a delivery partner with its own pick-up points (orders on its platform), not a pick-up point of ours
        self.assertEqual(options, ["Afhalen bij Polderveld (particulieren)", "Persoonlijke levering (zelfstandigen en zaken)"])

    def test_r15a_hub_lists_every_point_and_the_regions(self):
        main = self.main("/verkooppunten/")
        for p in self.points:
            block = main.split(f'id="{p["slug"]}"', 1)[1].split("</li>", 1)[0]
            self.assertIn(p["title"], block)
            for para in p["text"]:
                self.assertIn(para, block)
            if "link" in p:
                self.assertIn(f'href="{self.site[p["link"]]["url"]}"', block)
        lvh = main.split('id="lekker-van-hier"', 1)[1].split("</li>", 1)[0]
        self.assertIn(f'href="{self.site["lekker_van_hier"]["url"]}" rel="noopener"', lvh)
        regios = main.split('id="regios"', 1)[1].split("</section>", 1)[0]
        towns = json.loads((b.DATA / "towns.json").read_text(encoding="utf-8"))["towns"]
        for t in towns:
            self.assertIn(f'href="/verkooppunten/{t["slug"]}/"', regios)
        self.assertNotIn("haal je hier af", main)  # pick-up points are the points.json ones (Bestel select)

    def test_r15a_become_a_point_form(self):
        main = self.main("/verkooppunten/")
        self.assertIn('id="word-verkooppunt"', main)
        form = main.split('<form class="req-form" id="form-verkooppunt"', 1)[1].split("</form>", 1)[0]
        self.assertIn('action="mailto:info@gromush.be?subject=Word%20verkooppunt%20of%20afhaalpunt"', form)
        for name in ("samenwerking", "zaak", "gemeente", "naam", "email"):
            self.assertRegex(form, rf'name="{name}"[^>]* required', name)
        self.assertIn('href="/verkooppunten/#word-verkooppunt"', self.main("/voor-wie/speciaalzaken/"))

    def test_r1_submenu(self):
        header = self.page("/").split('<header class="site-header"', 1)[1].split("</header>", 1)[0]
        sub = header.split('>Verkooppunten</a>', 1)[1].split("</ul>", 1)[0]
        self.assertEqual(re.findall(r'<li><a href="([^"]+)">([^<]+)', sub),
                         [("/verkooppunten/", "Alle verkooppunten"), ("/verkooppunten/#polderveld", "Polderveld"),
                          ("/verkooppunten/#lekker-van-hier", "Lekker van Hier"), ("/verkooppunten/#regios", "Regio’s")])

    def test_validate_points(self):
        data = b.load_data()
        data.points.points.append(b.wrap(dict(self.points[0])))
        self.assertTrue(any("unique lowercase slug" in p for p in b.validate_points(data)))
        data.points.points[:] = [b.wrap({k: v for k, v in p.items() if k != "pickup_label"}) for p in self.points]
        self.assertTrue(any("no pick-up point" in p for p in b.validate_points(data)))
        data.points.points[:] = [b.wrap(dict(self.points[1], link="nope"))]
        self.assertTrue(any("link 'nope'" in p for p in b.validate_points(data)))


if __name__ == "__main__":
    unittest.main()
