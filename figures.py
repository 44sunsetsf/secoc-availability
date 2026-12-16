"""Draw the three figures used in README.md, from the published CSV files.

Run from the repository root: python3 figures.py
Only Python's standard library is needed. The numbers drawn here are checked
by test_evidence.py.
"""

import csv
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
# In the public repository the data sit in data/; in the private working copy, in ../results.
DATA = HERE / "data" if (HERE / "data" / "cells.csv").exists() else HERE.parent / "results"
OUT = HERE / "figures"

# Plain-language names for the six scenarios, in the order used everywhere.
PLAIN = {
    "A1": "Receiver knocked off the bus",
    "A2": "Sender knocked off, its counter pauses",
    "A2+adv": "Sender knocked off, its counter keeps running",
    "A3": "Sender knocked off repeatedly, counter pauses",
    "A3+adv": "Sender knocked off repeatedly, counter keeps running",
    "A4": "Receiver restarts",
}
BUDGET_PERIODS = 10

# Reference palette (dataviz skill): light surface, text inks, two categorical
# slots, status colours for accepted/rejected, neutral greys.
SURFACE, INK, INK2 = "#ffffff", "#191919", "#666666"
GRID, AXIS, NEUTRAL, BAND = "#e7e7e7", "#c2c2c2", "#c2c2c2", "#efefef"
BLUE, ORANGE = "#257de0", "#f47230"
GOOD, CRITICAL = "#0aac23", "#dc3c3d"
FONT = "Helvetica, Arial, sans-serif"


def read(name):
    with (DATA / name).open() as f:
        return list(csv.DictReader(f))


def paired_counts():
    """Runs per scenario where the longest wait for an accepted message was
    longer than the longest wait for a delivered message."""
    longer, total = Counter(), Counter()
    for r in read("paired.csv"):
        total[r["attack"]] += 1
        longer[r["attack"]] += float(r["delta_ms"]) > 0
    return {a: (longer[a], total[a]) for a in PLAIN}


def budget_outcomes(periods=BUDGET_PERIODS):
    """For each scenario: messages already within budget, brought within budget
    by at least one tested setting, and still over budget with every setting."""
    rows = read("cells.csv")
    out = {a: Counter() for a in PLAIN}
    for r in rows:
        if r["cm"] != "base":
            continue
        t, a = r["target"], r["attack"]
        limit = periods * float(r["period_ms"])
        if float(r["max_ms"]) <= limit:
            out[a]["ok"] += 1
        elif any(
            x["target"] == t and x["attack"] == a and float(x["max_ms"]) <= limit for x in rows
        ):
            out[a]["fixed"] += 1
        else:
            out[a]["over"] += 1
    return out


def svg(width, height, title, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="t">'
        f"<title id=\"t\">{title}</title>"
        f'<rect width="{width}" height="{height}" rx="12" fill="{SURFACE}"/>'
        f'<g font-family="{FONT}">{body}</g></svg>\n'
    )


def text(x, y, s, size=14, color=INK, weight="normal", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{s}</text>'
    )


def bar(x, y, w, h, color, r=4):
    """Horizontal bar, square at the baseline (left), rounded at the data end."""
    if w <= 0:
        return ""
    r = min(r, w / 2, h / 2)
    return (
        f'<path d="M{x},{y} H{x+w-r} Q{x+w},{y} {x+w},{y+r} V{y+h-r} '
        f'Q{x+w},{y+h} {x+w-r},{y+h} H{x} Z" fill="{color}"/>'
    )


def how_it_works():
    W, H = 960, 340
    b = [
        text(32, 42, "What happens when a computer in the car is knocked off the network", 20, INK, "bold"),
        text(32, 66, "Schematic, not to scale. One message, sent at a fixed rate.", 14, INK2),
    ]
    y = 150
    # Phases along the time axis.
    off0, off1, sync = 236, 420, 668
    back = sync + 34  # first message accepted after the sync
    b.append(f'<rect x="{off0}" y="{y-34}" width="{off1-off0}" height="54" rx="6" fill="{BAND}"/>')
    b.append(text((off0 + off1) / 2, y - 2, "Off the bus:", 13, INK2, anchor="middle"))
    b.append(text((off0 + off1) / 2, y + 14, "nothing gets through", 13, INK2, anchor="middle"))

    def tick(x, ok):
        c, glyph = (GOOD, "M-4,0 L-1,3 L4,-3") if ok else (CRITICAL, "M-3,-3 L3,3 M3,-3 L-3,3")
        return (
            f'<g transform="translate({x},{y-7})"><circle r="9" fill="{c}" stroke="{SURFACE}" stroke-width="2"/>'
            f'<path d="{glyph}" stroke="#ffffff" stroke-width="2" fill="none" stroke-linecap="round"/></g>'
        )

    for x in range(56, off0 - 10, 34):
        b.append(tick(x, True))
    for x in range(off1 + 20, sync - 14, 34):
        b.append(tick(x, False))
    for x in range(back, 930, 34):
        b.append(tick(x, True))
    b.append(
        f'<g transform="translate({sync},{y-7})"><rect x="-8" y="-8" width="16" height="16" rx="2" '
        f'transform="rotate(45)" fill="{BLUE}" stroke="{SURFACE}" stroke-width="2"/></g>'
    )
    # Labels above the phases, and the sync label below its marker.
    b.append(text(56, y - 40, "Accepted", 13, INK, "bold"))
    b.append(text(off1 + 12, y - 40, "Back on the bus, but rejected:", 13, INK, "bold"))
    b.append(text(off1 + 12, y - 24, "the security counters are out of step", 13, INK2))
    b.append(text(sync + 26, y - 40, "Accepted again", 13, INK, "bold"))
    b.append(text(sync, y + 30, "Sync message: the counters agree again", 13, INK2, anchor="middle"))
    # Time axis.
    b.append(f'<line x1="32" y1="{y+48}" x2="920" y2="{y+48}" stroke="{AXIS}" stroke-width="1.5"/>')
    b.append(f'<path d="M920,{y+43} L930,{y+48} L920,{y+53} Z" fill="{AXIS}"/>')
    b.append(text(930, y + 68, "time", 12, INK2, anchor="end"))

    def brace(x0, x1, yy, label, sub=None):
        parts = [
            f'<path d="M{x0},{yy-6} V{yy} H{x1} V{yy-6}" stroke="{INK2}" stroke-width="1.5" fill="none"/>',
            text((x0 + x1) / 2, yy + 18, label, 13, INK, anchor="middle"),
        ]
        if sub:
            parts.append(text((x0 + x1) / 2, yy + 34, sub, 12, INK2, anchor="middle"))
        return "".join(parts)

    b.append(brace(off0, off1, y + 80, "Time off the bus"))
    b.append(brace(off1, back, y + 80, "Extra wait caused by the security check"))
    b.append(brace(off0, back, y + 134, "Outage: no usable message", "what this project measures, in milliseconds and lost messages"))
    return svg(W, H, "Schematic: a message is unavailable while a computer is off the bus and until the first message accepted after the security counters are back in step", "".join(b))


