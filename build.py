#!/usr/bin/env python3
"""
Build the site.

    python3 build.py

Reads the Markdown files in content/ and writes index.html and projects/*.html.
You should never need to edit HTML by hand — edit the files in content/ instead.
"""

import html as _html
import json
import re
from pathlib import Path

import markdown
import yaml

SITE_URL = "https://mai-ngoc-nguyen.github.io"
GITHUB_URL = "https://github.com/mai-ngoc-nguyen"
SITE_OWNER = "Mai Ngoc Nguyen"

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
OUT_PROJECTS = ROOT / "projects"
HAS_PHOTO = (ROOT / "img" / "photo.jpg").exists()
HAS_OG_CARD = (ROOT / "img" / "og-card.png").exists()

MD = markdown.Markdown(extensions=["extra", "smarty", "toc"])


# --------------------------------------------------------------------------
# reading content files
# --------------------------------------------------------------------------

def read(path):
    """Split a Markdown file into (front-matter dict, rendered HTML body)."""
    raw = Path(path).read_text(encoding="utf-8")
    meta, body = {}, raw
    if raw.startswith("---"):
        _, fm, body = raw.split("---", 2)
        meta = yaml.safe_load(fm) or {}
    MD.reset()
    return meta, MD.convert(body.strip())


def read_raw(path):
    """Same, but return the body as Markdown text rather than HTML."""
    raw = Path(path).read_text(encoding="utf-8")
    meta, body = {}, raw
    if raw.startswith("---"):
        _, fm, body = raw.split("---", 2)
        meta = yaml.safe_load(fm) or {}
    return meta, body.strip()


def md(text):
    MD.reset()
    html_out = MD.convert((text or "").strip())
    return re.sub(r"(<table>.*?</table>)",
                  r'<div class="table-wrap">\1</div>', html_out, flags=re.S)


def esc(text):
    """Escape plain-text fields (titles, meta lines) for safe HTML."""
    return _html.escape(str(text or ""), quote=True)


def md_inline(text):
    """Render a short string without wrapping it in <p>."""
    out = md(text)
    return re.sub(r"^<p>|</p>$", "", out.strip())


def split_h2_raw(body_md):
    """Turn '## Title\ntext' blocks into [(title, raw_markdown), ...]."""
    items = []
    for chunk in re.split(r"^## ", body_md, flags=re.M):
        if not chunk.strip():
            continue
        title, _, rest = chunk.partition("\n")
        items.append((title.strip(), rest.strip()))
    return items


def parse_focus(body_md):
    """A paragraph starting 'Focus:' becomes keyword chips; the rest stays prose."""
    out = []
    for title, chunk in split_h2_raw(body_md):
        chips, lede, prose = [], [], []
        for para in [p.strip() for p in chunk.split("\n\n") if p.strip()]:
            # matches "Focus: ...", "**Focus:** ..." and "*Focus:* ..."
            hit = re.match(r"^([*_]{0,2})focus\1?\s*:\1?\s*(.+)$",
                           para, flags=re.I | re.S)
            if hit:
                raw = hit.group(2).strip().rstrip(".")
                parts = [re.sub(r"^\s*and\s+", "", p.strip(), flags=re.I).strip()
                         for p in raw.replace("\n", " ").split(",")]
                parts = [p for p in parts if p]
                # only render as chips when it reads as a keyword list, not a sentence
                if len(parts) >= 3 and all(len(p) <= 46 for p in parts):
                    chips.extend(parts)
                else:
                    lede.append(raw)
            else:
                prose.append(para)
        out.append((title, chips, lede, md("\n\n".join(prose))))
    return out


def split_h2(body_md):
    """Turn '## Title\\ntext' blocks into [(title, html), ...]."""
    items = []
    for chunk in re.split(r"^## ", body_md, flags=re.M):
        if not chunk.strip():
            continue
        title, _, rest = chunk.partition("\n")
        items.append((title.strip(), md(rest)))
    return items


# --------------------------------------------------------------------------
# small HTML helpers
# --------------------------------------------------------------------------

def tags_html(tags, muted=()):
    out = []
    for t in tags or []:
        cls = "tag muted" if t in muted else "tag"
        out.append(f'<span class="{cls}">{esc(t)}</span>')
    return "".join(out)


def where_html(where):
    """'Diplomatic Academy of Vietnam · Hanoi' -> institution bold, city plain."""
    inst, sep, rest = str(where or "").partition("·")
    if not sep:
        return esc(where)
    return f"<b>{esc(inst.strip())}</b> · {esc(rest.strip())}"


