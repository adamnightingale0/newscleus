#!/usr/bin/env python3
"""Copy ticked Notion pages into _notes/. Standard library only.

Finds the database that has a "Publish" column among those shared with the Notion
connection, converts its published pages to Markdown for Jekyll, and downloads their images. Files written by this script carry
a `notion_id` in their front matter; notes without one are never touched.
All pages are fetched before anything is written, so an error changes nothing.

Needs NOTION_TOKEN. Set NOTION_DATA_SOURCE_ID only if several databases have a
"Publish" column. This runs in a public repository, so never print anything about
pages or databases that aren't published.
"""
import hashlib
import html
import json
import mimetypes
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

API = os.environ.get("NOTION_API", "https://api.notion.com/v1")
VERSION = "2026-12-01"
ROOT = Path(os.environ.get("SITE_ROOT", Path(__file__).resolve().parent.parent))
# The columns this script reads. Only the title and Publish have to exist.
COLUMNS = {"publish": ("checkbox", "status", "select"), "type": ("select",), "summary": ("rich_text",),
           "date": ("date",), "hide from search engines": ("checkbox",)}
MAX_FILE = 25 * 1024 * 1024
UUID = re.compile(r"[0-9a-f]{8}-?(?:[0-9a-f]{4}-?){3}[0-9a-f]{12}", re.I)


def warn(message):
    print(f"::warning::{message}")


def api(method, path, body=None):
    request = urllib.request.Request(
        API + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['NOTION_TOKEN']}",
            "Notion-Version": VERSION,
            "Content-Type": "application/json",
        },
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 4:
                detail = error.read().decode(errors="replace")[:500]
                sys.exit(f"::error::Notion answered {error.code} for {method} {path.split('?')[0]}: {detail}")
            time.sleep(float(error.headers.get("Retry-After") or 2 ** attempt))


def every(path, body):
    """Yield the results of a paginated POST."""
    while True:
        result = api("POST", path, body)
        yield from result["results"]
        if not result.get("has_more"):
            return
        body = {**body, "start_cursor": result["next_cursor"]}


def read_columns(source):
    """Map the columns this script knows to their names in a database, ignoring case."""
    found = {}
    for name, prop in source.get("properties", {}).items():
        key = name.strip().lower()
        if prop["type"] == "title":
            found["title"] = name
        elif prop["type"] in COLUMNS.get(key, ()):
            found[key] = name
    return found


def find_database():
    """Return the id and columns of the notes database."""
    if chosen := os.environ.get("NOTION_DATA_SOURCE_ID"):
        ids = [chosen]
    else:
        search = {"filter": {"property": "object", "value": "data_source"}, "page_size": 100}
        ids = [s["id"] for s in every("/search", search) if not s.get("in_trash")]
    found = [(i, columns) for i in ids if "publish" in (columns := read_columns(api("GET", f"/data_sources/{i}")))]
    if len(found) == 1:
        return found[0]
    if found:
        sys.exit(f"::error::{len(found)} databases shared with the Notion connection have a Publish column. "
                 "Share only one, or set NOTION_DATA_SOURCE_ID in the workflow.")
    pages = sum(1 for _ in every("/search", {"filter": {"property": "object", "value": "page"}, "page_size": 100}))
    sys.exit(f"::error::The Notion connection can see {len(ids)} database(s) and {pages} page(s), but no database "
             "with a Publish column (a checkbox, or a status with Public and Private). The README has the steps.")


def is_public(publish):
    """True for a ticked checkbox, or a status or select set to exactly Public."""
    if publish["type"] == "checkbox":
        return publish["checkbox"] is True
    return ((publish.get(publish["type"]) or {}).get("name") or "").strip().lower() == "public"


def published_pages(source_id, columns):
    """Return the published pages, with their properties keyed the way COLUMNS is."""
    query = urllib.parse.urlencode([("filter_properties[]", name) for name in columns.values()])
    pages = []
    for page in every(f"/data_sources/{source_id}/query?{query}", {"page_size": 100}):
        props = {key: page["properties"][name] for key, name in columns.items() if name in page["properties"]}
        if is_public(props["publish"]) and not page.get("in_trash"):
            pages.append({**page, "properties": props})
    return pages


