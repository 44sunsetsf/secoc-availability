"""Reproduce the published tables, using only Python's standard library."""

import csv
import gzip
import hashlib
from collections import defaultdict
from pathlib import Path
from statistics import median, mean

import pilot

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def rows(name):
    p = DATA / name
    with gzip.open(p, "rt") if name.endswith(".gz") else p.open() as f:
        yield from csv.DictReader(f)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def key(r):
    return tuple(r[x] for x in ("target", "attack", "cm", "step"))


def audit():
    groups = defaultdict(dict)
    for r in rows("observations.csv.gz"):
        k = key(r)
        i = int(r["sample"])
        require(i not in groups[k], ("duplicate", k, i))
        groups[k][i] = (float(r["outage_ms"]), int(r["lost"]), float(r["extra_ms"]))
    cells = list(rows("cells.csv"))
    require(len(cells) == len(groups) == len({key(r) for r in cells}) == 2046, "cell count")
    for r in cells:
        k = key(r)
        g = groups[k]
        require(g.keys() == set(range(144)) and int(r["n"]) == 144, k)
        times = sorted(x[0] for x in g.values())
        base = groups[k[0], k[1], "base", ""]
        diffs = [base[i][0] - g[i][0] for i in g]
        calc = dict(
            max_ms=times[-1],
            median_ms=median(times),
            p95_ms=times[136],
            max_lost=max(x[1] for x in g.values()),
            max_residual_ms=max(x[2] for x in g.values()),
            improved=sum(d > 0 for d in diffs),
            worse=sum(d < 0 for d in diffs),
            mean_saved_ms=round(mean(diffs), 4),
        )
        for name, val in calc.items():
            require(float(r[name]) == val, (k, name))
    print("Validated 294,624 observations in 2,046 cells.")
    pairs = defaultdict(list)
    seen = set()
    for r in rows("paired.csv"):
        k = r["target"], r["attack"], int(r["sample"])
        require(k not in seen, k)
        seen.add(k)
        a, b, d = (float(r[n]) for n in ("accepted_gap_ms", "received_gap_ms", "delta_ms"))
        expected = groups[k[0], k[1], "base", ""][k[2]]
        require(a == expected[0] and 0 <= b <= a and round(a - b, 3) == d, k)
        require(int(r["rejections"]) > 0 or d == 0, k)
        pairs[r["attack"]].append(d / float(r["period_ms"]))
    require(len(seen) == 12096 and len(pairs) == 6, "pair count")
    for a, v in sorted(pairs.items()):
        print(
            f"{a:7} {sum(x>0 for x in v):4}/{len(v)} positive differences, peak {max(v):.3f} periods"
        )
    comparisons = list(rows("comparison.csv"))
    excess = [
        round(float(r["sim_outage_ms"]) - float(r["bound_outage_ms"]), 3) for r in comparisons
    ]
    require(
        (len(excess), sum(v > 0 for v in excess), sum(v > 2 for v in excess)) == (600, 124, 0),
        "coverage",
    )
    print(f"Strict coverage 476/600; +2 ms coverage 600/600; largest excess {max(excess)} ms.")
    print("Pilot: correct count and balanced accuracy")
    for r in pilot.evaluate():
        print(r)
    trial = list(rows("pilot.csv"))
    for arm in ("alone", "other_periods"):
        rs = [x for x in trial if x["arm"] == arm and x["field"] == "candidate"]
        fp = sum(x["prediction"] == "B" and x["gold"] == "A" for x in rs)
        fn = sum(x["prediction"] == "A" and x["gold"] == "B" for x in rs)
        print(arm, "false passes", fp, "false failures", fn)
    variants = defaultdict(list)
    for r in rows("sensitivity.csv.gz"):
        require(int(r["lost"]) == sum(int(r[n]) for n in ("missed", "not_sent", "rejected")), r)
        variants[r["variant"]].append(float(r["outage_ms"]))
    require(
        len(variants) == 9 and all(len(v) == 6048 for v in variants.values()), "sensitivity grid"
    )
    print("Validated loss counts for 54,432 sensitivity observations.")
    print("Reversed option labels, decoded to the original meanings:")
    for r in pilot.evaluate(True):
        print(r)
    flips = sum(x["prediction"] != y["prediction"] for x, y in zip(trial, rows("reversed.csv")))
    print(f"Changed decisions: {flips}/{len(trial)}")
    periods = {r["target"]: float(r["period_ms"]) for r in cells}
    checks = defaultdict(list)
    for r in rows("restart_check.csv"):
        checks[r["variant"]].append(r)
    require(len(checks) == 9, "restart variants")
    for v, rs in checks.items():
        require(len(rs) == len({(r["target"], r["seed"], r["load"]) for r in rs}) == 144, v)
        peaks = [
            max(float(r[k]) / periods[r["target"]] for r in rs)
            for k in ("C5_0", "C5_10", "C3_50", "C5_50")
        ]
        require(peaks == sorted(peaks), v)
    print("Checked restart comparison across 9 settings.")


if __name__ == "__main__":
    for r in rows("manifest.csv"):
        require(
            hashlib.sha256((DATA / r["file"]).read_bytes()).hexdigest() == r["sha256"], r["file"]
        )
    audit()