def page(title, description, body, depth=0, cv_page=False, canon="", head_extra=""):
    """Wrap body content in the shared page shell."""
    up = "../" * depth
    cls = ' class="cv-page"' if cv_page else ""
    og_image = (f'<meta property="og:image" content="{SITE_URL}/img/og-card.png">\n'
                f'<meta name="twitter:card" content="summary_large_image">\n'
                f'<meta name="twitter:image" content="{SITE_URL}/img/og-card.png">'
                if HAS_OG_CARD else '<meta name="twitter:card" content="summary">')
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{SITE_URL}/{canon}">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{SITE_URL}/{canon}">
{og_image}
<link rel="icon" href="{up}img/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#0f5f52">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}style.css">
{head_extra}
<script>
  (function () {{
    try {{
      var t = localStorage.getItem("theme");
      if (t === "dark" || t === "light") {{
        document.documentElement.setAttribute("data-theme", t);
      }}
    }} catch (e) {{}}
  }})();
</script>
</head>
<body{cls}>

<div class="topbar">
  <div class="wrap">
    <a class="brand" href="{up}index.html">{SITE_OWNER}</a>
    <nav class="topnav">
      <a href="{up}index.html#work">Work</a>
      <a href="{up}index.html#background" class="hide-sm">Background</a>
      <a href="{up}cv.html">CV</a>
      <a href="{up}index.html#contact" class="hide-sm">Contact</a>
      <a href="{GITHUB_URL}">GitHub</a>
      <button class="theme-toggle" type="button" aria-label="Switch between light and dark">
        <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
        </svg>
        <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="4"/>
          <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>
        </svg>
      </button>
    </nav>
  </div>
</div>

{body}

<footer>
  <div class="wrap">
    <span>{SITE_OWNER} — Hanoi</span>
    <span><a href="{GITHUB_URL}/mai-ngoc-nguyen.github.io">Source on GitHub</a></span>
  </div>
</footer>

<script>
  (function () {{
    var root = document.documentElement;
    function current() {{
      var set = root.getAttribute("data-theme");
      if (set) return set;
      return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }}
    document.querySelectorAll(".theme-toggle").forEach(function (btn) {{
      btn.addEventListener("click", function () {{
        var next = current() === "dark" ? "light" : "dark";
        root.setAttribute("data-theme", next);
        try {{ localStorage.setItem("theme", next); }} catch (e) {{}}
      }});
    }});
  }})();
</script>