def plain(prop, kind):
    return "".join(t["plain_text"] for t in prop.get(kind) or []).strip()


def slugify(title):
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:80].strip("-")


# ---------------------------------------------------------------- files


class Files:
    """Downloads a page's uploads, because Notion's own links expire."""

    def __init__(self, page_id):
        self.dir = f"assets/img/notes/{page_id.replace('-', '')}"
        self.saved = {}

    def resolve(self, source):
        """Return a lasting URL for a Notion media source, or None."""
        source = html.unescape(source)
        if not source.startswith("http"):  # an internal reference: look its block up
            found = UUID.search(source)
            if not found:
                return None
            block = api("GET", f"/blocks/{found.group(0)}")
            media = block.get(block.get("type"), {})
            source = (media.get("file") or media.get("external") or {}).get("url")
            if not source:
                return None
        parts = urllib.parse.urlsplit(source)
        signed = "x-amz-" in parts.query.lower() or parts.netloc.endswith(("notion.so", "notion.com", "notion-static.com"))
        if not signed:
            return source
        try:
            with urllib.request.urlopen(source, timeout=120) as response:
                data = response.read(MAX_FILE + 1)
                mime = response.headers.get_content_type()
        except (urllib.error.URLError, TimeoutError) as error:
            sys.exit(f"::error::Could not download a file from Notion: {error}")
        if len(data) > MAX_FILE:
            warn("Left out a file over 25 MB.")
            return None
        suffix = Path(urllib.parse.unquote(parts.path)).suffix.lower()
        if not re.fullmatch(r"\.[a-z0-9]{1,5}", suffix):
            suffix = mimetypes.guess_extension(mime) or ""
        path = f"{self.dir}/{hashlib.sha256(data).hexdigest()[:16]}{suffix}"
        self.saved[path] = data
        return "/" + path


# ---------------------------------------------------------------- Markdown


def attrs(text):
    return {k: html.unescape(v) for k, v in re.findall(r'([\w-]+)="([^"]*)"', text)}


def esc(text):
    return html.escape(text, quote=True)


def nice_date(value):
    d = date.fromisoformat(value)
    return f"{d.day} {d:%B %Y}"


