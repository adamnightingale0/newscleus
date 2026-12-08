#!/usr/bin/env python3
"""One-off importer: pulls every post and page from the old WordPress.com blog
and writes Jekyll posts (_posts/*.html) plus local copies of all images.

Usage: python3 tools/import_wp.py [path/to/export-folder]
Without an argument it reads the public WordPress.com REST API directly.
"""
import html, json, os, re, sys, hashlib, urllib.parse
import requests
from bs4 import BeautifulSoup, Comment

SITE = "newscleuscouk.wordpress.com"
API = f"https://public-api.wordpress.com/rest/v1.1/sites/{SITE}/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, "assets", "img", "posts")
OLD_HOSTS = {SITE, "newscleus.co.uk", "www.newscleus.co.uk"}
AUTHORS = {"alfiehighland": "alfie"}  # anyone else -> adam
KEEP_CLASS = {"wp-block-gallery": "gallery", "wp-block-columns": "columns",
              "wp-block-button__link": "btn-link", "has-small-font-size": "small-text"}
S = requests.Session()
S.headers["User-Agent"] = "newscleus-migration/1.0"

def get_all(kind):
    r = S.get(API + "posts", params={"number": 100, "type": kind}, timeout=60)
    r.raise_for_status()
    return r.json()["posts"]

img_cache = {}
HERO = []
EXPORT_IMAGES = None
EXPORT_DIR = None
def local_image(url):
    """Download an image once; return its site-relative path (or None)."""
    base = url.split("?")[0].split("#")[0]
    if base.startswith("//"): base = "https:" + base
    if base in img_cache: return img_cache[base]
    p = urllib.parse.urlparse(base)
    path = p.path
    # undo WP resized variants (-1024x768) to get the original
    orig = re.sub(r"-\d+x\d+(\.\w+)$", r"\1", path)
    m = re.search(r"/(\d{4})/(\d{2})/([^/]+)$", orig)
    sub = f"{m.group(1)}/{m.group(2)}" if m else "external"
    name = (m.group(3) if m else os.path.basename(orig)) or hashlib.md5(base.encode()).hexdigest()[:10] + ".jpg"
    name = re.sub(r"[^\w.\-]", "-", urllib.parse.unquote(name))
    dest_rel = f"/assets/img/posts/{sub}/{name}"
    dest = os.path.join(ROOT, dest_rel.lstrip("/"))
    if not os.path.exists(dest) and EXPORT_IMAGES is not None:
        f = EXPORT_IMAGES.get(base) or EXPORT_IMAGES.get(url)
        if not f:
            print("  ! image not in export", base, file=sys.stderr); img_cache[base] = None; return None
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        import shutil; shutil.copy(os.path.join(EXPORT_DIR, "images", f), dest)
    if not os.path.exists(dest):
        host = p.netloc
        cands = [f"https://i0.wp.com/{host}{orig}?w=1600", f"https://i0.wp.com/{host}{path}?w=1600",
                 f"https://{host}{orig}", base]
        data = None
        for c in cands:
            try:
                r = S.get(c, timeout=60)
                if r.ok and r.headers.get("content-type", "").startswith("image") and len(r.content) > 200:
                    data = r.content; break
            except requests.RequestException:
                pass
        if data is None:
            print("  ! could not fetch image", base, file=sys.stderr)
            img_cache[base] = None
            return None
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f: f.write(data)
    img_cache[base] = dest_rel
    return dest_rel

def relink(href):
    try: p = urllib.parse.urlparse(href)
    except ValueError: return href
    if p.netloc in OLD_HOSTS and not re.search(r"\.(jpe?g|png|gif|webp|pdf)$", p.path, re.I):
        return (p.path or "/") + (("#" + p.fragment) if p.fragment else "")
    return href