</body>
</html>
"""


# --------------------------------------------------------------------------
# the pages
# --------------------------------------------------------------------------

def load_projects():
    projects = []
    for f in sorted((CONTENT / "projects").glob("*.md")):
        meta, body_md = read_raw(f)
        meta["slug"] = re.sub(r"^\d+-", "", f.stem)
        meta["body"] = md(body_md)
        meta["has_page"] = bool(body_md.strip())
        projects.append(meta)
    return projects


def require(meta, keys, filename):
    missing = [k for k in keys if not meta.get(k)]
    if missing:
        raise SystemExit(
            f"\n!! {filename} is missing: {', '.join(missing)}\n"
            f"   Add each one on its own line between the --- lines, e.g.\n"
            f"   {missing[0]}: some text\n")


def person_schema():
    """schema.org Person for the homepage — tells search engines that this site,
    the GitHub account and the LinkedIn profile are one and the same person."""
    cv, _ = read(CONTENT / "cv.md")
    data = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": cv["name"],
        "url": f"https://{cv['site']}",
        "jobTitle": "International Relations",
        "email": f"mailto:{cv['email']}",
        # locality only: the street address stays on the CV, out of structured data
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Hanoi",
            "addressCountry": "VN",
        },
        "alumniOf": [
            {"@type": "CollegeOrUniversity",
             "name": "Diplomatic Academy of Vietnam",
             "sameAs": "https://dav.edu.vn"},
        ],
        "knowsAbout": ["International relations", "Diplomacy", "Policy research",
                       "Development cooperation", "Public diplomacy"],
        "sameAs": [GITHUB_URL, f"https://www.{cv['linkedin']}"],
    }
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False, indent=2)
            + "</script>")


def build_home(projects):
    home_meta, home_body = read(CONTENT / "home.md")
    require(home_meta, ["name", "page_title", "description"], "content/home.md")
    _, focus_md = read_raw(CONTENT / "focus.md")
    edu_meta, _ = read(CONTENT / "Eduaction Background.md")
    work_meta, _ = read(CONTENT / "Work Experience.md")
    contact_meta, contact_body = read(CONTENT / "contact.md")

    focus = ""
    for i, (title, chips, lede, prose) in enumerate(parse_focus(focus_md), start=1):
        chip_html = ""
        if chips:
            chip_html = ('<ul class="chips">'
                         + "".join(f"<li>{esc(c)}</li>" for c in chips)
                         + "</ul>")
        lede_html = "".join(f'<p class="focus-lede">{md_inline(l)}</p>' for l in lede)
        focus += (f'<div class="focus-card">'
                  f'<div class="focus-head">'
                  f'<span class="focus-num">{i:02d}</span>'
                  f'<h4>{esc(title)}</h4>'
                  f'</div>'
                  f'<div class="focus-main">'
                  f'{chip_html}'
                  f'<details class="item-details"><summary>View details</summary>'
                  f'{lede_html}'
                  f'<div class="focus-body">{prose}</div>'
                  f'</details>'
                  f'</div>'
                  f'</div>')

    cards = []
    for p in projects:
        href = f'projects/{p["slug"]}.html' if p["has_page"] else p.get("link", "")
        more = f'<a class="more" href="{href}">Read more →</a>' if href else ""
        cards.append(f"""
    <div class="project">
      <p class="project-meta">{esc(p['meta'])}</p>
      <h3>{esc(p['title'])}</h3>
      <details class="item-details">
        <summary>View details</summary>
        <p class="blurb">{md_inline(p['summary'])}</p>
      </details>
      <div class="tags">{tags_html(p.get('tags'), p.get('muted_tags', []))}{more}</div>
    </div>""")

    def render_entries(items):
        return "".join(f"""
    <div class="edu-item">
      <div class="edu-when">{esc(e['when'])}</div>
      <div>
        <h3>{esc(e['title'])}</h3>
        <p class="where">{where_html(e['where'])}</p>
        <details class="item-details">
          <summary>View details</summary>
          <div class="note">{md(e['note'])}</div>
        </details>
      </div>
    </div>""" for e in items)

    work_exp = render_entries(work_meta.get("entries", []))
    edu = render_entries(edu_meta.get("entries", []))

    links = "".join(
        f'<a class="btn{" primary" if i == 0 else ""}" href="{l["url"]}">{esc(l["label"])}</a>'
        for i, l in enumerate(contact_meta.get("links", []))
    )

    eyebrow = (f'<p class="eyebrow">{esc(home_meta["location"])}</p>'
               if home_meta.get("location") else "")
    role = (f'<p class="role">{esc(home_meta["role"])}</p>'
            if home_meta.get("role") else "")
    status = (f'<div class="status"><span class="dot"></span>'
              f'{md_inline(home_meta["status"])}</div>'
              if home_meta.get("status") else "")

    cv_btns = ""
    if home_meta.get("cv_button"):
        cv_btns += (
            '<a class="btn primary" href="cv.html?print=1">'
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"'
            ' stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
            ' aria-hidden="true"><path d="M12 3v11m0 0 4-4m-4 4-4-4"/>'
            '<path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>'
            + esc(home_meta["cv_button"]) + '</a>')
    if home_meta.get("cv_button_secondary"):
        cv_btns += ('<a class="btn" href="cv.html">'
                    + esc(home_meta["cv_button_secondary"]) + '</a>')
    if cv_btns:
        cv_btns = '<div class="hero-actions">' + cv_btns + '</div>'

    body = f"""
<section class="hero">
  <div class="wrap">
    <div class="hero-grid{'' if HAS_PHOTO else ' no-photo'}">
      {f'<img class="portrait" src="img/photo.jpg" alt="{esc(home_meta["name"])}">' if HAS_PHOTO else ''}
      <div>
        {eyebrow}
        <h1>{esc(home_meta['name'])}</h1>
        {role}
        {home_body}
        {status}
        {cv_btns}
      </div>
    </div>
  </div>
</section>

<section>
  <div class="wrap">
    <h2>What I work on</h2>
    <div class="focus">{focus}</div>
  </div>
</section>

<section id="work">
  <div class="wrap">
    <h2>Research &amp; publications</h2>
    {"".join(cards)}
  </div>
</section>

<section id="experience">
  <div class="wrap">
    <h2>Work Experience</h2>
    {work_exp}
  </div>
</section>

<section id="background">
  <div class="wrap">
    <h2>Education</h2>
    {edu}
  </div>
</section>

