"""Build explorer.html, a standalone page for looking up any message and scenario.

Run from the repository root: python3 explore.py (after python3 figures.py).
The page embeds its data and makes no network requests.
"""

import json
from pathlib import Path

from figures import OUT, PLAIN, read

HERE = Path(__file__).resolve().parent

# Plain-language names for each tested setting; {} is the step value.
SETTINGS = {
    "base": "Baseline: 2 counter bits, sync every 1,000 ms, 10 ms wait to rejoin",
    "C1": "Send {} counter bits in each frame",
    "C1fd": "Send {} counter bits, in a longer CAN FD frame",
    "C1+C4": "Send {} counter bits and rejoin the bus at once",
    "C2": "Try {} extra counter values",
    "C3": "Sync every {} ms",
    "C4": "Wait {} ms before rejoining the bus",
    "C5": "Sync on request, answered after {} ms",
}

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>When can a car's message be trusted again? Explorer</title>
<style>
*{box-sizing:border-box}
body{background:#f9f9f9;color:#191919;font:17px/1.55 Helvetica,Arial,sans-serif;margin:0 auto;padding:32px 5%;max-width:1080px}
h1{font-size:clamp(30px,5vw,46px);line-height:1.1;margin:8px 0 14px}
h2{font-size:24px;margin:40px 0 8px}
p{max-width:760px}
.kicker{font-size:13px;font-weight:700;letter-spacing:.08em;color:#666}
section{background:#fff;border:1px solid rgba(11,11,11,.1);border-radius:12px;padding:22px;margin-top:14px}
svg{width:100%;height:auto;display:block}
.controls{display:flex;gap:14px;flex-wrap:wrap}
label{font-size:14px;font-weight:700;flex:1 1 220px}
select{font:inherit;width:100%;display:block;padding:9px;background:#fff;border:1px solid #c2c2c2;border-radius:8px;margin-top:6px;color:inherit}
#headline{font-size:19px;margin:18px 0 6px}
table{width:100%;border-collapse:collapse}
th,td{border-bottom:1px solid #e7e7e7;text-align:right;padding:9px 10px;font-variant-numeric:tabular-nums;vertical-align:top}
th:first-child,td:first-child{text-align:left;padding-left:0}
th{font-size:13px;color:#666;font-weight:700}
td.ok{color:#006c10;font-weight:700}td.no{color:#b3261e;font-weight:700}
.scroll{overflow:auto}
dl{margin:0}dt{font-weight:700;margin-top:12px}dd{margin:2px 0 0;color:#444}
small,footer{color:#666;font-size:14px}
footer{margin:36px 0}
</style>
<p class="kicker">YUNFAN ZHANG · MSc THESIS RESEARCH · SIMULATION ON PUBLIC DATA</p>
<h1>When can a car's message be trusted again?</h1>
<p>Computers in a car send each other short messages many times a second. A security check (AUTOSAR SecOC) makes sure every message is genuine and fresh. When a computer drops off the network and comes back, messages can start arriving again before the check accepts them. This page lets you look up, for any of the 14 standard messages, how long a message stayed unusable in the simulation, and which settings would shorten that.</p>
<section>__FIGURE__</section>
<h2>Look up a message</h2>
<p>Pick a message, a scenario and a time budget. The budget is how long the receiving application could tolerate going without the message. Real budgets are not public, so it is given as a multiple of the message's period.</p>
<section><div class="controls">
<label>Message<select id="target"></select></label>
<label>Scenario<select id="scenario"></select></label>
<label>Budget, in message periods<select id="budget"></select></label></div>
<p id="headline" aria-live="polite"></p>
<div class="scroll"><table><thead><tr><th>Setting</th><th>Typical outage (median), ms</th><th>95% of runs within, ms</th><th>Longest outage, ms</th><th>Most messages lost</th><th>Frame size, bytes</th><th>Chance a forged message is accepted</th><th>Within budget?</th></tr></thead><tbody id="results"></tbody></table></div>
<p><small>Each row summarises 144 simulated runs: three levels of network traffic and 48 different start times. "Longest" is the largest value seen in these runs, not a proven worst case. The last two columns show what a setting costs in frame space and in protection against forgery.</small></p></section>
<h2>What the settings change, and what they cost</h2>
<section><dl>
<dt>More counter bits in each frame</dt><dd>The receiver can catch up after more missed messages by itself. Costs space in the frame: a longer frame and more network traffic, or, in the one message whose frame is already full, a shorter MAC (unless it moves to a larger CAN FD frame).</dd>
<dt>Try extra counter values</dt><dd>The receiver also checks a few counter values ahead. Each extra try slightly raises the chance that a forged message is accepted, and adds checking work.</dd>
<dt>Sync more often</dt><dd>The counters are brought back in step sooner. Costs extra synchronisation messages on the network.</dd>
<dt>Wait less before rejoining the bus</dt><dd>A computer that dropped off returns sooner. A faulty computer also returns sooner and more often.</dd>
<dt>Sync on request</dt><dd>A computer that comes back asks for a synchronisation message straight away. Costs two extra frames per request; requests must themselves be protected and rate-limited.</dd>
</dl><p><small>Meeting the budget alone does not make a setting safe to use; the costs above have to be weighed too.</small></p></section>
<footer>Simulation only, on a public set of example messages. No vehicle measurements, company data or claims about any production car. Data and scripts: the repository this page came from.</footer>
<script>
const data=__DATA__, scenarios=__SCENARIOS__, names=__SETTINGS__, get=id=>document.getElementById(id);
const fmt=(v,d)=>Number(v).toLocaleString('en-GB',{minimumFractionDigits:d,maximumFractionDigits:d});
for(const t of [...new Set(data.map(r=>r.target))]){const p=Number(data.find(r=>r.target===t).period_ms);get('target').add(new Option(t+': sent every '+fmt(p,0)+' ms',t));}
for(const [a,d] of Object.entries(scenarios))get('scenario').add(new Option(d,a));
for(const b of [1,2,3,5,10,20,50])get('budget').add(new Option(b+(b===1?' period':' periods'),b,false,b===10));
function odds(p){const n=1/Number(p);return '1 in '+(n>=1e7?fmt(n/1e6,0):fmt(n/1e6,1))+' million';}
function label(r){if(r.cm==='base')return names.base;const t=names[r.cm].replace('{}',r.step);return r.cm==='C2'&&r.step==='1'?t.replace('values','value'):t;}
function update(){
  const rows=data.filter(r=>r.target===get('target').value&&r.attack===get('scenario').value);
  const base=rows.find(r=>r.cm==='base'),period=Number(base.period_ms),budget=Number(get('budget').value)*period;
  const ok=rows.filter(r=>r.cm!=='base'&&Number(r.max_ms)<=budget).length;
  get('headline').textContent='Longest outage with the baseline: '+fmt(base.max_ms,0)+' ms ('+fmt(base.max_ms/period,1)+' periods). Budget: '+fmt(budget,0)+' ms. '+(Number(base.max_ms)<=budget?'The baseline already meets it.':ok+' of '+(rows.length-1)+' tested settings meet it.');
  rows.sort((a,b)=>(b.cm==='base')-(a.cm==='base')||Number(a.max_ms)-Number(b.max_ms));
  get('results').replaceChildren();
  for(const r of rows){
    const fits=Number(r.max_ms)<=budget,tr=get('results').insertRow();
    for(const s of [label(r),fmt(r.median_ms,1),fmt(r.p95_ms,1),fmt(r.max_ms,1),r.max_lost,r.frame_bytes,odds(r.p_forge),fits?'Yes':'No'])tr.insertCell().textContent=s;
    tr.lastChild.className=fits?'ok':'no';
  }
}
document.querySelectorAll('select').forEach(el=>el.onchange=update);update();
</script></html>
"""


def build(dest=HERE):
    figure = (OUT / "two-finish-lines.svg").read_text().strip()
    rows = read("cells.csv")
    html = (
        PAGE.replace("__FIGURE__", figure)
        .replace("__DATA__", json.dumps(rows, separators=(",", ":")).replace("<", "\\u003c"))
        .replace("__SCENARIOS__", json.dumps(PLAIN))
        .replace("__SETTINGS__", json.dumps(SETTINGS))
    )
    (dest / "explorer.html").write_text(html)
    print("Wrote explorer.html")


if __name__ == "__main__":
    build()