def clean(content):
    soup = BeautifulSoup(content, "html.parser")
    for c in soup.find_all(string=lambda s: isinstance(s, Comment)): c.extract()
    for sel in ["div.sharedaddy", "div.jp-relatedposts", "div#jp-post-flair", "script", "style",
                "div.wp-block-jetpack-subscriptions", "form"]:
        for el in soup.select(sel): el.decompose()
    # WordPress column layouts: image-only rows become a gallery, text columns are stacked
    for cols in soup.select(".wp-block-columns"):
        if not cols.get_text(strip=True) and cols.find("img"):
            cols["class"] = ["wp-block-gallery"]
            for c in cols.select(".wp-block-column"): c.unwrap()
        else:
            for c in cols.select(".wp-block-column"): c.unwrap()
            cols.unwrap()
    for img in soup.find_all("img"):
        src = img.get("data-orig-file") or img.get("src") or ""
        if not src or "gravatar.com" in src or "pixel.wp.com" in src:
            img.decompose(); continue
        loc = local_image(src)
        if not loc:  # image no longer available: drop it (and an emptied figure)
            fig = img.find_parent("figure"); img.decompose()
            if fig and not fig.find("img") and not fig.get_text(strip=True): fig.decompose()
            continue
        alt = img.get("alt", "")
        img.attrs = {"src": loc, "alt": alt, "loading": "lazy"}
    for a in soup.find_all("a", href=True):
        h = a["href"]
        # links that just wrap an image pointing to the image file: drop the link
        if a.find("img") and re.search(r"\.(jpe?g|png|gif|webp)(\?|$)", h, re.I):
            a.unwrap(); continue
        a["href"] = relink(h)
        if a["href"].startswith("http"):
            a["target"] = "_blank"; a["rel"] = "noopener"
    for el in soup.find_all(True):
        cls = [KEEP_CLASS[c] for c in el.get("class", []) if c in KEEP_CLASS]
        keep = {}
        for k in ("href", "src", "alt", "loading", "target", "rel", "id", "colspan", "rowspan",
                  "start", "width", "height", "allowfullscreen", "frameborder", "title", "cite"):
            if k in el.attrs: keep[k] = el.attrs[k]
        if el.name == "img": keep.pop("width", None); keep.pop("height", None)
        if cls: keep["class"] = cls
        el.attrs = keep
    # drop empty paragraphs / spacer divs
    for el in soup.find_all(["p", "div", "span"]):
        if not el.get_text(strip=True) and not el.find(["img", "iframe", "video", "figure"]):
            el.decompose()
    # unwrap meaningless divs/spans
    for el in soup.find_all(["div", "span"]):
        if not el.attrs: el.unwrap()
    # first image becomes the post's hero, so drop it from the body if it has no caption
    first = soup.find(["figure", "img", "p"])
    if first is not None:
        if first.name == "img" or (first.name in ("figure", "p") and first.find("img") and not first.get_text(strip=True)):
            HERO.append(soup.find("img")["src"]); first.decompose()
    out = str(soup)
    # make site-local URLs work under any baseurl
    out = re.sub(r'(src|href)="/(?!/)', r'\1="{{ site.baseurl }}/', out)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    return out

def first_image(html_s):  # noqa
    m = re.search(r'<img[^>]+src="(/assets/[^"]+)"', html_s)
    return m.group(1) if m else None

def yaml_str(s):
    return json.dumps(s, ensure_ascii=False)

def main():
    global EXPORT_IMAGES, EXPORT_DIR
    if len(sys.argv) > 1:  # folder made by fetch_newscleus.py (content.json, images.json, images/)
        EXPORT_DIR = sys.argv[1]
        data = json.load(open(os.path.join(EXPORT_DIR, "content.json"), encoding="utf-8"))
        posts, pages = data["post"], data["page"]
        EXPORT_IMAGES = {k.split("?")[0]: v for k, v in json.load(open(os.path.join(EXPORT_DIR, "images.json")))["images"].items()}
    else:
        posts, pages = get_all("post"), get_all("page")
    os.makedirs(os.path.join(ROOT, "_posts"), exist_ok=True)
    for p in posts:
        title = html.unescape(p["title"]).strip()
        date = p["date"]
        slug = p["slug"]
        login = (p.get("author") or {}).get("login", "")
        author = AUTHORS.get(login, "adam")
        tags = p["tags"] if isinstance(p["tags"], list) else list(p["tags"].keys())
        tags = [t for t in tags]
        HERO.clear()
        body = clean(p["content"])
        desc = BeautifulSoup(p.get("excerpt", ""), "html.parser").get_text(" ", strip=True)
        desc = re.sub(r"\s*\[(…|&hellip;|\.\.\.)\]\s*$", "…", html.unescape(desc))
        img = None
        fi = p.get("featured_image")
        if fi: img = local_image(fi)
        img = img or (HERO[0] if HERO else None) or first_image(body.replace("{{ site.baseurl }}", ""))
        fm = ["---", f"title: {yaml_str(title)}", f"date: {date}", f"author: {author}"]
        if tags: fm.append("tags: [" + ", ".join(tags) + "]")
        if img: fm.append(f"image: {img}")
        if desc: fm.append(f"description: {yaml_str(desc)}")
        fm.append(f"wordpress_id: {p['ID']}")
        fm.append("---")
        fn = os.path.join(ROOT, "_posts", f"{date[:10]}-{slug}.html")
        with open(fn, "w", encoding="utf-8") as f:
            f.write("\n".join(fm) + "\n" + body + "\n")
        print("post", fn.split("/")[-1], "img" if img else "-")
    os.makedirs(os.path.join(ROOT, "tools", "export"), exist_ok=True)
    for pg in pages:  # kept for reference only; About/Contact are rewritten by hand
        with open(os.path.join(ROOT, "tools", "export", f"page-{pg['slug']}.html"), "w", encoding="utf-8") as f:
            f.write(clean(pg["content"]))

if __name__ == "__main__":
    main()
