"""One-off importer: Anthony's Select and Exclusive product docs (Google Docs export, 10 Dec 2026) into
src/data/copy/<slug>.json (v2 plan S8, AD21). Python 3 stdlib only.

usage: python3 -I tools/import_copy.py [--check]

Reads _resources/2026-12-10-docs-anthony/{select,exclusive}.txt (git-ignored: Anthony's text, kept out of the
repo), cuts it per variety, and writes one JSON file per variety in the schema of src/data/copy/_schema.md:
tagline, labels, intro, sections (role, title, lead, blocks). It drops what may not reach the site (PRD R16, R16b):
CTA and wireframe labels, the shared "Zo bak je" strip (the page renders it), nutrition and research sections,
notes addressed to Anthony and citation debris. Every other line is kept word for word; the edits per line that
the cleaning cannot do by rule are in EDITS below, and every drop and edit is listed for Anthony in
specs/2026-12-08-site-v2/edits-anthony.md. --check only reports, writing nothing.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "_resources" / "2026-12-10-docs-anthony"
OUT = ROOT / "src" / "data" / "copy"

# section title (lower case, numbers stripped) -> role
ROLES = [
    (r"^alles over", "about"),
    (r"^(wanneer is .* beschikbaar|beschikbaarheid)$", "availability"),
    (r"^uiterlijk", "appearance"),
    (r"^(smaakprofiel|smaak$)", "taste"),
    (r"^(in de keuken|van keuken tot bord|van natuur tot (keuken|verwerking)|van bos tot bord|smaak en verwerking|"
     r"gebruik in de keuken|.* in de keuken)$", "kitchen"),
    (r"^(voedingswaarde|onderzoek en voedingswaarde|bioactieve bestanddelen)$", "nutrition"),
    (r"^van kweker(ij)? tot (keuken|natuurproduct)$", "process"),
    (r"^(voor wie|interessant voor)", "audiences"),
    (r"^(beschikbaarheid en bestelling|bestellen|bestellen (&|en) beschikbaarheid)$", "order"),
    (r"^bewaren$", "storage"),
    (r"^(schoonmaken|reinigen)$", "cleaning"),
    (r"^(binnen- en buitenkweek|buiten- en (hout|compost)teelt|buiten teelt|buitenonderzoek|binnenkweek|buitenkweek)",
     "growing"),
    (r"^(andere variëteiten|ontdek ook onze andere|ontdek onze|ontdek de wereld)", "others"),
    (r"^(de gromush-visie|gromush\s*[—–-]\s*\w+)", "vision"),
    (r"^(van natuur tot voedselbos|van bos tot biodiversiteit)$", "other"),
]
DROP_ROLES = {"nutrition"}  # R16: no nutrition or research text without a sourced table (S14)

DROP_LINE = [
    r"^cta\b", r"^cetaa?\b", r"^ctea\b", r"^-{3,}$", r"\+1$", r"^\[image\]$",
    r"\bjouw (gromush-)?(winter)?seizoen", r"jouw gromush-seizoensindeling",
    r"^(niet )?beschikbaar$",
]
DROP_STRIP_START = "zo bak je paddenstoelen op hun best"  # shared strip: the page renders it once (partial)

# Sentences that never reach the site (R16b: notes addressed to Anthony; R16: medical framing and claim
# disclaimers that name the claim; order calls that the page's own order box replaces, R12a). A paragraph or list item
# left empty is dropped. Each hit is reported and listed for Anthony.
DROP_SENTENCES = [
    r"^Een mooie kans voor GroMush\b", r"\bjouw leverancier\b", r"^presenteer\b", r"\bzou ik voorlopig\b",
    r"Medical Mushrooms?-collectie", r"bewezen gezondheidswerking|medische of therapeutische claims|bioactieve stoffen",
    r"(?i)\breserveer\b", r"(?i)^pre-?order deze zwam\.?$", r"(?i)^ontdek (de )?\w+( \w+)? mush\.?$",
    r"(?i)^ontdek de black reishi$",
    r"^Voor iedereen die meer wil ontdekken over$",
    r"^Voor verkoop als voedingsmiddel of supplement",  # a legal note for Anthony, not for customers  # Lion Mush: his doc ends mid-sentence here
]
ORDER_SKIP_LABELS = ("variëteit", "nederlandse naam", "latijnse naam")  # the page header shows them (varieties.json)
FACT_SKIP_LABELS = ("medical mushroom-liefhebbers", "voeding")             # R16
TYPOS = [("Mokey Mush", "Smokey Mush"), ("dennenswavelkop", "dennenzwavelkop"), ("Nut y Mush", "Nuty Mush"),
         ("Ontdek onze Medical Mushrooms", "Andere variëteiten ontdekken")]

# Exact sentence-level edits (R16, R16b): (variety slug or "*", old, new or None to drop). Listed for Anthony.
EDITS = [
    # R2 (v1 AC2): "ecologisch" is an EU 2018/848 protected prefix while GroMush is not certified organic
    ("smokey-mush", "vanuit ecologisch en mycologisch perspectief", "vanuit natuurlijk en mycologisch perspectief"),
]


def clean(text):
    """Google Docs markdown to the copy schema's inline markup: **bold** and *italic* only."""
    text = text.replace("​", "").replace("\\[image\\]", "").replace("\\", "")
    text = re.sub(r"<Cite\b[^>]*/?>", "", text)  # R16b: citation widget debris (<Cite refs={["turn...search9"]}/>)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\*{3,}([^*]+?)\*{3,}", r"*\1*", text)       # bold-italic runs inside bold: italic
    if text.startswith("**") and text.endswith("**") and len(text) > 4:
        text = text[2:-2].strip()
    if text.startswith("***") and text.endswith("***"):
        text = text[3:-3].strip()
    text = re.sub(r"\*{3,}([^*]+?)\*{3,}", r"*\1*", text)       # bold-italic runs inside bold: italic
    label = re.match(r"^\*\*([^*]{1,60}?:)\*\*\s*(.*)$", text)   # "**Gebakken:** text" keeps its bold label
    if label:
        return f"**{label.group(1)}** {strip_stars(label.group(2))}".strip()
    return strip_stars(text)


