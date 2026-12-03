"""Rebuild the portable Markdown edition from the canonical plugin."""
from pathlib import Path
import re

root = Path(__file__).resolve().parent
skill = root / "plugins/reel-studio/skills/make-a-reel"
intro = (skill/"SKILL.md").read_text(encoding="utf-8").split("---\n",2)[-1].strip()
refs = {p.name:p.read_text(encoding="utf-8").strip() for p in sorted((skill/"references").glob("*.md"))}
anchors = {name: re.sub(r"[^a-z0-9 -]","",s.splitlines()[0].lower()).strip().replace(" ","-")
           for name,s in refs.items()}


def links(text):
    return re.sub(r"\]\((?:references/)?([a-z0-9-]+\.md)(?:#[^)]+)?\)",
                  lambda m: "](#"+anchors[m[1]]+")",text)


ordered = list(dict.fromkeys(re.findall(r"\]\(references/([^)]*.md)\)",intro)+list(refs)))
chapters = [links(intro)]
for name in ordered:
    body = re.sub(r"^(#+) ",r"#\1 ",refs[name],flags=re.M)
    chapters.append(links(body))
(root/"Reel-Styles.md").write_text("\n\n".join(chapters)+"\n",encoding="utf-8")
