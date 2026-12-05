"""Render a private, offline snapshot. Do not copy scripts, media or creator quotes."""
from collections import defaultdict
from html import escape
from pathlib import Path


def esc(value):
    return escape(str(value))


def title(key):
    return esc(key.replace("-", " ").replace("_", " ").capitalize())


def timeline(rows):
    parts = []
    for row in rows:
        d, kind = row["data"], row["kind"]
        if kind == "board":
            trace = d["_trace"]
            before, after = trace["without_rules"], trace["with_rules"]
            change = "Same order" if before == after and not trace.get("trial",{}).get("changed") else "Order changed"
            show = lambda seq: " → ".join(map(esc, seq))
            explanation = (f'<div>Before preferences · {show(before)}</div>'
                           f'<div>With preferences · {show(after)}</div>')
            if trace.get("trial",{}).get("used"):
                explanation += f'<div>With permission · {show(trace["trial"]["order"])}</div>'
            if d.get("chosen"):
                explanation += f'<div>Creator selected · {esc(d["chosen"])}</div>'
            if d.get("discarded"):
                explanation += '<div>Left off the board · '+', '.join(esc(x["title"]) for x in d["discarded"])+'</div>'
            if d.get("runtime", {}).get("intent"):
                explanation += f'<div>Intent ({esc(d["runtime"]["intent_source"])}) · {esc(d["runtime"]["intent"])}</div>'
            parts.append(f'<li><strong>{change}</strong>{explanation}</li>')
        elif kind == "presentation":
            label = esc(d["label"]) if d["label"] else "None"
            parts.append('<li><strong>Offered</strong><div>'+" → ".join(map(esc, d["offered"]))
                         +f'</div><div>Recommendation shown · {label}</div></li>')
        elif kind == "decision":
            action = {"own":"Proposed another idea", "none":"Declined all", "picked":"Picked",
                      "rejected":"Rejected", "reworked":"Reworked", "retained":"Retained"}[d["action"]]
            parts.append(f'<li><strong>{action}</strong> {esc(d.get("title",""))}</li>')
        elif kind == "cancel":
            parts.append("<li>Stopped by creator</li>")
        elif kind in ("approve", "finish"):
            parts.append("<li>"+("Script approved" if kind == "approve" else "Export checked")+"</li>")
    return "<ul>"+"".join(parts)+"</ul>"


def render(events, report, target):
    if target.suffix.lower() != ".html":
        raise ValueError("Choose an .html report path")
    rows, legacy, edits = defaultdict(list), [], {}
    for e in events:
        d = e["data"]
        key = e["series"], e["reel"]
        rows[key].append(e)
        if e["kind"] == "board" and "_trace" not in d:
            legacy.append(e)
        if e["kind"] == "feedback" and d["scope"] == "reel":
            edits[key + (d["key"],)] = d["value"]
    groups = defaultdict(list)
    for (series, reel, key), value in edits.items():
        if value != "clear":
            groups[series, key].append((reel, value))
    parts = ['''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Creative range · Pilot</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f4ee;color:#23362c;font:16px/1.5 system-ui,sans-serif}
main{max-width:970px;margin:auto;padding:36px 5vw 54px;overflow-wrap:anywhere}
header,.eyebrow{font:bold 11px/1.5 ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#96401f}
header{display:flex;justify-content:space-between;border-bottom:1px solid #b9c5bb;padding-bottom:14px;gap:12px}
h1,h2,b{font:normal clamp(42px,6vw,68px)/1.03 Georgia,serif;letter-spacing:-.04em;margin:28px 0 14px}
h2{font-size:30px}b{display:block;font-size:38px;margin:0 0 7px}
p{max-width:68ch;color:#49564f;margin:9px 0 18px}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:#c4d1c6}
.stats div{background:#e4ece1;padding:18px 14px;font-size:14px}.steps{display:flex;gap:5px;margin:22px 0 12px}
.steps i{flex:1;background:#d8dcd4;height:8px}.steps i.on{background:#155849}
article,details{border-top:1px solid #bdc7bd;padding:15px 0}article div{margin:6px 0}
summary{cursor:pointer;font-weight:600}li{margin:10px 0}small{color:#59675c;display:block;margin:14px 0}
footer{border-top:1px solid #bdc7bd;font-size:13px;color:#52665a;margin-top:28px;padding-top:15px}
@media(max-width:640px){.stats{grid-template-columns:1fr 1fr}main{padding:20px}.stats div{padding:12px}h1{font-size:40px}}
</style></head><body><main><header><span>So Cool Videos</span><span>Private pilot · Creative range</span></header>
<h1>What did memory change?</h1>''']
    total, started = report["target"], report["started"]
    parts.append(f'<div class="eyebrow">{started} of {total} new reels started</div><div class="steps">')
    parts.extend('<i class="on"></i>' if i < started else '<i></i>' for i in range(total))
    parts.append('</div><div class="stats">')
    for key, label in (("presentations","Options offered"),("decisions","Explicit responses"),
                       ("changed_order","Order changed"),("finished","Finished exports")):
        parts.append(f'<div><b>{report[key]}</b>{label}</div>')
    parts.append('</div><small>Each count is the number of distinct reels. A new draft stays on the same reel.</small>')
    if not started:
        parts.append('<p>The first new storyboard starts the pilot. Earlier projects supply context and stay outside the count.</p>')
    for reel in report["reels"]:
        key = reel["series"], reel["reel"]
        parts.append(f'<details><summary>{title(key[0])} / {title(key[1])} · {reel["boards"]} board(s)</summary>')
        parts.append(timeline(rows[key])+'</details>')
    contrasts = [(key, items) for key, items in groups.items() if len({v for _, v in items}) > 1]
    if contrasts:
        parts.append('<h2>Where past edits differ</h2><p>These decisions belong to individual reels. Revisit the intention behind each one before applying it elsewhere.</p>')
        for (series, key), items in contrasts:
            parts.append(f'<article><div class="eyebrow">{title(series)} / {title(key)}</div>')
            for reel, value in items:
                parts.append(f'<div><strong>{title(reel)}</strong> · {title(value)}</div>')
            parts.append('</article>')
    if legacy:
        parts.append('<h2>Earlier directions</h2><p>These drafts predate the pilot. Their scores describe the editorial rubric. Approval alone cannot explain a creator’s reasons.</p>')
        seen = set()
        for e in legacy:
            d = e["data"]
            top = d["directions"][0]
            key = e["series"], e["reel"]
            identity = key, d["brief"], top["title"], top.get("rank")
            if identity in seen:
                continue
            seen.add(identity)
            parts.append(f'<article><div class="eyebrow">{title(key[1])} / Score {esc(top.get("rank","unknown"))}</div>'
                         f'<div><strong>{esc(top["title"])}</strong></div><div>{esc(d["brief"])}</div></article>')
    parts.append('<footer>Offline snapshot · A change in order measures the effect of applying preferences to the same candidates. It cannot establish influence on the creator or detect ideas that were never generated.</footer></main></body></html>')
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(parts), encoding="utf-8")