def strip_stars(text):
    text = text.replace("**", "")
    if text.count("*") % 2:
        text = text.replace("*", "")
    text = re.sub(r"\*\s*\*", "", text)
    return re.sub(r"\s+", " ", text).strip()


def plain(text):
    return re.sub(r"[*_]", "", clean(text)).strip()


def is_drop(text):
    low = plain(text).lower()
    return not low or any(re.search(p, low) for p in DROP_LINE)


def role_for(title):
    t = re.sub(r"^\d+\s*·\s*", "", plain(title)).lower().rstrip("?").strip()
    for pattern, role in ROLES:
        if re.search(pattern, t):
            return role
    return "other"


def chunks(lines):
    """Variety chunks: from a '# **NAME MUSH' heading (the name may sit on the next line) to the next one."""
    starts = []
    for i, line in enumerate(lines):
        if line.startswith("# "):
            name = plain(line[2:])
            if not name and i + 1 < len(lines):
                name = plain(lines[i + 1])
            if name.upper().endswith("MUSH"):
                starts.append((i, name))
    for n, (i, name) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(lines)
        yield name.title().replace("Mai Take", "Mai Take"), lines[i:end]


def table_rows(block):
    rows = []
    for line in block:
        cells = [clean(c) for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c or "-") for c in cells):
            continue
        if all(not c for c in cells):
            continue
        rows.append(cells)
    return rows