<section id="contact">
  <div class="wrap">
    <h2>Contact</h2>
    <div class="contact-text">{contact_body}</div>
    <div class="contact-row">{links}</div>
  </div>
</section>
"""
    (ROOT / "index.html").write_text(
        page(esc(home_meta["page_title"]), esc(home_meta["description"]), body,
             canon="", head_extra=person_schema()), encoding="utf-8"
    )


def build_project(p):
    links = ""
    for r in p.get("reports", []):
        links += (f'<a class="btn primary" href="../files/projects/{r["file"]}">'
                  f'{esc(r["label"])}</a>')
    if p.get("report"):
        links += (f'<a class="btn primary" href="../files/projects/{p["report"]}">'
                  f'Read the full report (PDF)</a>')
    links += "".join(
        f'<a class="btn" href="{l["url"]}">{esc(l["label"])}</a>'
        for l in p.get("links", [])
    )
    body = f"""
<section class="hero project-hero">
  <div class="wrap">
    <a class="back" href="../index.html#work">← All work</a>
    <p class="project-meta">{esc(p['meta'])}</p>
    <h1>{esc(p['title'])}</h1>
    <p class="role">{md_inline(p['summary'])}</p>
    <div class="tags">{tags_html(p.get('tags'), p.get('muted_tags', []))}</div>
    {f'<div class="contact-row">{links}</div>' if links else ''}
  </div>
</section>

<section>
  <div class="wrap">
    <article class="prose">{p['body']}</article>
  </div>
</section>
"""
    OUT_PROJECTS.mkdir(exist_ok=True)
    (OUT_PROJECTS / f"{p['slug']}.html").write_text(
        page(esc(f"{p['title']} — {SITE_OWNER}"), esc(p["summary"][:150]), body,
             depth=1, canon=f"projects/{p['slug']}.html"),
        encoding="utf-8",
    )



def build_cv():
    cv, _ = read(CONTENT / "cv.md")
    qr_file = ROOT / "img" / "qr.svg"
    qr = re.sub(r"<\?xml[^>]*\?>", "", qr_file.read_text(encoding="utf-8")).strip() \
        if qr_file.exists() else ""
    phone = f"<b>Phone:</b> {esc(cv['phone'])} &nbsp;·&nbsp; " if cv.get("phone") else ""

    def entries(items):
        out = []
        for e in items:
            bullets = "".join(f"<li>{md_inline(b)}</li>" for b in e.get("bullets", []))
            notes = "".join(f"<li>{md_inline(n)}</li>" for n in e.get("notes", []))
            head = (f"{esc(e['role'])} <span class=\"at\">·</span> {esc(e['org'])}"
                    if "role" in e else f"{esc(e['degree'])}")
            sub = f'<b>{esc(e["org"])}</b>' if "degree" in e else ""
            out.append(f"""
      <div class="cv-entry">
        <div class="cv-when">{esc(e['when'])}</div>
        <div class="cv-body">
          <h3>{head}</h3>
          <p class="cv-sub">{sub}{' · ' if sub and e.get('place') else ''}{esc(e.get('place', ''))}</p>
          {f'<ul>{bullets}</ul>' if bullets else ''}
          {f'<ul class="tight">{notes}</ul>' if notes else ''}
        </div>
      </div>""")
        return "".join(out)

    projects = "".join(f"""
      <div class="cv-entry">
        <div class="cv-when">{esc(p['when'])}</div>
        <div class="cv-body">
          <h3>{esc(p['title'])}</h3>
          <p class="cv-sub">{esc(p['org'])}{f'<span class="cv-tools"> &nbsp;·&nbsp; <b>Tools:</b> {esc(p["tools"])}</span>' if p.get("tools") else ''}</p>
          {f'<p class="cv-text">{md_inline(p["text"])}</p>' if p.get("text") else ''}
        </div>
      </div>""" for p in cv["projects"])

    skills = "".join(
        f'<p class="cv-skill"><b>{esc(s["group"])}</b>: {esc(s["items"])}</p>'
        for s in cv["skills"]
    )

    skills += f'<p class="cv-skill"><b>Languages</b>: {md_inline(cv["languages"])}</p>' 
    awards = "".join(f"<li>{md_inline(a)}</li>" for a in cv["awards"])

    body = f"""
<div class="cv-actions no-print">
  <button onclick="window.print()">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
         stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M12 3v11m0 0 4-4m-4 4-4-4"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>
    </svg>
    Save as PDF
  </button>
</div>

