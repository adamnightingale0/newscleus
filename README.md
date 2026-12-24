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

### Syncing from Notion

`.github/workflows/sync-notion.yml` runs every three hours and copies published pages from a Notion
database into `_notes/`. Only pages with **Publish** set to Public (or ticked) are copied. Setting one to
Private takes it off the site at the next sync. To sync straight away, open **Actions → Sync notes from Notion → Run workflow**.

The database can have these columns. Only **Publish** is required:

| Column | Kind | Use |
| --- | --- | --- |
| Publish | Status, select or checkbox | `Public`, or a tick, puts the page on the site. Anything else keeps it off |
| Type | Select | `Portfolio` goes under projects, anything else under notes |
| Summary | Text | One line shown in the list |
| Date | Date | Uses the day the page was created if empty |
| Hide from search engines | Checkbox | Asks search engines not to list the page |

One-time setup:

1. In the [Notion Developer portal](https://app.notion.com/developers/connections), create a connection in the
   workspace that holds the database. It needs an API token and only the "Read content" capability.
2. In its **Content access** tab, give it access to that database and nothing else.
3. Copy the token from the **Configuration** tab into a
   [repository secret](https://github.com/adamnightingale0/newscleus/settings/secrets/actions) named `NOTION_TOKEN`.

The sync finds the database itself, by its Publish column.

Good to know:

- Edit synced notes in Notion. Changes made to their files here are overwritten.
- Subpages, databases and meeting notes inside a page are left out, and so are embeds Notion can't export.
- GitHub pauses scheduled workflows after 60 days without activity in the repository. Re-enable it in **Actions**.
- Old versions of a note stay in this repository's public history after you set it to Private.

Everything here is public, both on the site and in this repository. `noindex` only discourages
search engines; it does not make a note private.

## Layout

- `_posts/` articles (the 21 originals were imported from WordPress as HTML)
- `_notes/` portfolio projects and notes, listed by `notes/index.html`
- `_layouts/`, `_includes/`, `assets/` design, templates, CSS and JS
- `about/`, `contact/`, `blog/`, `tags/` site pages
- `tools/import_wp.py` the one-off WordPress importer
- `tools/sync_notion.py` the Notion sync (tests: `python3 -m unittest tools/test_sync_notion.py`)