def parse_body(lines):
    """Lines -> blocks: tables, lists, headings, paragraphs (raw, roles applied later)."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            rows = table_rows(block)
            if rows:
                out.append(("table", rows))
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", s)
        if m:
            out.append((f"h{len(m.group(1))}", clean(m.group(2))))
            i += 1
            continue
        if re.match(r"^-\s+", s):
            out.append(("li", clean(s[1:])))
            i += 1
            continue
        if re.match(r"^\d+\.\s+", s):
            out.append(("oli", clean(re.sub(r"^\d+\.\s+", "", s))))
            i += 1
            continue
        out.append(("p", clean(s)))
        i += 1
    return out


def is_label(text):
    """A short bold-only line that labels the next paragraph ('Uiterlijk', 'Chefs', 'BINNENKWEEK')."""
    t = plain(text)
    return bool(t) and len(t) <= 40 and not t.endswith((".", "!", "?", ":")) and len(t.split()) <= 5


def sentence_case(text):
    t = plain(text)
    t = t[:1].upper() + t[1:].lower() if t.isupper() else t
    t = re.sub(r"(?i)\bmushlove\b", "MushLove", t)
    return re.sub(r"(?i)\bgromush\b", "GroMush", t)  # R1: the brand is always "GroMush"


def build_sections(tokens, slug, report):
    sections, cur, skipping = [], None, False
    for kind, text in tokens:
        if kind in ("h1", "h2") and plain(text).lower().startswith(DROP_STRIP_START):
            skipping = True
            if cur is not None:
                cur["bakstijlen"] = True
            continue
        if skipping:
            if kind == "h2":
                skipping = False
            else:
                continue
        if kind == "h2":
            title = re.sub(r"^\d+\s*·\s*", "", plain(text)).strip()
            if cur is not None and not cur["raw"] and cur["role"] in ("availability",) and "beschikbaar" in title.lower():
                cur["lead"] = title  # "02 · Beschikbaarheid" then "Wanneer is X beschikbaar?"
                continue
            cur = {"role": role_for(text), "title": title, "raw": []}
            sections.append(cur)
            continue
        if cur is None:
            continue
        cur["raw"].append((kind, text))
    out = []
    for sec in sections:
        if sec["role"] in DROP_ROLES:
            report.append(f"{slug}: dropped section '{sec['title']}' (R16: nutrition or research text)")
            continue
        blocks = to_blocks(sec, slug, report)
        if not blocks and sec["role"] not in ("others", "order"):
            continue
        item = {"role": sec["role"], "title": sentence_case(sec["title"])}
        if sec.get("lead"):
            item["lead"] = sec["lead"]
        item["blocks"] = blocks
        out.append((item, sec.get("bakstijlen", False)))
    return out


def to_blocks(sec, slug, report):
    raw = [(k, t) for k, t in sec["raw"] if not (k in ("p", "li", "oli", "h3") and is_drop(t))]
    blocks, i = [], 0
    facts_roles = ("about", "audiences")
    while i < len(raw):
        kind, text = raw[i]
        nxt = raw[i + 1] if i + 1 < len(raw) else None
        if kind == "table":
            blocks.append({"table": text})
        elif kind == "h1":
            blocks.append({"big": sentence_case(text)})
        elif sec["role"] in facts_roles and kind in ("h3", "p") and is_label(text) and nxt and nxt[0] == "p" \
                and not is_label(nxt[1]):
            label = sentence_case(text)
            if label.lower() in FACT_SKIP_LABELS:
                report.append(f"{slug}: dropped '{sec['title']}' item {label}: {plain(nxt[1])!r} (R16)")
            else:
                if blocks and "facts" in blocks[-1]:
                    blocks[-1]["facts"].append([label, nxt[1]])
                else:
                    blocks.append({"facts": [[label, nxt[1]]]})
            i += 2
            continue
        elif kind == "h3":
            blocks.append({"h": sentence_case(text)})
        elif kind == "li" and sec["role"] == "order" and plain(text).lower().startswith(ORDER_SKIP_LABELS):
            pass
        elif kind == "li":
            if blocks and "ul" in blocks[-1]:
                blocks[-1]["ul"].append(text)
            else:
                blocks.append({"ul": [text]})
        elif kind == "oli":
            if blocks and "ol" in blocks[-1]:
                blocks[-1]["ol"].append(text)
            else:
                blocks.append({"ol": [text]})
        elif kind == "p":
            m = re.match(r"^\*{0,2}GroMush-tip:?\*{0,2}:?\s*(.*)$", text, re.I)
            p = plain(text)
            if m:
                if not m.group(1) and nxt and nxt[0] == "p":
                    blocks.append({"tip": nxt[1]})
                    i += 2
                    continue
                blocks.append({"tip": m.group(1)})
            elif re.match(r"^Belangrijk\s*:", p):
                blocks.append({"warning": re.sub(r"^\**Belangrijk\s*:\**\s*", "", text)})
            elif re.match(r"^Indicatieve", p):
                blocks.append({"note": text})
            elif p.isupper() and len(p) <= 80:
                blocks.append({"big": sentence_case(text)})
            elif len(p) <= 60 and not p.endswith(".") and nxt and nxt[0] in ("table", "li", "oli"):
                blocks.append({"h": p.rstrip(":")})
            else:
                blocks.append({"p": text})
        i += 1
    if sec["role"] == "others":
        blocks = [b for b in blocks if "p" in b][:1]  # the page generates the variety links
    return blocks


def header(lines, slug, report):
    """Intro paragraphs and caps labels from the lines between the name and the first section."""
    intro, labels, tagline = [], [], None
    for kind, text in parse_body(lines):
        p = plain(text)
        if not p or is_drop(text):
            continue
        if kind == "h2" and not re.search(r"\*|·", text) and len(p) < 70 and "mush" not in p.lower():
            tagline = tagline or p
            continue
        if kind in ("h1", "h2", "h3", "table"):
            continue
        if re.search(r"(?i)\b(binnenkweek|buitenkweek|binnen|buiten)\b", p) and (p.isupper() or "·" in p or ":" in p) \
                and len(p) < 120:
            for part in re.split(r"\s*·\s*", p):
                part = part.strip(" -")
                if part and part.isupper() and not re.search(r"(?i)kweek|januari|december|maart|mei|juni|juli|"
                                                              r"augustus|september|oktober|november|lente|zomer|"
                                                              r"herfst|winter|medical", part):
                    labels.append(sentence_case(part))
            continue
        if p.isupper() and "·" in p:
            labels += [sentence_case(x) for x in re.split(r"\s*·\s*", p) if x and "MEDICAL" not in x]
            continue
        if len(p) < 40 and not p.endswith("."):
            continue  # common name, Latin, season lines: varieties.json holds them
        if kind == "li":
            if intro and "ul" in intro[-1]:
                intro[-1]["ul"].append(text)
            else:
                intro.append({"ul": [text]})
            continue
        if tagline is None and len(p) < 140 and not intro and "·" not in p:
            tagline = p
            continue
        intro.append({"p": text})
    return tagline, labels, intro


def apply_edits(value, slug, report):
    if isinstance(value, dict):
        return {k: apply_edits(v, slug, report) for k, v in value.items()}
    if isinstance(value, list):
        out = []
        for v in value:
            r = apply_edits(v, slug, report)
            if r is not None and not (isinstance(r, dict) and any(x is None or x == [] for x in r.values())) \
                    and not (isinstance(r, list) and len(r) == 2 and r[1] is None):
                out.append(r)
        return out
    if isinstance(value, str):
        for a, b in TYPOS:
            if a in value:
                report.append(f"{slug}: typo {a!r} -> {b!r}")
                value = value.replace(a, b)
        kept = []
        for sentence in re.split(r"(?<=[.!?])\s+", value):
            if any(re.search(p, plain(sentence)) for p in DROP_SENTENCES):
                report.append(f"{slug}: dropped sentence {sentence!r}")
            else:
                kept.append(sentence)
        value = " ".join(kept).strip()
        for who, old, new in EDITS:
            if who in ("*", slug) and old in value:
                report.append(f"{slug}: edited {old!r} -> {new!r}")
                value = value.replace(old, new or "").strip()
        return value or None
    return value


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def run(check=False):
    report, written = [], []
    for doc, tier in (("select.txt", "select"), ("exclusive.txt", "exclusive")):
        lines = (SRC / doc).read_text(encoding="utf-8").splitlines()
        for name, chunk in chunks(lines):
            slug = slugify(name)
            first = next((n for n, l in enumerate(chunk) if re.match(r"^##\s", l) and role_for(l[3:]) == "about"), None)
            if first is None:
                report.append(f"{slug}: no 'Alles over' section found")
                continue
            tagline, labels, intro = header(chunk[1:first], slug, report)
            sections = build_sections(parse_body(chunk[first:]), slug, report)
            copy = {"_source": f"Anthony's {tier.title()} doc (10 Dec 2026) via tools/import_copy.py; edits listed in "
                               "specs/2026-12-08-site-v2/edits-anthony.md"}
            if tagline:
                copy["tagline"] = tagline
            if labels:
                copy["labels"] = list(dict.fromkeys(labels))
            copy["intro"] = intro
            copy["bakstijlen"] = any(b for _, b in sections)
            copy["sections"] = [s for s, _ in sections]
            copy = apply_edits(copy, slug, report)
            for sec in copy["sections"]:
                for block in sec["blocks"]:
                    if "facts" in block:
                        block["facts"] = [f for f in block["facts"] if len(f) == 2]
                sec["blocks"] = [b for b in sec["blocks"] if all(v for v in b.values())]
            if not check:
                OUT.mkdir(parents=True, exist_ok=True)
                (OUT / f"{slug}.json").write_text(json.dumps(copy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            written.append(slug)
    for line in report:
        print(line)
    print(f"{len(written)} varieties: {', '.join(written)}")
    return 0


if __name__ == "__main__":
    sys.exit(run("--check" in sys.argv[1:]))
