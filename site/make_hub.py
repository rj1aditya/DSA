#!/usr/bin/env python3
"""Build hub.html: ONE page that links to every sheet and every topic in the
site folder, with the number of problems per topic and numbered lists.

Run it inside your site folder:
    cd /Users/rj1aditya/Desktop/T1/DSA/site
    python3 make_hub.py

Then open  https://rj1aditya.github.io/DSA/site/hub.html  (after git push).
Run it again whenever you add or remove solution files.
"""
import html
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

site = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()

SKIP_DIRS = {"images", "img", "assets", "cpp", "python", "node_modules", "__pycache__"}
SKIP_FILES = {"index.html", "file.html", "hub.html"}


def skip_dir(p):
    return p.name in SKIP_DIRS or p.name.startswith(".") or p.name.endswith(".dSYM")


def skip_file(p):
    n = p.name.lower()
    return (
        n in SKIP_FILES
        or n.startswith("dummy")
        or n.startswith("topic_dummy")
        or n.startswith("untitled")
    )


def html_files(folder):
    """All usable .html files inside folder (recursive), skipping junk folders."""
    out = []
    for p in sorted(folder.rglob("*.html")):
        rel = p.relative_to(folder)
        if any(skip_dir(folder / part) for part in rel.parts[:-1]):
            continue
        if skip_file(p):
            continue
        out.append(p)
    return out


def pretty(stem):
    s = stem.replace("_", " ").replace("-", " ")
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def raw_title(path):
    text = path.read_text(encoding="utf-8", errors="ignore")[:6000]
    m = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    return html.unescape(m.group(1)).strip() if m else ""


def href(path):
    return "/".join(quote(part) for part in path.relative_to(site).parts)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "topic"


def titled(paths):
    """Return [(title, href)] ; use filename when the <title> is missing or repeated."""
    titles = [raw_title(p) for p in paths]
    repeated = {t for t, c in Counter(titles).items() if c > 2}
    items = []
    for p, t in zip(paths, titles):
        if not t or t in repeated:
            t = pretty(p.stem)
        items.append((t, href(p)))
    return items


# ---------- 1. main sheets ----------
main_pages = [p for p in sorted(site.glob("*.html")) if p.name != "hub.html"]
sol_index = site / "striver-solutions" / "index.html"
if sol_index.exists():
    main_pages.append(sol_index)
main_items = [(raw_title(p) or pretty(p.stem), href(p)) for p in main_pages]

# ---------- 2. topics ----------
sol = site / "striver-solutions"
root = sol / "topics" if (sol / "topics").is_dir() else sol
topics = []      # (name, [(title, href)])
overview = []    # loose html pages directly in root
if root.is_dir():
    for folder in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if folder.is_dir() and not skip_dir(folder):
            files = html_files(folder)
            if files:
                topics.append((folder.name.replace("_", " "), titled(files)))
    loose = [p for p in sorted(root.glob("*.html")) if not skip_file(p)]
    overview = titled(loose)

total = sum(len(items) for _, items in topics)

# ---------- 3. build the page ----------
CSS = """
  :root { --bg:#ffffff; --fg:#1f2937; --muted:#6b7280; --card:#f3f4f6; --accent:#2563eb; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#0f172a; --fg:#e5e7eb; --muted:#94a3b8; --card:#1e293b; --accent:#60a5fa; }
  }
  body { margin:0; background:var(--bg); color:var(--fg);
         font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; line-height:1.5; }
  main { max-width:900px; margin:0 auto; padding:1.5rem 1rem 3rem; }
  h1 { margin:.2rem 0 .2rem; }
  .sub { color:var(--muted); margin:0 0 1rem; }
  input { width:100%; box-sizing:border-box; padding:.7rem .9rem; font-size:1rem;
          border:1px solid var(--muted); border-radius:10px; background:var(--card); color:var(--fg); }
  h2 { margin:1.8rem 0 .5rem; font-size:1.15rem; color:var(--accent); }
  .count { color:var(--muted); font-weight:400; font-size:.95rem; }
  .chips { display:flex; flex-wrap:wrap; gap:.4rem; margin:1rem 0; }
  .chips a { padding:.3rem .7rem; background:var(--card); border-radius:999px; color:var(--fg);
             text-decoration:none; font-size:.9rem; }
  .chips a b { color:var(--accent); }
  ul, ol { margin:0; padding-left:1.8rem; }
  li { margin:.25rem 0; }
  ul.plain { list-style:none; padding:0; }
  a { color:var(--accent); text-decoration:none; }
  a:hover { text-decoration:underline; }
  ul.plain a { display:block; padding:.6rem .8rem; background:var(--card); border-radius:8px; color:var(--fg); }
  ul.plain li { margin:.35rem 0; }
  .hidden { display:none; }
"""

parts = []
parts.append('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">')
parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
parts.append("<title>DSA Hub</title>\n<style>" + CSS + "</style>\n</head>\n<body>\n<main>")
parts.append("  <h1>DSA Hub</h1>")
parts.append('  <p class="sub">%d topics &middot; %d solutions</p>' % (len(topics), total))
parts.append('  <input id="q" type="search" placeholder="Search problems..." autocomplete="off">')

if main_items:
    lis = "\n".join(
        '      <li><a href="%s">%s</a></li>' % (h, html.escape(t)) for t, h in main_items
    )
    parts.append('  <section>\n    <h2>Main sheets</h2>\n    <ul class="plain">\n%s\n    </ul>\n  </section>' % lis)

if topics:
    chips = " ".join(
        '<a href="#%s">%s <b>%d</b></a>' % (slug(n), html.escape(n), len(items))
        for n, items in topics
    )
    parts.append('  <div class="chips">%s</div>' % chips)

if overview:
    lis = "\n".join(
        '      <li><a href="%s">%s</a></li>' % (h, html.escape(t)) for t, h in overview
    )
    parts.append(
        '  <section>\n    <h2>Topic overview pages <span class="count">(%d)</span></h2>\n'
        '    <ul class="plain">\n%s\n    </ul>\n  </section>' % (len(overview), lis)
    )

for name, items in topics:
    lis = "\n".join(
        '      <li><a href="%s">%s</a></li>' % (h, html.escape(t)) for t, h in items
    )
    parts.append(
        '  <section id="%s">\n    <h2>%s <span class="count">(%d %s)</span></h2>\n'
        "    <ol>\n%s\n    </ol>\n  </section>"
        % (slug(name), html.escape(name), len(items), "problem" if len(items) == 1 else "problems", lis)
    )

parts.append("""</main>
<script>
  var q = document.getElementById('q');
  q.addEventListener('input', function () {
    var term = q.value.toLowerCase();
    document.querySelectorAll('li').forEach(function (li) {
      li.classList.toggle('hidden', li.textContent.toLowerCase().indexOf(term) === -1);
    });
    document.querySelectorAll('section').forEach(function (s) {
      s.classList.toggle('hidden', s.querySelectorAll('li:not(.hidden)').length === 0);
    });
  });
</script>
</body>
</html>
""")

(site / "hub.html").write_text("\n".join(parts), encoding="utf-8")

print("Wrote %s" % (site / "hub.html"))
print("Main sheets: %d | overview pages: %d | topics: %d | solutions: %d"
      % (len(main_items), len(overview), len(topics), total))
for name, items in topics:
    print("  %-28s %d" % (name, len(items)))
