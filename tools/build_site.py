#!/usr/bin/env python3
"""Apply data/site.json (contact details, hours) and data/texts/*.json (page texts) to the HTML pages.
Safe to run many times: only differences from what is already in the HTML are written.
Run with --init to (re)create the data files from the current HTML."""
import json, html, re, sys, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
pages = sorted(p for p in root.glob("*.html"))
EL = re.compile(r"<(p|li|h1|h2|h3|summary)\b([^>]*)>([^<]*)</\1>")
MAIN = re.compile(r"<main\b.*?</main>", re.S)
esc = lambda t: html.escape(t, quote=False)

def derived(site):
    d = "".join(c for c in site["phone"] if c.isdigit())
    o, c = site["open_time"].strip(), site["close_time"].strip()
    z = lambda t: t.zfill(5)
    return {
        "phone": site["phone"],
        "intl": "+44" + d[1:], "wa": "44" + d[1:],
        "email": site["email"],
        "hours": f"{o} to {c}", "opens": z(o), "closes": z(c),
    }

def replacements(old, new):
    pairs = [("+44" + "".join(c for c in old["phone"] if c.isdigit())[1:], None)]
    od, nd = derived(old), derived(new)
    pairs = [(od["intl"], nd["intl"]), (od["wa"], nd["wa"]), (od["phone"], nd["phone"]),
             (od["email"], nd["email"]), (od["hours"], nd["hours"]),
             (f'"opens": "{od["opens"]}"', f'"opens": "{nd["opens"]}"'),
             (f'"closes": "{od["closes"]}"', f'"closes": "{nd["closes"]}"')]
    return [(a, b) for a, b in pairs if a and a != b]

def apply_pairs(s, pairs):
    for a, b in pairs:
        s = s.replace(a, b)
    return s

def extract(s):
    m = MAIN.search(s)
    items = []
    if m:
        for e in EL.finditer(m.group(0)):
            items.append({"tag": e.group(1), "text": html.unescape(e.group(3))})
    t = re.search(r"<title>(.*?)</title>", s, re.S)
    d = re.search(r'<meta name="description" content="(.*?)"', s)
    return {"title": html.unescape(t.group(1)) if t else "", "description": html.unescape(d.group(1)) if d else "", "items": items}

def init():
    site = {"phone": "07707 768330", "email": "aebathroomsandkitchensfitters@gmail.com", "open_time": "8:00", "close_time": "18:00"}
    (root / "data").mkdir(exist_ok=True)
    (root / "data/texts").mkdir(exist_ok=True)
    (root / "data/site.json").write_text(json.dumps(site, indent=2) + "\n")
    (root / "data/site-applied.json").write_text(json.dumps(site, indent=2) + "\n")
    for p in pages:
        (root / f"data/texts/{p.stem}.json").write_text(json.dumps(extract(p.read_text(encoding="utf-8")), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def build():
    new = json.loads((root / "data/site.json").read_text())
    applied_f = root / "data/site-applied.json"
    old = json.loads(applied_f.read_text())
    pairs = replacements(old, new)
    changed = False
    for p in pages:
        s = p.read_text(encoding="utf-8")
        orig = s
        s = apply_pairs(s, pairs)
        tf = root / f"data/texts/{p.stem}.json"
        if tf.exists():
            data = json.loads(tf.read_text(encoding="utf-8"))
            for it in data["items"]:  # keep text files in step with contact-detail changes
                it["text"] = apply_pairs(it["text"], pairs)
            data["title"] = apply_pairs(data["title"], pairs)
            data["description"] = apply_pairs(data["description"], pairs)
            m = MAIN.search(s)
            cur = list(EL.finditer(m.group(0))) if m else []
            if len(cur) != len(data["items"]):
                print(f"SKIP {p.name}: number of text lines changed ({len(cur)} vs {len(data['items'])}) - do not add or delete lines", file=sys.stderr)
                sys.exit(1)
            out, pos = [], 0
            for e, it in zip(cur, data["items"]):
                out.append(m.group(0)[pos:e.start(3)])
                out.append(esc(it["text"]) if html.unescape(e.group(3)) != it["text"] else e.group(3))
                pos = e.end(3)
            out.append(m.group(0)[pos:])
            if m:
                s = s[:m.start()] + "".join(out) + s[m.end():]
            if data["title"] != html.unescape((re.search(r"<title>(.*?)</title>", s, re.S) or [0, ""])[1]):
                s = re.sub(r"<title>.*?</title>", lambda _: f"<title>{html.escape(data['title'], quote=False)}</title>", s, count=1, flags=re.S)
            if re.search(r'<meta name="description" content="', s):
                cd = html.unescape(re.search(r'<meta name="description" content="(.*?)"', s).group(1))
                if cd != data["description"]:
                    s = re.sub(r'(<meta name="description" content=")(.*?)(")', lambda m2: m2.group(1) + html.escape(data["description"]) + m2.group(3), s, count=1)
            tf.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if s != orig:
            p.write_text(s, encoding="utf-8")
            changed = True
    applied_f.write_text(json.dumps(new, indent=2) + "\n")
    print("changed" if changed else "no changes")

if __name__ == "__main__":
    init() if "--init" in sys.argv else build()