def convert(markdown, files, links):
    """Turn Notion-flavored Markdown into Markdown that Jekyll's kramdown renders."""
    held = []

    def hold(text):
        held.append(text)
        return f"\x00{len(held) - 1}\x00"

    # Set code aside so nothing below changes it.
    text = markdown.replace("\r\n", "\n")
    text = re.sub(r"^([ \t]*)(`{3,}|~{3,})([^\n]*)\n(.*?)^[ \t]*\2[ \t]*$",
                  lambda m: hold(m.group(0)), text, flags=re.S | re.M)
    text = re.sub(r"<code>(.*?)</code>", lambda m: hold(f"<code>{m.group(1)}</code>"), text, flags=re.S)
    text = re.sub(r"(?<![`\\])(`+)(?!`)([^\n]+?)(?<!`)\1(?!`)", lambda m: hold(m.group(0)), text)
    # Maths: kramdown wants $$ for both kinds.
    text = re.sub(r"^([ \t]*)\$\$[ \t]*\n(.*?)\n[ \t]*\$\$[ \t]*$",
                  lambda m: m.group(1) + hold(f"$$\n{m.group(2).strip()}\n$$"), text, flags=re.S | re.M)
    text = re.sub(r"<equation[^>]*>(.*?)</equation>",
                  lambda m: hold(f"$$\n{html.unescape(m.group(1)).strip()}\n$$"), text, flags=re.S)
    text = re.sub(r"(?<![\\$])\$(?![\s$])([^$\n]+?)(?<![\s\\])\$(?![\d$])",
                  lambda m: hold(f"$${m.group(1)}$$"), text)
    # Escaped characters are literal text, so the tag rules must not see them.
    text = re.sub(r"\\([\\<>|$`*_\[\]{}~#])", lambda m: hold(f"&#{ord(m.group(1))};"), text)

    # Never publish these: transcripts, subpages and databases weren't ticked themselves.
    text = re.sub(r"<meeting-notes(?=[\s>]).*?</meeting-notes>", "", text, flags=re.S)
    for tag in ("page", "database", "folder"):
        text = re.sub(rf"<{tag}\b[^>]*/>|<{tag}\b[^>]*>.*?</{tag}>", "", text, flags=re.S)
    dropped = re.findall(r'<unknown\b[^>]*?alt="([^"]*)"', text)
    if dropped:
        warn("Left out blocks Notion can't export: " + ", ".join(sorted(set(dropped))))
    text = re.sub(r"<(unknown|table-of-contents|custom-block)\b[^>]*/>|<p />", "", text)

    # Media
    def image(source, caption):
        url = files.resolve(source)
        if not url:
            warn("Left out an image that could not be read.")
            return ""
        note = f'<figcaption markdown="span">{caption}</figcaption>' if caption else ""
        alt = esc(html.unescape(re.sub(r"<[^>]+>|\x00\d+\x00", "", caption)))
        return hold(f'<figure><img src="{esc(url)}" alt="{alt}" loading="lazy">') + note + "</figure>"

    def media(m):
        tag, a, caption = m.group(1), attrs(m.group(2)), (m.group(3) or "").strip()
        source = a.get("source") or a.get("url") or ""
        if tag == "image":
            return image(source, caption)
        url = source if tag in ("bookmark", "embed") else files.resolve(source)
        if not url or not url.startswith(("http", "/")):
            warn(f"Left out a {tag} block that could not be read.")
            return ""
        name = caption or (urllib.parse.urlsplit(url).netloc if url.startswith("http") else f"Download {tag}")
        return hold(f'<a href="{esc(url)}">') + name + "</a>"

    text = re.sub(r"<(image|file|pdf|video|audio|bookmark|embed)\b([^>]*?)(?:/>|>(.*?)</\1>)", media, text, flags=re.S)
    text = re.sub(r"!\[([^\]]*)\]\(((?:[^()\s]|\([^()\s]*\))+)\)", lambda m: image(m.group(2), m.group(1)), text)

    # Inline tags
    def mention(m):
        url, label = attrs(m.group(1)).get("url", ""), (m.group(2) or "").strip()
        found = UUID.findall(url)
        target = links.get(found[-1].replace("-", "").lower()) if found else None
        return hold(f'<a href="{target}">') + label + "</a>" if target and label else label

    def when(m):
        a = attrs(m.group(1))
        return " to ".join(nice_date(a[k]) for k in ("start", "end") if a.get(k))

    text = re.sub(r"<mention\b([^>]*?)(?:/>|>(.*?)</mention>)", mention, text, flags=re.S)
    text = re.sub(r"<date\b([^>]*?)/>", when, text)
    text = re.sub(r"</?(span|synced-block|synced-block-reference|tabs|tab|link-preview|mail|external_object_instance)\b[^>]*>", "", text)

    # Blocks. markdown="1" tells kramdown to read the Markdown inside.
    def toggle(m):
        title = "" if m.group(1).strip() == "" else m.group(1).strip()
        return f'<details markdown="1">\n<summary markdown="span">{title or "Details"}</summary>\n\n'

    def callout(m):
        icon = attrs(m.group(1)).get("icon", "")
        icon = "" if not icon or re.match(r"[\w:/]", icon) else f'<span class="callout-icon">{esc(icon)}</span>\n'
        return f'<div class="callout" markdown="1">\n{icon}<div markdown="1">\n'

    text = re.sub(r"<toggle\b[^>]*>[ \t]*\n?([^\n]*)\n?", toggle, text)
    text = text.replace("</toggle>", "\n</details>")
    text = re.sub(r"<callout\b([^>]*)>[ \t]*\n?", callout, text)
    text = text.replace("</callout>", "\n</div>\n</div>")
    text = re.sub(r"<quote\b[^>]*>", '<blockquote markdown="1">', text).replace("</quote>", "\n</blockquote>")
    text = re.sub(r"<columns\b[^>]*>", '<div class="columns" markdown="1">', text)
    text = re.sub(r"<column\b[^>]*>", '<div markdown="1">', text)
    text = re.sub(r"</columns?>", "\n</div>", text)
    text = re.sub(r"<todo\b([^>]*)>", lambda m: "☑ " if attrs(m.group(1)).get("checked") == "true" else "☐ ", text)
    text = text.replace("</todo>", "\n")
    text = re.sub(r"</?colgroup>|<col\b[^>]*/?>", "", text)
    text = re.sub(r"<(p|h[1-4]|td|th)\b[^>]*>", lambda m: f'<{m.group(1)} markdown="span">', text)
    text = re.sub(r"<(li)\b[^>]*>", r'<\1 markdown="1">', text)
    text = re.sub(r"<(table|tr|ul)\b[^>]*>", r"<\1>", text)

    lines = []
    for line in text.split("\n"):
        line = re.sub(r"^# ", "## ", line)  # the page title is the only top-level heading
        line = re.sub(r"\\$", "<br />", line)
        if not line.lstrip().startswith("|"):
            line = line.replace("|", "&#124;")  # else kramdown sees a table
        lines.append(line)
    text = "\n".join(lines)

    while re.search(r"\x00\d+\x00", text):
        text = re.sub(r"\x00(\d+)\x00", lambda m: held[int(m.group(1))], text)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


