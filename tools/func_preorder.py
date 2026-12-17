"""Functional gate of the Bestel pre-order (v2 S9 gate; PRD AC6, AC7, AC8, AC9, AC18, R11 no-JS).

usage: python3 -I tools/func_preorder.py <base-url>       e.g. http://127.0.0.1:8766/
Runs the phases of tools/func_preorder.js in one headless Chrome (so localStorage carries across pages), then the
AC9 rollover (waits 61 s) and a no-JS load of /bestel/ (the next close date as text, the native mailto form).
Prints one line per phase and "func_preorder ok", or "func_preorder FAIL" with exit 1.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdp import launch, viewport, evaluate, navigate, stop  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "func_preorder.js"), encoding="utf-8") as f:
    PROBE = f.read()

NOJS = """JSON.stringify({close:(document.querySelector('[data-cd-date]')||{}).textContent||'',
rule:(document.querySelector('.po-clock-rule')||{}).textContent||'',
rounds:[...document.querySelectorAll('[data-cd-round]')].map(d=>d.textContent),
digitsHidden:!!(document.querySelector('[data-cd-digits]')||{}).hidden,
action:(document.querySelector('form[data-form=preorder]')||{getAttribute:()=>''}).getAttribute('action'),
boxes:document.querySelectorAll('form[data-form=preorder] input[type=checkbox]').length})"""


def run(ws, url, phase, width=1280):
    navigate(ws, url, settle=0.3)
    evaluate(ws, f"window.__phase={json.dumps(phase)}")
    return evaluate(ws, PROBE)


def main(argv):
    if not argv:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    base = argv[0].rstrip("/")
    bestel, product = base + "/bestel/", base + "/zwammen/blanco-mush/"
    results = []
    proc, ws = launch()
    try:
        viewport(ws, 1280)
        for url, phase in ((bestel, "bestel"), (bestel, "tick"), (product, "product"), (bestel, "back"),
                           (product, "cleared"), (bestel, "ticked"), (bestel, "dst"), (bestel, "clock")):
            results.append((phase, run(ws, url, phase)))
        time.sleep(61)
        evaluate(ws, "window.__phase='rollover'")
        results.append(("rollover", evaluate(ws, PROBE)))
    finally:
        stop(proc)
    proc, ws = launch()
    try:
        viewport(ws, 390)
        ws.send("Emulation.setScriptExecutionDisabled", {"value": True})
        ws.send("Page.navigate", {"url": bestel})
        time.sleep(3)  # with scripts disabled no promise resolves: wait instead (as tools/nojs.py)
        report = json.loads(evaluate(ws, NOJS))
        fails = []
        if not report["close"] or not report["rule"].startswith("Een bestelronde sluit"):
            fails.append("no close date or rule as text")
        if len(report["rounds"]) != 3 or not all(report["rounds"]):
            fails.append(f"rounds {report['rounds']}")
        if not report["digitsHidden"]:
            fails.append("digits visible without JS")
        if not (report["action"] or "").startswith("mailto:info@gromush.be?subject=Pre-order"):
            fails.append(f"form action {report['action']!r}")
        if report["boxes"] < 2:
            fails.append("no plain checkbox list")
        results.append(("nojs", "ok" if not fails else json.dumps(fails) + " " + json.dumps(report)))
    finally:
        stop(proc)
    bad = 0
    for phase, res in results:
        print(f"{phase}: {res}")
        bad += res != "ok"
    print("func_preorder ok" if not bad else f"func_preorder FAIL ({bad} phase(s))")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
