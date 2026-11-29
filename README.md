# Delted Security Research

The source of the Delted Security Research blog. Plain HTML, built from markdown by one short Python script.

## Layout

- `posts/` holds one markdown file per post, named `YYYY-MM-DD-slug.md`. The date in the name sets the order.
- `pages/` holds the home page introduction and the about page.
- `static/style.css` is the whole design.
- `build.py` turns all of it into `docs/`, which is the folder GitHub Pages serves.

Each markdown file starts with a few `key: value` lines between `---` marks: `title`, `summary`, and for a
post, `date`.

## Build and preview

```
python build.py
python -m http.server 4173 --directory docs
```

Then open http://localhost:4173. The build needs `markdown-it-py` and `pygments`.

## Publishing

The site is meant for https://delted.dev, served by GitHub Pages from the `docs/` folder. The build writes
`docs/CNAME` with the domain.
`docs/` is rebuilt from scratch on every build, so edit the markdown and never the HTML.
