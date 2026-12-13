#!/usr/bin/env python3
"""Rebuild the project list in our-work.html from data/projects.json."""
import json, html, re, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
projects = sorted((json.loads(f.read_text(encoding="utf-8")) for f in (root / "data/projects").glob("*.json")), key=lambda p: float(p.get("order") or 9999))
data = {"projects": projects}
e = lambda x: html.escape(str(x or ""), quote=True)
out = []
for p in data["projects"]:
    days = f" &middot; <b>Days:</b> {e(p['days'])}" if p.get("days") else ""
    out.append(f"<h2>{e(p['title'])}</h2><p><b>Work:</b> {e(p['work'])} &middot; <b>Area:</b> {e(p['area'])}{days}</p><div class=\"cards\">")
    for ph in p.get("photos") or []:
        img = (ph.get("image") or "").lstrip("/")
        out.append(f"<figure style=\"margin:0\"><img src=\"{e(img)}\" alt=\"{e(ph.get('alt') or (p['title'] + (' - ' + ph['label'] if ph.get('label') else '')))}\" loading=\"lazy\" style=\"width:100%;height:260px;object-fit:cover;border-radius:10px\"><figcaption class=\"pv\">{e(ph.get('label'))}</figcaption></figure>")
    out.append("</div>")
page = root / "our-work.html"
s = page.read_text(encoding="utf-8")
new = re.sub(r"<!-- PROJECTS:START -->.*<!-- PROJECTS:END -->",
             lambda m: "<!-- PROJECTS:START -->" + "".join(out) + "<!-- PROJECTS:END -->", s, flags=re.S)
page.write_text(new, encoding="utf-8")