def two_finish_lines(counts):
    rows = list(PLAIN)
    W, top, step = 960, 118, 42
    H = top + step * len(rows) + 46
    x0, span = 470, 400
    b = [
        text(32, 40, "Share of simulated runs where the security check made the longest wait longer", 20, INK, "bold"),
        text(32, 64, "Baseline settings. Each run measured twice: until a message arrives, and until a message is accepted.", 14, INK2),
        text(32, 84, "2,016 runs per scenario (14 messages × 144 runs), all message rates and traffic levels together.", 14, INK2),
    ]
    for p in (0, 25, 50, 75, 100):
        x = x0 + span * p / 100
        b.append(f'<line x1="{x}" y1="{top-10}" x2="{x}" y2="{top+step*len(rows)-14}" stroke="{GRID}" stroke-width="1"/>')
        b.append(text(x, top + step * len(rows) + 4, f"{p}%", 12, INK2, anchor="middle"))
    for i, a in enumerate(rows):
        n, tot = counts[a]
        y = top + step * i
        b.append(text(32, y + 12, PLAIN[a], 14))
        w = span * n / tot
        b.append(bar(x0, y - 2, w, 20, BLUE))
        share = 100 * n / tot
        label = "0%" if n == 0 else (f"{share:.0f}%" if share >= 10 else f"{share:.1f}%")
        b.append(text(x0 + w + 8, y + 13, label, 14, INK, "bold"))
    b.append(f'<line x1="{x0}" y1="{top-10}" x2="{x0}" y2="{top+step*len(rows)-14}" stroke="{AXIS}" stroke-width="1"/>')
    return svg(W, H, "Share of baseline runs per scenario where the security check made the longest wait longer", "".join(b))


def fixes(outcomes):
    rows = list(PLAIN)
    W, top, step = 960, 132, 44
    H = top + step * len(rows) + 30
    x0, span = 470, 440
    unit = span / 14
    parts = [("ok", NEUTRAL, INK, "Already within budget"), ("fixed", BLUE, "#ffffff", "Brought within budget by a tested setting"), ("over", ORANGE, "#ffffff", "Still over budget with every tested setting")]
    b = [
        text(32, 40, f"How many messages miss a budget of {BUDGET_PERIODS} periods, and can a setting fix them?", 20, INK, "bold"),
        text(32, 64, "14 messages per scenario. The budget is 10 times the message's period, for example 50 ms for a message sent every 5 ms.", 14, INK2),
    ]
    lx = 32
    for key, color, _, name in parts:
        b.append(f'<rect x="{lx}" y="90" width="14" height="14" rx="3" fill="{color}"/>')
        b.append(text(lx + 20, 102, name, 13, INK2))
        lx += 20 + len(name) * 6.9 + 28
    for i, a in enumerate(rows):
        y = top + step * i
        b.append(text(32, y + 18, PLAIN[a], 14))
        x = x0
        for key, color, ink, _ in parts:
            n = outcomes[a][key]
            if n:
                w = n * unit - 2
                b.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="28" rx="4" fill="{color}"/>')
                b.append(text(f"{x+8:.1f}", y + 19, n, 13, ink, "bold"))
                x += n * unit
    return svg(W, H, f"Messages per scenario within a {BUDGET_PERIODS}-period budget, fixed by a tested setting, or still over", "".join(b))


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "how-it-works.svg").write_text(how_it_works())
    (OUT / "two-finish-lines.svg").write_text(two_finish_lines(paired_counts()))
    (OUT / "fixes.svg").write_text(fixes(budget_outcomes()))
    print("Wrote", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
