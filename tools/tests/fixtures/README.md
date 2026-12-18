Fixtures for tools/lint_content.py and tools/check_links.py, laid out like docs/ (base /gromush-site/).

Seeded lint hits (13), one per marked line `<!-- seed: ... -->` (10 and 11 are v2 R16 hits on lines seeded for v1 rules, 12 a v2 R13 hit on line 6):
1. index.html: R1 "Gromush" in the meta description
2. zwammen/gele-oesterzwam/: R2 "biologische" in an alt text
3. voor-wie/chefs/: R2a "superfood" on a professional page
4. voor-wie/thuis/: R2a medical claim "geneest ontstekingen" (health words on this consumer page are fine)
5. voor-wie/grootkeukens/: R3 "Vanaf € 12"
6. proefbox/: R5 "gratis ChefBox"
7. voor-wie/speciaalzaken/: R21 "gratis proeflevering" in main (the header CTA "ProefBox" is outside main)
8. kwekerij/buitenkweek/: R23 "mede-eigenaar" (v2 S14: "ons voedselbos" and outdoor months pass, A7)
9. kwekerij/buitenkweek/: A7-outdoor-now "gepland voor 2027" (v2 S14; was R23-timing)
10. voor-wie/chefs/: v2 R16 "superfood" (same line as 3)
11. voor-wie/thuis/: v2 R16 "superfood" (banned on consumer pages too since v2)
12. proefbox/: v2 R13 "gratis" on the ProefBox page (same line as 6)
13. index.html: v2 R13 "gratis ProefBox" (the box is paid since v2 S17)

Seeded link problems (3), all in links/index.html: a broken page link, an href without the base, a relative srcset candidate.
Everything else in these files is a negative control and must not be reported.
