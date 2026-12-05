"""Render a portable, keyboard-accessible comparison using only existing frames."""
from html import escape as esc
from footage import frame

STYLE = """
*{box-sizing:border-box}body{background:#f6f5f0;color:#202d28;margin:0;font:17px/1.5 system-ui,sans-serif}
main{max-width:1100px;margin:auto;padding:32px 6% 60px}header,nav,.meta{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header{justify-content:space-between;border-bottom:1px solid #bcc7bf;padding-bottom:18px}
small,b,header{font:bold 12px/1.5 system-ui;letter-spacing:.09em;text-transform:uppercase}
h1,h2,blockquote{font:normal clamp(30px,4vw,50px)/1.09 Georgia,serif;margin:20px 0}
h2{font-size:clamp(25px,3vw,40px)}blockquote{font-size:clamp(24px,3vw,34px);color:#196049}
p{max-width:760px;margin:10px 0 20px}nav{padding:14px 0 24px}button{font:600 15px system-ui;padding:12px 16px;text-align:left;background:transparent;color:inherit;border:1px solid #82998f;border-radius:9px;cursor:pointer}
button[aria-pressed=true]{background:#174e3e;color:white}button:hover{box-shadow:0 0 0 2px #abbfb6}
article{border-top:1px solid #bcc7bf;padding-top:24px;margin-bottom:25px}
.meta,small{color:#426255}.meta{gap:6px 16px}.strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin:24px 0}
figure{margin:0}img{display:block;width:100%;max-height:360px;object-fit:contain;background:#202d28;border-radius:7px}
figcaption{margin-top:9px;font-size:15px}.empty{border-top:3px solid #287458;padding-top:12px}
aside{border-left:3px solid #b76933;margin:15px 0;padding:6px 14px}a{color:#166045;margin-right:16px}
details{background:white;border-radius:10px;padding:20px;margin-top:22px}summary{cursor:pointer;font-weight:650}
.copy{white-space:pre-line;font:21px/1.48 Georgia,serif}footer{border-top:1px solid #bcc7bf;padding-top:14px;font-size:13px}
@media(max-width:620px){.strip{grid-template-columns:1fr}figure:has(img){display:grid;grid-template-columns:34% 1fr;gap:14px}nav{display:grid}main{padding:22px 5%}figcaption{margin:0}}
@media print{article[hidden]{display:block}nav{display:none}article{break-before:page}details>*{display:block}}
"""
JS = """
const buttons=[...document.querySelectorAll("button")],sections=[...document.querySelectorAll("article")];
function show(i){buttons.forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));sections.forEach((s,j)=>s.hidden=i!==j)}
buttons.forEach((b,i)=>b.addEventListener("click",()=>show(i))); show(0);
"""


def render(plan, target):
    title = esc(plan["brief"])
    html = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
            f'<title>{title} · Reel Studio</title><style>{STYLE}</style><main>',
            '<header>So Cool Videos <span>Creative directions</span></header>',
            f'<h1>{title}</h1><p>{esc(plan["takeaway"])}</p><nav aria-label="Compare directions">']
    for i,d in enumerate(plan["directions"]):
        html.append(f'<button aria-controls="d{i}">{i+1:02} &nbsp; {esc(d["title"])}</button>')
    html.append('</nav>')
    cache = {}
    for i,d in enumerate(plan["directions"]):
        badge = ("Your selection" if plan.get("chosen") else "Recommended") if i==0 else "Another direction"
        html += [f'<article id="d{i}"><small>{badge} &nbsp; / &nbsp; {esc(d["arc"])}</small>',
                 f'<h2>{esc(d["title"])}</h2><div class="meta"><span>{esc(d["treatment"])}</span> · <span>{esc(d["emotion"])}</span></div>',
                 f'<blockquote>{esc(d["opening"])}</blockquote><p>{esc(d["why"])}</p>']
        if d.get("missing"):
            html.append(f'<aside>{esc(d["missing"])}</aside>')
        html.append('<div class="strip">')
        for j,beat in enumerate(d["beats"],1):
            html.append('<figure>')
            if beat.get("clip"):
                key = (beat["clip"],beat.get("at",0),beat.get("clip_digest"),tuple(beat.get("crop",())) or None)
                if key not in cache:
                    cache[key] = frame(*key)
                html.append(f'<img src="{cache[key]}" alt="{esc(beat["action"])}">')
            else:
                html.append('<div class="empty"></div>')
            label = beat.get("label","Existing frame" if beat.get("clip") else "Planned shot")
            html.append(f'<figcaption><small>{j:02} / {esc(label)}</small><br>{esc(beat["action"])}</figcaption></figure>')
        html.append(f'</div><b>Rhythm</b><p>{esc(d["edit"])}</p><b>Last image</b><p>{esc(d["ending"])}</p>')
        for ref in d.get("references",[]):
            html.append(f'<a target="_blank" rel="noopener noreferrer" href="{esc(ref["url"])}">{esc(ref["label"])} ↗</a>')
        if plan.get("draft_for")==d["title"]:
            caption = "Voiceover" if plan["mode"] in ("narrated","supplied") else "On-screen copy"
            html.append(f'<details open><summary>{caption} · {plan["seconds"]} seconds</summary><p class="copy">{esc(plan["script"]) or "No words on screen."}</p></details>')
        html.append('</article>')
    html.append(f'<footer>Compare the ideas here. Give feedback or approve the exact draft in chat.</footer></main><script>{JS}</script></html>')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text("".join(html),encoding="utf-8")
