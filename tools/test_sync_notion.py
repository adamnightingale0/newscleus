"""Run with: python3 -m unittest tools/test_sync_notion.py"""
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sync_notion as sync

A, B, C = ("%08d-0000-4000-8000-000000000000" % n for n in (1, 2, 3))


def page(pid, title, publish=True, kind="Notes", day=None, hide=False):
    return {"id": pid, "created_time": "2026-12-01T10:00:00.000Z", "in_trash": False, "properties": {
        "Name": {"title": [{"plain_text": title}] if title else []},
        "Publish": {"type": "checkbox", "checkbox": publish},
        "Type": {"select": {"name": kind} if kind else None},
        "Summary": {"rich_text": []},
        "Date": {"date": {"start": day} if day else None},
        "Hide from search engines": {"checkbox": hide}}}


FULL = {"Name": {"type": "title"}, "Publish": {"type": "checkbox"}, "Type": {"type": "select"},
        "Summary": {"type": "rich_text"}, "Date": {"type": "date"}, "Hide from search engines": {"type": "checkbox"}}


class Notion(BaseHTTPRequestHandler):
    pages, bodies, fail, sources = [], {}, False, {}

    def send(self, data, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        size = int(self.headers["Content-Length"])
        if self.path == "/search":
            return self.send(json.dumps({"results": [{"id": i} for i in self.sources], "has_more": False}).encode())
        start = int(json.loads(self.rfile.read(size)).get("start_cursor", 0))
        more = start + 1 < len(self.pages)
        self.send(json.dumps({"results": self.pages[start:start + 1], "has_more": more,
                              "next_cursor": str(start + 1) if more else None}).encode())

    def do_GET(self):
        if self.path.startswith("/img"):
            return self.send(b"png-bytes", "image/png")
        if self.path.startswith("/data_sources/"):
            return self.send(json.dumps({"properties": self.sources[self.path.split("/")[2]]}).encode())
        if self.fail:
            return self.send(b"{}", status=403)
        pid = self.path.split("/")[2]
        self.send(json.dumps({"markdown": self.bodies.get(pid, "Text"), "truncated": False}).encode())

    def log_message(self, *_):
        pass


class Sync(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), Notion)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.temp = tempfile.TemporaryDirectory()
        sync.API, sync.ROOT = self.base, Path(self.temp.name)
        os.environ["NOTION_TOKEN"] = "x"
        Notion.pages, Notion.bodies, Notion.fail = [], {}, False
        Notion.sources = {"other": {"Name": {"type": "title"}, "Done": {"type": "checkbox"}}, "notes": dict(FULL)}
        (sync.ROOT / "_notes").mkdir()
        (sync.ROOT / "_notes/by-hand.md").write_text("---\ntitle: Mine\n---\n")

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.temp.cleanup()

    def names(self):
        return sorted(p.name for p in (sync.ROOT / "_notes").iterdir())

    def test_only_ticked_pages_are_written(self):
        Notion.pages = [page(A, "Week 5: flu"), page(B, "Private", publish=False), page(C, "")]
        sync.main()
        self.assertEqual(self.names(), ["by-hand.md", "week-5-flu.md"])

    def test_front_matter(self):
        Notion.pages = [page(A, 'A "quoted" title', kind="Portfolio", day="2026-12-20", hide=True)]
        sync.main()
        text = (sync.ROOT / "_notes/a-quoted-title.md").read_text()
        for line in ('title: "A \\"quoted\\" title"', 'kind: "portfolio"', "date: 2026-12-20", "noindex: true", "sitemap: false"):
            self.assertIn(line + "\n", text)

    def test_rename_keeps_address_and_untick_removes(self):
        signed = f"{self.base}/img.png?X-Amz-Signature=1"
        Notion.pages, Notion.bodies = [page(A, "First")], {A: f"![A cell]({signed})"}
        sync.main()
        images = [p for p in (sync.ROOT / "assets").rglob("*") if p.is_file()]
        self.assertEqual(len(images), 1)
        self.assertIn(f"/assets/img/notes/{images[0].parent.name}/{images[0].name}", (sync.ROOT / "_notes/first.md").read_text())
        Notion.pages = [page(A, "Renamed")]
        sync.main()
        self.assertEqual(self.names(), ["by-hand.md", "first.md"])
        Notion.pages = []
        sync.main()
        self.assertEqual(self.names(), ["by-hand.md"])
        self.assertFalse(images[0].exists())

    def test_same_title_and_hand_written_name_do_not_collide(self):
        Notion.pages = [page(A, "By hand"), page(B, "Same"), page(C, "Same")]
        sync.main()
        self.assertEqual(len(self.names()), 4)
        self.assertIn("title: Mine", (sync.ROOT / "_notes/by-hand.md").read_text())

    def test_only_publish_is_required_and_case_is_ignored(self):
        Notion.sources = {"notes": {"Page": {"type": "title"}, "publish": {"type": "checkbox"}}}
        Notion.pages = [{"id": A, "created_time": "2026-12-01T10:00:00.000Z", "properties": {
            "Page": {"title": [{"plain_text": "Bare"}]}, "publish": {"type": "checkbox", "checkbox": True}}}]
        sync.main()
        text = (sync.ROOT / "_notes/bare.md").read_text()
        self.assertIn('kind: "notes"\ndate: 2026-12-01\n', text)

    def test_public_status(self):
        for kind in ("status", "select"):
            Notion.sources = {"notes": {"Name": {"type": "title"}, "Publish": {"type": kind}}}
            Notion.pages = []
            for n, state in enumerate(("Public", "Private", "Not public", None), 1):
                row = page("%08d-0000-4000-8000-000000000000" % n, f"Note {n}")
                row["properties"]["Publish"] = {"type": kind, kind: {"name": state} if state else None}
                Notion.pages.append(row)
            sync.main()
            self.assertEqual(self.names(), ["by-hand.md", "note-1.md"])

    def test_no_or_several_databases_stop_the_sync(self):
        Notion.pages = [page(A, "One")]
        for sources in ({}, {"x": {"Publish": {"type": "rich_text"}}}, {"x": dict(FULL), "y": dict(FULL)}):
            Notion.sources = sources
            with self.assertRaises(SystemExit):
                sync.main()
        self.assertEqual(self.names(), ["by-hand.md"])

    def test_error_changes_nothing(self):
        Notion.pages = [page(A, "One")]
        sync.main()
        Notion.fail = True
        Notion.pages = [page(A, "One"), page(B, "Two")]
        with self.assertRaises(SystemExit):
            sync.main()
        self.assertEqual(self.names(), ["by-hand.md", "one.md"])


