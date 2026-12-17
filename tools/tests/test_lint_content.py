"""Unit tests for tools/lint_content.py: the seeded fixtures, flags and the false-positive guards.

Run: python3 -I -m unittest discover -s tools/tests
"""
import io
import os
import sys
import unittest
from contextlib import redirect_stdout

TOOLS = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, TOOLS)
import lint_content  # noqa: E402

FIXTURES = os.path.join(TOOLS, "tests", "fixtures")
FLAGS_OFF = {"certified_organic": False, "startup_phase": True, "show_future_species": True, "phone_published": True}


def page(body, head=""):
    return f"<!DOCTYPE html><html><head><title>GroMush</title>{head}</head><body>{body}</body></html>"


class LintTestCase(unittest.TestCase):
    """Shared helpers: lint one document with the committed rules."""

    @classmethod
    def setUpClass(cls):
        cls.cfg, cls.rules, _ = lint_content.load_config(lint_content.DEFAULT_RULES, lint_content.DEFAULT_FLAGS)

    def hits(self, html, path="/", **flags):
        f = dict(FLAGS_OFF, **flags)
        return [h[1]["id"] for h in lint_content.lint_html(html, path, self.rules, f, self.cfg)]


class TestFixtures(LintTestCase):
    def test_fixture_folder_has_exactly_the_thirteen_seeded_hits(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = lint_content.main([FIXTURES, "--flags", os.path.join(TOOLS, "..", "src", "data", "flags.json")])
        lines = buf.getvalue().strip().splitlines()
        self.assertEqual(code, 1)
        self.assertEqual(lines[-1], "13 hits")
        ids = sorted(line.split("[")[1].split("]")[0] for line in lines[:-1])
        self.assertEqual(ids, sorted(["R1-brand", "R2-organic", "R2a-health", "R2a-medical", "R3-price",
                                      "R5-chefbox-free", "R21-speciaalzaken", "R23-ours", "R23-timing",
                                      "R16-claims", "R16-claims",  # v2 R16: "superfood" on chefs and on thuis
                                      "R13-proefbox-page", "R13-proefbox-free"]))  # v2 R13: the ProefBox is paid

    def test_page_path(self):
        self.assertEqual(lint_content.page_path("docs", "docs/index.html"), "/")
        self.assertEqual(lint_content.page_path("docs", "docs/voor-wie/chefs/index.html"), "/voor-wie/chefs/")
        self.assertEqual(lint_content.page_path("docs", "docs/404.html"), "/404.html")


class TestR1Brand(LintTestCase):
    def test_variants_hit(self):
        for bad in ("Gromush", "GROMUSH", "GRO MUSH", "GroMUSH", "Gro-Mush", "gromush"):
            self.assertEqual(self.hits(page(f"<p>{bad} kweekt</p>")), ["R1-brand"], bad)

    def test_brand_domain_and_handle_pass(self):
        self.assertEqual(self.hits(page("<p>GroMush · info@gromush.be · gromush.be</p>")), [])

    def test_ignores_script_style_comments_and_other_attributes(self):
        html = page('<!-- Gromush --><script>var a="Gromush"</script><style>p{content:"Gromush"}</style>'
                    '<p class="Gromush" data-x="Gromush" id="Gromush"><a href="/Gromush/">GroMush</a></p>')
        self.assertEqual(self.hits(html), [])

    def test_reads_alt_title_aria_label_meta_and_title(self):
        for html in (page('<img alt="Gromush">'), page('<a title="Gromush">x</a>'), page('<a aria-label="Gromush">x</a>'),
                     page("", '<meta name="description" content="Gromush">'), page("", '<meta property="og:title" content="Gromush">'),
                     "<html><head><title>Gromush</title></head><body></body></html>"):
            self.assertEqual(self.hits(html), ["R1-brand"], html)

    def test_inline_elements_join(self):
        self.assertEqual(self.hits(page("<p><strong>Gro</strong>Mush</p>")), [])
        self.assertEqual(self.hits(page("<p><strong>Gro</strong>mush</p>")), ["R1-brand"])


class TestR2Organic(LintTestCase):
    def test_terms_hit_when_flag_off(self):
        for bad in ("biologisch", "biologische teelt", "bio", "bio-oesterzwam", "ecologisch", "gecertificeerd", "100% biologisch", "eco-teelt"):
            self.assertEqual(self.hits(page(f"<p>Onze {bad} zwammen.</p>")), ["R2-organic"], bad)

    def test_words_containing_bio_pass(self):
        self.assertEqual(self.hits(page("<p>De biografie, biodiversiteit en het ecosysteem.</p>")), [])

    def test_flag_on_allows_terms(self):
        self.assertEqual(self.hits(page("<p>Onze biologische zwammen.</p>"), certified_organic=True), [])


class TestR2aHealth(LintTestCase):
    def test_superfood_on_professional_pages(self):
        for path in ("/voor-wie/chefs/", "/voor-wie/grootkeukens/", "/voor-wie/speciaalzaken/", "/zwammen/", "/verkooppunten/brugge/", "/"):
            self.assertEqual(self.hits(page("<p>Een gezonde, voedzame zwam.</p>"), path), ["R2a-health"], path)

    def test_health_allowed_on_consumer_pages(self):
        for path in ("/voor-wie/thuis/", "/in-de-keuken/", "/kwekerij/", "/zwammen/azure-mush/"):  # v2 S8: product pages
            self.assertEqual(self.hits(page("<p>Een gezonde, voedzame zwam.</p>"), path), [], path)  # v2 R16 bans "superfood" here too

    def test_medical_claims_hit_everywhere(self):
        for path in ("/voor-wie/thuis/", "/in-de-keuken/", "/voor-wie/chefs/"):
            self.assertIn("R2a-medical", self.hits(page("<p>Oesterzwammen voorkomen kanker.</p>"), path), path)
        self.assertEqual(self.hits(page("<p>Een geneeskrachtige zwam.</p>"), "/in-de-keuken/"), ["R2a-medical"])

    def test_ordinary_verbs_pass(self):
        self.assertEqual(self.hits(page("<p>Behandel ze voorzichtig. Wij voorkomen dat de hoedjes breken.</p>"), "/in-de-keuken/"), [])


class TestR3Price(LintTestCase):
    def test_prices_hit(self):
        for bad in ("€ 12", "12 euro", "12 EUR", "12,-", "vanaf 5 kg", "-20%", "20% korting", "met korting", "prijs: 12"):
            # v2 S10: the homepage shows build-derived prices (R6), so a page without prices is checked
            # v2 S12: a volume tier or a discount percentage is also a published term (R8-terms, AC17)
            want = ["R3-price", "R8-terms"] if bad in ("vanaf 5 kg", "20% korting") else ["R3-price"]
            self.assertEqual(self.hits(page(f"<p>Nu {bad}.</p>"), "/kwekerij/"), want, bad)

    def test_non_prices_pass(self):
        self.assertEqual(self.hits(page("<p>100% natuurlijk. Vanaf de kwekerij. Europese teelt.</p>")), [])

    def test_phone_links_only_when_phone_unpublished(self):
        html = page('<a href="tel:+32499242359">Bel</a><a href="https://wa.me/32499242359">WhatsApp</a>')
        self.assertEqual(self.hits(html), [])
        self.assertEqual(self.hits(html, phone_published=False), ["R3-phone", "R3-phone"])


class TestR5(LintTestCase):
    def test_chefbox_near_free_offer(self):
        self.assertEqual(self.hits(page("<p>Vraag je gratis ChefBox aan.</p>")), ["R5-chefbox-free"])
        self.assertEqual(self.hits(page("<p>Een Chef Box om te proeven.</p>")), ["R5-chefbox-free"])

    def test_chefbox_elsewhere_passes(self):
        self.assertEqual(self.hits(page("<p>De ChefBox is ons abonnement. Vraag een ProefBox aan.</p>")), [])

    def test_link_to_proefbox_labelled_chefbox(self):
        self.assertEqual(self.hits(page('<a href="/gromush-site/proefbox/">ChefBox</a>')), ["R5-chefbox-link"])

    def test_proefbox_spelling(self):
        self.assertEqual(self.hits(page("<p>Een Proefbox</p>")), ["R5-name"])
        self.assertEqual(self.hits(page('<p><a href="/gromush-site/proefbox/">ProefBox</a></p>')), [])


class TestR13(LintTestCase):
    """v2 S17 (v2 PRD R13, AC10): the ProefBox is paid; nothing calls it free."""

    def test_free_word_next_to_proefbox_hits_anywhere(self):
        for bad in ("Vraag een gratis ProefBox aan.", "Gratis ProefBox", "Een kosteloze proefbox? Nee: de ProefBox is free."):
            self.assertIn("R13-proefbox-free", self.hits(page(f"<p>{bad}</p>"), "/zwammen/"), bad)
        self.assertEqual(self.hits(page('<header><a href="/gromush-site/proefbox/">Gratis ProefBox</a></header>')),
                         ["R13-proefbox-free"])

    def test_free_word_elsewhere_passes_off_the_proefbox_page(self):
        self.assertEqual(self.hits(page("<p>Gratis parkeren aan de winkel. Vraag een ProefBox aan.</p>"), "/zwammen/"), [])

    def test_any_free_word_on_the_proefbox_page_hits(self):
        self.assertEqual(self.hits(page("<p>Gratis parkeren aan de winkel.</p>"), "/proefbox/"), ["R13-proefbox-page"])

    def test_box_prices_pass_on_the_proefbox_page_only(self):
        html = page("<p>Mini Discovery. € 15 excl. btw · richtprijs. Bestel je niet, dan factureren we zonder korting.</p>")
        self.assertEqual(self.hits(html, "/proefbox/"), [])
        self.assertIn("R3-price", self.hits(html, "/kwekerij/"))


class TestR21(LintTestCase):
    def test_gratis_in_main_hits_on_speciaalzaken_only(self):
        html = page("<main><p>Een gratis proeflevering.</p></main>")
        self.assertEqual(self.hits(html, "/voor-wie/speciaalzaken/"), ["R21-speciaalzaken"])
        self.assertEqual(self.hits(html, "/voor-wie/chefs/"), [])

    def test_header_cta_outside_main_passes(self):
        html = page('<header><a href="/gromush-site/proefbox/">ProefBox</a></header><main><p>Intake.</p></main>')
        self.assertEqual(self.hits(html, "/voor-wie/speciaalzaken/"), [])


class TestR23(LintTestCase):
    def test_allowed_plan_line_passes(self):
        self.assertEqual(self.hits(page("<main><h1>Buitenkweek op boomstammen, gepland voor 2027</h1></main>"), "/kwekerij/buitenkweek/"), [])
        self.assertEqual(self.hits(page("<p>Een voedselbos is een bos dat voedsel geeft.</p>")), [])

    def test_existing_forest_and_offers_hit(self):
        self.assertEqual(self.hits(page("<p>Welkom in ons voedselbos.</p>")), ["R23-ours"])
        self.assertEqual(self.hits(page("<p>Word mede-eigenaar.</p>")), ["R23-ours"])
        self.assertEqual(self.hits(page("<p>Adopteer een boomstam.</p>")), ["R23-offer"])
        self.assertEqual(self.hits(page("<p>Bezoek het voedselbos.</p>")), ["R23-offer"])

    def test_timing_near_outdoor_terms(self):
        self.assertEqual(self.hits(page("<p>De buitenkweek start in januari 2027.</p>")), ["R23-timing"])
        self.assertEqual(self.hits(page("<p>Buitenkweek: voorjaar 2027.</p>")), ["R23-timing"])
        self.assertEqual(self.hits(page("<p>Levering op maandag. Opgericht in 2025.</p>")), [])

    def test_any_timing_in_main_of_buitenkweek_page(self):
        self.assertEqual(self.hits(page("<main><p>Start in maart.</p></main>"), "/kwekerij/buitenkweek/"), ["R23-timing"])

    def test_bucket_adoption_passes(self):
        self.assertEqual(self.hits(page("<p>Adopteer een emmer en volg de groei.</p>")), [])


class TestR30Town(LintTestCase):
    def test_town_as_location_hits_on_town_pages(self):
        for bad in ("Onze kwekerij in Brugge.", "GroMush is gevestigd in Damme.", "Wij kweken in Sluis.",
                    "Vanuit onze kwekerij in de regio Knokke-Heist leveren we.", "Van daaruit, vanuit Knokke-Heist, rijden we."):
            self.assertEqual(self.hits(page(f"<p>{bad}</p>"), "/verkooppunten/brugge/"), ["R30-town"], bad)

    def test_westkapelle_and_delivery_pass(self):
        self.assertEqual(self.hits(page("<p>Vanuit onze kwekerij in Westkapelle leveren we in Brugge en omgeving.</p>"),
                                   "/verkooppunten/brugge/"), [])

    def test_only_on_town_pages(self):
        self.assertEqual(self.hits(page("<p>Onze kwekerij in Knokke-Heist.</p>"), "/kwekerij/"), [])


class TestR16Claims(LintTestCase):  # v2 R16, AC12
    def test_claims_hit_everywhere_consumer_pages_included(self):
        for bad in ("Bevat antioxidanten en bioactieve stoffen.", "Een functionele paddenstoel.", "Een echte Medical Mushroom.",
                    "Rijk aan PSK.", "Met PSP.", "Een bron van plantaardige eiwitten.", "Een bron van voedingsvezels.",
                    "Boordevol goede eigenschappen.", "Een superfood."):
            for path in ("/voor-wie/thuis/", "/in-de-keuken/", "/zwammen/"):
                self.assertIn("R16-claims", self.hits(page(f"<p>{bad}</p>"), path), (bad, path))

    def test_lookalikes_pass(self):
        self.assertNotIn("R16-claims", self.hits(page("<p>Functionele keukens en een PSKX-code. Een bron van smaak.</p>")))


class TestR16bDebris(LintTestCase):  # v2 R16b
    def test_citation_debris_and_notes_hit(self):
        for bad in ("Smaakt nootachtig Kew+1.", "Zie USU+1 voor meer.", "Bron: catalogimages.wiley.com+1",
                    "Kleine opmerking voor je website: dit klopt niet.", "Mokey smaak.", "Oogst in AUGST.", "CTEA"):
            self.assertEqual(self.hits(page(f"<p>{bad}</p>")), ["R16b-debris"], bad)

    def test_ordinary_text_passes(self):
        self.assertEqual(self.hits(page("<p>Voor 1 tot 2 personen, 1+ jaar houdbaar? Nee. Een monkey nut.</p>")), [])


if __name__ == "__main__":
    unittest.main()


class TestHorecaTerms(LintTestCase):
    """v2 S12 (R8, AC17): no published horeca or shop terms, outside Adopteer's own bucket discount."""

    def test_terms_are_hits_everywhere_but_adopteer(self):
        for text in ("Tot 15% korting vanaf 20 kg / maand op alle soorten.", "Winkelmarge van 30% op alle soorten.",
                     "Levering vanaf 20 kg per maand."):
            self.assertIn("R8-terms", self.hits(page(f"<p>{text}</p>"), "/bestel/horeca/"), text)
            self.assertIn("R8-terms", self.hits(page(f"<p>{text}</p>"), "/voor-wie/speciaalzaken/"), text)
        self.assertNotIn("R8-terms", self.hits(page("<p>3 tot 5 emmers: 15% korting.</p>"), "/bestel/adopteer/"))

    def test_volume_discount_on_request_passes_on_horeca(self):
        self.assertEqual(self.hits(page("<p>Voorwaarden op aanvraag. Volumekorting is mogelijk.</p>"),
                                   "/bestel/horeca/"), [])
