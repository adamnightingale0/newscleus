# The Newscleus

Source for [newscleus.co.uk](https://newscleus.co.uk), an educational life sciences blog.
It's a [Jekyll](https://jekyllrb.com) site that GitHub Pages builds automatically on every push to `main`.

## Writing a new article

1. Add a file to `_posts/` named `YYYY-MM-DD-short-title.md` (you can do this right on github.com with **Add file → Create new file**).
2. Start it with this front matter, then write the article in Markdown underneath:

```markdown
---
title: "Your headline"
author: adam          # or alfie (see _data/authors.yml)
tags: [genetics, conservation]
image: /assets/img/posts/2027/01/your-header.jpg   # optional header image
description: "One or two sentences for previews and search engines."
---

Your article starts here. **Bold**, _italic_, [links](https://example.com) and

![image alt text]({{ site.baseurl }}/assets/img/posts/2027/01/photo.jpg)
```

3. Upload images into `assets/img/posts/<year>/<month>/`.
4. Commit. The site updates in a minute or two.

## Adding to "Personal portfolio & notes"

Rough notes and projects live in `_notes/`, separate from the articles. They show up only on
[/notes/](https://newscleus.co.uk/notes/), not in Articles, the home page, site search or the RSS feed.

Add a file such as `_notes/week-5-vaccines.md`:

```markdown
---
title: "Week 5: universal flu vaccines"
kind: notes            # notes (study and revision) or portfolio
date: 2026-12-24
description: "Optional one-line summary."
noindex: true          # optional: ask search engines not to list this note
sitemap: false         # optional: use together with noindex
---

Notes in Markdown.
```

Everything here is public, both on the site and in this repository. `noindex` only discourages
search engines; it does not make a note private.

## Layout

- `_posts/` articles (the 21 originals were imported from WordPress as HTML)
- `_notes/` portfolio projects and notes, listed by `notes/index.html`
- `_layouts/`, `_includes/`, `assets/` design, templates, CSS and JS
- `about/`, `contact/`, `blog/`, `tags/` site pages
- `tools/import_wp.py` the one-off WordPress importer
