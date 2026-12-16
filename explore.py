"""Build the standalone explorer and a GitHub preview from the published CSV files."""

import csv
import json
from pathlib import Path
from statistics import median
from collections import defaultdict

from pilot import DATA, SCENARIOS, evaluate

HERE = Path(__file__).resolve().parent


def read(name):
    with (DATA / name).open() as f:
        return list(csv.DictReader(f))


def figure(rows):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="455" viewBox="0 0 1000 455" role="img" aria-labelledby="title">',
        '<title id="title">Share of traces with longer gaps between accepted messages than between delivered messages</title>',
        '<rect width="1000" height="455" rx="18" fill="#102c3c"/>',
        '<g font-family="Arial, sans-serif" fill="#f3f8f6">',
    ]

    def label(x, y, s, size=18, color="#f3f8f6"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{s}</text>')

    label(35, 42, "SecOC    /    SIMULATED MESSAGE AVAILABILITY", 15, "#75ded0")
    label(35, 89, "When did the longest gap grow after verification?", 32)
    label(
        35,
        121,
        "12,096 paired observations   ·   2,016 per scenario   ·   identical delivery trace",
        18,
        "#b7cfd5",
    )
    for i, (a, desc) in enumerate(SCENARIOS.items()):
        v = [float(x["delta_ms"]) for x in rows if x["attack"] == a]
        n = sum(x > 0 for x in v)
        y = 168 + 41 * i
        label(35, y, a, 17, "#75ded0")
        label(130, y, desc, 17)
        for width, color in ((365, "#294858"), (365 * n / len(v), "#70dbca")):
            parts.append(
                f'<rect x="456" y="{y-15}" width="{width:.2f}" height="15" rx="4" fill="{color}"/>'
            )
        label(843, y, f"{100*n/len(v):.1f}%", 18)
        label(920, y, str(n), 17, "#b7cfd5")
    label(
        35,
        427,
        "Observed fractions on a fixed grid. They do not estimate real-world failure rates.",
        16,
        "#b7cfd5",
    )
    return "".join(parts) + "</g></svg>"


def build(dest):
    pairs = read("paired.csv")
    svg = figure(pairs)
    (dest / "overview.svg").write_text(svg + "\n")
    rows = read("cells.csv")
    labels = {
        "consequence": "Loss > 5 messages",
        "severity": "Severity band",
        "candidate": "Candidate within budget",
    }
    pilot = "".join(
        f'<tr><td>{labels[r["field"]]}</td><td>{r["prior"][0]}</td><td>{r["alone"][0]}</td><td>{r["context"][0]}</td></tr>'
        for r in evaluate()
    )
    html = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>SecOC · Evidence explorer</title>
<style>
*{box-sizing:border-box}body{background:#f2f5f4;color:#102c3c;font:17px/1.5 system-ui;margin:0 auto;padding:32px 5%;max-width:1120px}
header{display:flex;justify-content:space-between;font-size:13px;font-weight:650;letter-spacing:1px;color:#116760}
h1{font-size:clamp(34px,6vw,62px);letter-spacing:-.05em;line-height:1.04;margin:38px 0 18px}
p{max-width:780px}h2{font-size:27px;margin:42px 0 10px}svg{width:100%;height:auto}section{background:white;border-radius:16px;padding:24px;margin-top:18px}
.controls{display:flex;gap:14px;flex-wrap:wrap}label{font-size:14px;font-weight:600;flex:auto}select{font:inherit;width:100%;display:block;padding:10px;background:#fff;border:1px solid #92b2ad;border-radius:8px;margin-top:6px;color:inherit}
table{width:100%;border-collapse:collapse;white-space:nowrap}td,th{border-bottom:1px solid #dee7e8;text-align:right;padding:10px 12px;font-variant-numeric:tabular-nums}td:first-child,th:first-child{text-align:left;padding-left:0}th,small{font-size:14px;color:#52666e}strong{color:#08665d}#headline{font-size:20px}div.scroll{overflow:auto}td.ok{color:#10766b}td.no{color:#9e3f24}footer{margin:40px 0;font-size:14px}
@media(max-width:600px){section{padding:14px}header{font-size:10px}.art svg{width:710px}.art{overflow:auto}body{font-size:15px}}
</style>
<header><span>YUNFAN ZHANG / MSc RESEARCH</span><span>PUBLIC DATA · OFFLINE</span></header>
<h1>Delivered, but not accepted</h1>
<p>A receiver can be back online while applications still wait for usable messages. Compare the longest gaps in the same simulated trace using two definitions of success.</p>
<div class="art">__SVG__</div>
<h2>01 &nbsp; Explore a message</h2>
<p>Choose a message, scenario and hypothetical budget. Each row covers three offered loads and 48 timings per load. The maximum is the largest observation in this grid.</p>
<section><div class="controls"><label>Message<select id="target"></select></label><label>Scenario<select id="scenario"></select></label><label>Budget in periods<select id="budget"></select></label></div>
<p id="headline" aria-live="polite"></p><div class="scroll"><table><thead><tr><th>Variant</th><th>Median ms</th><th>P95 ms</th><th>Max ms</th><th>Max lost</th><th>Meets budget</th></tr></thead><tbody id="results"></tbody></table></div>
<p><small>C1 · counter width (bits) &nbsp; C1fd · wider frame &nbsp; C2 · additional checks &nbsp; C3 · sync interval (ms) &nbsp; C4 · recovery wait (ms) &nbsp; C5 · sync reply delay (ms). C1+C4 combines a width change and a zero configured wait. Budget fit alone does not establish a safe configuration.</small></p></section>
<h2>02 &nbsp; Does more context help?</h2>
<p>Correct answers out of 24 for each question. One small model, one prompt per condition. Examples come only from other message periods.</p>
<section><div class="scroll"><table><thead><tr><th>Question</th><th>Majority prior</th><th>Model alone</th><th>With examples</th></tr></thead><tbody>__PILOT__</tbody></table></div>
<p>Context improved two raw counts and reduced the third. <strong>58 of 144 answers changed</strong> when the same choices were assigned reversed letters. The results are sensitive to prompt format.</p></section>
<footer>Simulation study · No hardware or production validation · All measurements embedded locally.</footer>
<script>
const data=__DATA__, labels=__SCENARIOS__,get=id=>document.getElementById(id);
for(const t of new Set(data.map(r=>r.target)))get('target').add(new Option(t+' / '+Number(data.find(r=>r.target===t).period_ms)+' ms',t));
for(const [a,d] of Object.entries(labels))get('scenario').add(new Option(a+' / '+d,a));
for(const b of [1,2,3,5,10,20,50])get('budget').add(new Option(b,b,false,b===10));
function update(){
const rows=data.filter(r=>r.target===get('target').value&&r.attack===get('scenario').value);
const base=rows.find(r=>r.cm==='base'), budget=Number(get('budget').value)*Number(base.period_ms);
get('headline').textContent='Baseline maximum '+base.max_ms+' ms  /  budget '+budget+' ms  /  '+rows.filter(r=>Number(r.max_ms)<=budget).length+' of '+rows.length+' settings within budget';
rows.sort((a,b)=>(b.cm==='base')-(a.cm==='base')||Number(a.max_ms)-Number(b.max_ms));
get('results').replaceChildren();
for(const r of rows){
const ok=Number(r.max_ms)<=budget,tr=get('results').insertRow();
for(const s of [r.cm==='base'?'Baseline':r.cm+' ('+r.step+')',...['median_ms','p95_ms','max_ms'].map(k=>Number(r[k]).toFixed(3)),r.max_lost,ok?'Yes':'No'])tr.insertCell().textContent=s;
tr.lastChild.className=ok?'ok':'no';}}
document.querySelectorAll('select').forEach(el=>el.onchange=update);update();
</script></html>"""
    (dest / "explorer.html").write_text(
        html.replace("__SVG__", svg)
        .replace("__PILOT__", pilot)
        .replace("__DATA__", json.dumps(rows, separators=(",", ":")).replace("<", "\\u003c"))
        .replace("__SCENARIOS__", json.dumps(SCENARIOS))
        + "\n"
    )


if __name__ == "__main__":
    build(HERE)