<article class="cv">

  <header class="cv-head{'' if HAS_PHOTO else ' no-photo'}">
    {'<img class="cv-photo" src="img/photo.jpg" alt="">' if HAS_PHOTO else ''}
    <div class="cv-id">
      <h1>{esc(cv['name'])}</h1>
      <p class="cv-tagline">{esc(cv['tagline'])}</p>
      <p class="cv-contact screen-only">
        <b>Address:</b> {esc(cv['location'])}<br>
        {phone}<b>Email:</b> <a href="mailto:{esc(cv['email'])}">{esc(cv['email'])}</a><br>
        <b>LinkedIn:</b> <a href="https://{esc(cv['linkedin'])}">{esc(cv['linkedin'])}</a>
        <span class="only-sm"><b>Personal page:</b>
          <a href="https://{esc(cv['site'])}">{esc(cv['site'])}</a></span>
      </p>
      <p class="cv-contact print-only">
        <b>Address:</b> {esc(cv['location'])} &nbsp;·&nbsp;
        {phone}<b>Email:</b> <a href="mailto:{esc(cv['email'])}">{esc(cv['email'])}</a><br>
        <b>LinkedIn:</b> <a href="https://{esc(cv['linkedin'])}">{esc(cv['linkedin'])}</a> &nbsp;·&nbsp;
        <b>Personal page:</b> <a href="https://{esc(cv['site'])}">{esc(cv['site'])}</a>
      </p>
    </div>
    <a class="cv-qr" href="https://{esc(cv['site'])}">
      {qr}
      <span>Personal page</span>
    </a>
  </header>

  <p class="cv-summary">{md_inline(cv['summary'])}</p>

  <section class="cv-section"><h2>Experience</h2>{entries(cv['experience'])}</section>
  <section class="cv-section"><h2>Education</h2>{entries(cv['education'])}</section>
  <section class="cv-section"><h2>Academic publications &amp; research</h2>{projects}</section>
  {f'<section class="cv-section"><h2>Leadership &amp; extracurricular activities</h2>{entries(cv["leadership"])}</section>' if cv.get("leadership") else ''}
  <section class="cv-section"><h2>Skills &amp; languages</h2>{skills}</section>

  <section class="cv-section">
    <h2>Awards &amp; achievements</h2>
    <ul class="tight">{awards}</ul>
  </section>

</article>

<script>
  (function () {{
    if (new URLSearchParams(window.location.search).get("print") !== "1") return;
    window.addEventListener("load", function () {{
      if (document.fonts && document.fonts.ready) {{
        document.fonts.ready.then(function () {{ setTimeout(window.print, 250); }});
      }} else {{
        setTimeout(window.print, 600);
      }}
    }});
  }})();
</script>

<div class="cv-actions bottom no-print">
  <button onclick="window.print()">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
         stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M12 3v11m0 0 4-4m-4 4-4-4"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>
    </svg>
    Save as PDF
  </button>
</div>
"""
    (ROOT / "cv.html").write_text(
        page(f"CV — {esc(cv['name'])}", esc(cv["tagline"]), body, cv_page=True, canon="cv.html"),
        encoding="utf-8",
    )


def write_seo_files(projects):
    urls = ["", "cv.html"] + [f"projects/{p['slug']}.html" for p in projects if p["has_page"]]
    entries = "".join(f"  <url><loc>{SITE_URL}/{u}</loc></url>\n" for u in urls)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")


def check_reports(projects):
    """Fail loudly if a project points at a report PDF that does not exist."""
    missing = []
    for p in projects:
        wanted = [p["report"]] if p.get("report") else []
        wanted += [r["file"] for r in p.get("reports", [])]
        for w in wanted:
            if not (ROOT / "files" / "projects" / w).exists():
                missing.append(f"  {p['slug']}: files/projects/{w}")
    if missing:
        print("\n!! MISSING REPORT FILES — these download buttons will not work:")
        print("\n".join(missing))
        print()


def main():
    projects = load_projects()
    check_reports(projects)
    build_home(projects)
    build_cv()
    write_seo_files(projects)
    built = 0
    for p in projects:
        if p["has_page"]:
            build_project(p)
            built += 1
    keep = {f"{p['slug']}.html" for p in projects if p["has_page"]}
    for stale in OUT_PROJECTS.glob("*.html"):
        if stale.name not in keep:
            stale.unlink()
            print(f"Removed {stale.name} (no content file any more)")

    print(f"Built index.html, cv.html and {built} project pages.")
    print("Open index.html in your browser to check, then: git add -A && git commit -m 'update' && git push")


if __name__ == "__main__":
    main()