class Convert(unittest.TestCase):
    def convert(self, text, links=None):
        return sync.convert(text, sync.Files(A), links or {})

    def test_private_parts_are_dropped(self):
        out = self.convert('Hi\n\n<page url="https://x">Secret child</page>\n\n<database url="https://x">Secret db</database>\n\n'
                           "<meeting-notes>\nSecret call<meeting-notes-section-notes>x</meeting-notes-section-notes></meeting-notes>\n\nBye")
        self.assertNotIn("Secret", out)
        self.assertIn("Hi", out)
        self.assertIn("Bye", out)

    def test_code_is_untouched(self):
        block = "```py\nx = '<callout>' | y  # \\\n<page url=\"a\">b</page>\n```"
        self.assertIn(block, self.convert(block))
        self.assertIn("`<toggle> | $x$`", self.convert("Use `<toggle> | $x$` here"))

    def test_maths_and_money(self):
        self.assertIn("$$E=mc^2$$", self.convert("So $E=mc^2$ holds"))
        self.assertIn("$5 and $10", self.convert("Between $5 and $10 each"))

    def test_mentions(self):
        tag = f'<mention url="https://app.notion.com/p/{A.replace("-", "")}">Other</mention>'
        self.assertEqual(self.convert(tag, {A.replace("-", ""): "/notes/other/"}), '<a href="/notes/other/">Other</a>\n')
        self.assertEqual(self.convert(tag), "Other\n")

    def test_pipes_outside_tables(self):
        self.assertIn("a &#124; b", self.convert("a | b"))
        self.assertIn("| a | b |", self.convert("| a | b |\n| --- | --- |\n| 1 | 2 |"))


if __name__ == "__main__":
    unittest.main()
