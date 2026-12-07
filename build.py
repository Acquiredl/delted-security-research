"""Build the site: posts/*.md and pages/*.md become plain HTML in docs/.

Run:      python build.py
Preview:  python -m http.server 4173 --directory docs

Needs markdown-it-py and pygments. Nothing is fetched from the network at build time, and the pages load no scripts and set no cookies.
"""
import datetime
import html
import pathlib
import re
import shutil

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "docs"
SITE = "Delted Security Research"
DOMAIN = "delted.dev"
WORDS_PER_MINUTE = 240


def code_block(code, lang, _attrs):
    label = f' data-lang="{html.escape(lang)}"' if lang else ""
    try:
        body = highlight(code, get_lexer_by_name(lang), HtmlFormatter(nowrap=True)) if lang else html.escape(code)
    except ClassNotFound:
        body = html.escape(code)
    return f"<pre{label}><code>{body}</code></pre>\n"


MD = MarkdownIt("commonmark", {"highlight": code_block, "typographer": True}).enable(["table", "smartquotes"])


def visible_words(body):
    """Words a reader reads: drawings (svg) and tags are left out, so a chart does not add minutes."""
    text = re.sub(r"<svg\b.*?</svg>", " ", body, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", text)).split()


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def load(path):
    """Split a file into its front matter (key: value lines between --- marks) and its markdown."""
    text = path.read_text(encoding="utf-8")
    meta = {}
    if text.startswith("---\n"):
        head, text = text[4:].split("\n---\n", 1)
        for line in head.splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, text


def render(text):
    """Markdown to HTML. Every heading gets an id; the h2 headings come back as the contents list."""
    tokens = MD.parse(text)
    contents, seen = [], set()
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open":
            title = tokens[i + 1].content
            anchor = slug(title)
            while anchor in seen:
                anchor += "-2"
            seen.add(anchor)
            tok.attrSet("id", anchor)
            if tok.tag == "h2":
                contents.append((anchor, title))
    body = MD.renderer.render(tokens, MD.options, {})
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    return body, contents


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


def page(root, title, description, main, here=""):
    """The shell every page shares. `root` is the relative path back to the site root."""
    full = SITE if title == SITE else f"{title} | {SITE}"

    def nav(label, href, key):
        current = ' aria-current="page"' if key == here else ""
        return f'<a href="{root}{href}"{current}>{label}</a>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full)}</title>
<meta name="description" content="{html.escape(description, quote=True)}">
<link rel="stylesheet" href="{root}style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="mast">
  <div class="wrap mast-in">
    <a class="brand" href="{root}" aria-label="{SITE}, home">
      <span class="brand-mark">DELTED<i aria-hidden="true"></i></span>
      <span class="brand-sub">Security Research</span>
    </a>
    <nav aria-label="Site">{nav("Posts", "", "posts")}{nav("About", "about/", "about")}</nav>
  </div>
</header>
<main id="main" class="wrap">
{main}
</main>
<footer class="foot">
  <div class="wrap foot-in">
    <span>{SITE}</span>
    <span>No trackers. No scripts. No cookies.</span>
  </div>
</footer>
</body>
</html>
"""


def write(rel, text):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build():
    OUT.mkdir(exist_ok=True)
    for old in OUT.iterdir():  # empty the folder but keep it: Windows refuses to remove a folder in use
        shutil.rmtree(old) if old.is_dir() else old.unlink()
    (OUT / ".nojekyll").write_text("", encoding="utf-8")  # GitHub Pages: serve the files as they are
    (OUT / "CNAME").write_text(DOMAIN + "\n", encoding="utf-8")  # GitHub Pages: the site's own domain
    shutil.copy(ROOT / "static" / "style.css", OUT / "style.css")

    posts = []
    for path in sorted((ROOT / "posts").glob("*.md"), reverse=True):  # file names start with the date
        meta, text = load(path)
        body, contents = render(text)
        name = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
        minutes = max(1, round(len(visible_words(body)) / WORDS_PER_MINUTE))
        posts.append({**meta, "slug": name, "minutes": minutes})
        toc = "".join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for a, t in contents)
        main = f"""<article class="post">
  <header class="post-head">
    <p class="kicker"><time datetime="{meta['date']}">{long_date(meta['date'])}</time><span>{minutes} min read</span></p>
    <h1>{html.escape(meta['title'])}</h1>
    <p class="standfirst">{html.escape(meta['summary'])}</p>
  </header>
  <div class="post-grid">
    <nav class="toc" aria-label="Contents"><p>Contents</p><ol>{toc}</ol></nav>
    <div class="prose">
{body}
    </div>
  </div>
</article>"""
        write(f"posts/{name}/index.html", page("../../", meta["title"], meta["summary"], main))

    rows = "".join(
        f"""<li>
      <a href="posts/{p['slug']}/">
        <span class="log-n">{len(posts) - i:03d}</span>
        <span class="log-body"><strong>{html.escape(p['title'])}</strong><em>{html.escape(p['summary'])}</em></span>
        <span class="log-meta"><time datetime="{p['date']}">{long_date(p['date'])}</time><span>{p['minutes']} min</span></span>
      </a>
    </li>"""
        for i, p in enumerate(posts)
    )
    home_meta, home_text = load(ROOT / "pages" / "home.md")
    home_body, _ = render(home_text)
    main = f"""<section class="home-head">
  <h1>{html.escape(home_meta['title'])}</h1>
  <div class="standfirst">{home_body}</div>
</section>
<section aria-labelledby="log">
  <h2 class="label" id="log">Posts</h2>
  <ol class="log" reversed>{rows}</ol>
</section>"""
    write("index.html", page("", SITE, home_meta["summary"], main, "posts"))

    meta, text = load(ROOT / "pages" / "about.md")
    body, _ = render(text)
    main = f"""<article class="post">
  <header class="post-head"><h1>{html.escape(meta['title'])}</h1></header>
  <div class="prose prose-plain">
{body}
  </div>
</article>"""
    write("about/index.html", page("../", meta["title"], meta["summary"], main, "about"))

    main = """<section class="home-head"><h1>Nothing here</h1>
<div class="standfirst"><p>That page does not exist. <a href="/">Back to the posts</a>.</p></div></section>"""
    write("404.html", page("/", "Not found", "Page not found", main))
    print(f"built {len(posts)} post(s) into {OUT}")


if __name__ == "__main__":
    build()