# ---------------------------------------------------------------- site files


def existing_notes(folder):
    """Map notion_id to file for notes this script wrote before."""
    found = {}
    for path in folder.glob("*.md"):
        m = re.search(r'^notion_id: "([0-9a-f-]+)"$', path.read_text(encoding="utf-8").split("\n---\n")[0], re.M)
        if m:
            found[m.group(1)] = path
    return found


def main():
    source_id, columns = find_database()
    folder = ROOT / "_notes"
    folder.mkdir(exist_ok=True)
    old = existing_notes(folder)
    managed = set(old.values())
    taken = {p.name for p in folder.glob("*.md")}

    pages, targets = [], {}
    for page in sorted(published_pages(source_id, columns), key=lambda p: (p["created_time"], p["id"])):
        title = plain(page["properties"]["title"], "title")
        if not title:
            warn("Skipped a published page that has no title.")
            continue
        path = old.get(page["id"])  # keep the address when a note is renamed
        if not path:
            name = slugify(title) or "note"
            if f"{name}.md" in taken:
                name += "-" + page["id"].replace("-", "")[-6:]
            path = folder / f"{name}.md"
            taken.add(path.name)
        pages.append((page, title, path))
        targets[page["id"].replace("-", "")] = f"/notes/{path.stem}/"

    output = {}
    for page, title, path in pages:
        result = api("GET", f"/pages/{page['id']}/markdown?markdown_version=v2")
        if result.get("truncated"):
            sys.exit(f"::error::\"{title}\" is too long for Notion to export in one piece. Split it into two pages.")
        files = Files(page["id"])
        body = convert(result["markdown"], files, targets)
        props = page["properties"]

        def value(column, kind, field):
            return ((props.get(column) or {}).get(kind) or {}).get(field) or ""

        front = {
            "title": title,
            "kind": "portfolio" if value("type", "select", "name").lower().startswith("portfolio") else "notes",
            "date": (value("date", "date", "start") or page["created_time"])[:10],
        }
        if summary := plain(props.get("summary", {}), "rich_text"):
            front["description"] = summary
        if props.get("hide from search engines", {}).get("checkbox"):
            front.update(noindex=True, sitemap=False)
        front["notion_id"] = page["id"]
        head = "".join(f"{k}: {json.dumps(v, ensure_ascii=False)}\n" for k, v in front.items())
        head = head.replace(f'date: "{front["date"]}"', f"date: {front['date']}")
        body = re.sub(r"\{%(-?\s*endraw)", r"{&#37;\1", body)  # or a note could close the raw block
        output[path] = f"---\n{head}---\n{{% raw %}}\n{body}{{% endraw %}}\n".encode()
        output.update({ROOT / p: data for p, data in files.saved.items()})

    media = ROOT / "assets/img/notes"
    for path in managed | {p for p in media.rglob("*") if p.is_file()}:
        if path not in output:
            path.unlink()
            print(f"Removed {path.relative_to(ROOT)}")
    for path, data in output.items():
        if not path.exists() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            print(f"Wrote {path.relative_to(ROOT)}")
    print(f"{len(pages)} published page(s) in Notion.")


if __name__ == "__main__":
    main()
