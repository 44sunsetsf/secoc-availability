"""Leave-one-period-out pilot. Offline, public numeric cases only. Python 3.11+."""

import csv
import hashlib
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
DATA = HERE / "data" if (HERE / "data/cells.csv").exists() else HERE.parent / "results"
MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
QUESTIONS = {
    "consequence": "Does baseline maximum loss exceed 5 messages? A=no B=yes",
    "severity": "Baseline severity from worst delay / budget? A=at most 1 B=above 1 but below 10 C=10 or higher",
    "candidate": "Does candidate C5(10) meet the delay budget? A=no B=yes",
}
SCENARIOS = {
    "A1": "receiver offline",
    "A2": "sender offline, counter held",
    "A2+adv": "sender offline, counter advances",
    "A3": "repeated sender outage, counter held",
    "A3+adv": "repeated sender outage, counter advances",
    "A4": "receiver restart",
}


def cases():
    grouped = {}
    with (DATA / "cells.csv").open() as f:
        for r in csv.DictReader(f):
            p = int(float(r["period_ms"]))
            if r["cm"] == "base" or (r["cm"], r["step"]) == ("C5", "10"):
                d = grouped.setdefault((r["attack"], p), dict(base=0, candidate=0, lost=0))
                if r["cm"] == "base":
                    d["base"] = max(d["base"], float(r["max_ms"]))
                    d["lost"] = max(d["lost"], int(r["max_lost"]))
                else:
                    d["candidate"] = max(d["candidate"], float(r["max_ms"]))
    return grouped


def label(r, p, field):
    if field == "consequence":
        return "AB"[r["lost"] > 5]
    if field == "severity":
        return "A" if r["base"] <= 5 * p else ("B" if r["base"] < 50 * p else "C")
    if field == "candidate":
        return "AB"[r["candidate"] <= 5 * p]
    raise KeyError(field)


def swap(text, field):
    import re

    labels = "ABC" if field == "severity" else "AB"
    return re.sub(r"\b[ABC]\b", lambda m: m[0].translate(str.maketrans(labels, labels[::-1])), text)


def tasks(reverse=False):
    data = cases()
    for (a, p), r in sorted(data.items()):
        others = [(q, v) for (b, q), v in sorted(data.items()) if b == a and q != p]
        for field, question in QUESTIONS.items():
            for arm in ("alone", "other_periods"):
                prompt = (
                    f"Classify a simulated message stream. Scenario: {SCENARIOS[a]}. "
                    "C5(10) requests synchronisation with a 10 ms reply delay. "
                    "Budget is 5 periods. " + question + "\n"
                )
                if arm == "other_periods":
                    for q, v in others:
                        prompt += (
                            f"Example: period {q} ms, baseline {v['base']} ms, "
                            f"loss {v['lost']}, candidate {v['candidate']} ms. "
                            f"Answer {label(v,q,field)}.\n"
                        )
                prompt += f"Period {p} ms, budget {5*p} ms. Reply with one letter."
                if reverse:
                    prompt = swap(prompt, field)
                yield dict(
                    scenario=a,
                    period_ms=p,
                    field=field,
                    arm=arm,
                    references=" ".join(str(q) for q, _ in others) if arm != "alone" else "",
                    prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                ), prompt, label(r, p, field)


def infer(reverse=False):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(4)
    torch.manual_seed(0)
    opts = dict(revision=REVISION, local_files_only=True, trust_remote_code=False)
    tok = AutoTokenizer.from_pretrained(MODEL, **opts)
    model = AutoModelForCausalLM.from_pretrained(MODEL, use_safetensors=True, **opts).eval()
    ids = {x: tok.encode(x, add_special_tokens=False) for x in "ABC"}
    if any(len(i) != 1 for i in ids.values()):
        raise RuntimeError("single-token options required")
    with torch.inference_mode():
        for i, (meta, prompt, gold) in enumerate(tasks(reverse), 1):
            t = tok.apply_chat_template(
                [dict(role="user", content=prompt)], add_generation_prompt=True, return_tensors="pt"
            )
            logits = model(t, use_cache=False, num_logits_to_keep=1).logits[0, -1]
            options = "ABC" if meta["field"] == "severity" else "AB"
            pick = max(options, key=lambda x: logits[ids[x][0]].item())
            if reverse:
                pick = swap(pick, meta["field"])
            yield {**meta, "prediction": pick, "gold": gold}
            if i % 24 == 0:
                print(i, flush=True)


def evaluate(reverse=False):
    with (DATA / ("reversed.csv" if reverse else "pilot.csv")).open() as f:
        rows = list(csv.DictReader(f))
    protocol = list(tasks(reverse))
    if len(rows) != len(protocol):
        raise ValueError("incomplete or duplicated trial set")
    for (meta, _, gold), r in zip(protocol, rows):
        if any(str(v) != r[k] for k, v in meta.items()) or r["gold"] != gold:
            raise ValueError(f"mismatched protocol {meta}")
        if r["prediction"] not in list("ABC" if r["field"] == "severity" else "AB"):
            raise ValueError("invalid answer")
    metrics = []
    for field in QUESTIONS:
        a = [r for r in rows if r["field"] == field and r["arm"] == "alone"]
        b = [r for r in rows if r["field"] == field and r["arm"] == "other_periods"]
        # Simple non-generative prior, trained without the entire held-out period.
        prior = []
        for r in a:
            y = [s["gold"] for s in a if s["period_ms"] != r["period_ms"]]
            prior.append(max(sorted(set(y)), key=y.count))

        def counts(ys):
            if len(a) != len(ys):
                raise ValueError("incomplete prediction arm")
            ok = [s["gold"] == x for s, x in zip(a, ys)]
            balanced = mean(
                mean(x for x, r in zip(ok, a) if r["gold"] == c) for c in set(r["gold"] for r in a)
            )
            return sum(ok), round(balanced, 4)

        metrics.append(
            dict(
                field=field,
                n=len(a),
                prior=counts(prior),
                alone=counts([r["prediction"] for r in a]),
                context=counts([r["prediction"] for r in b]),
            )
        )
    return metrics


if __name__ == "__main__":
    import sys

    reverse = "--reverse" in sys.argv
    if "--infer" in sys.argv:
        rows = list(infer(reverse))
        with (DATA / ("reversed.csv" if reverse else "pilot.csv")).open("w") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    print(evaluate(reverse))
