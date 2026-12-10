"""Tests for dot_local/bin/executable_ambient-daily.

Run with /usr/bin/python3 on purpose: launchd runs the script with the
system Python 3.9, so a newer interpreter could hide syntax it lacks.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import fcntl
import importlib.util
import io
import json
import os
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
from collections import Counter
from importlib.machinery import SourceFileLoader
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_loader = SourceFileLoader("ambient_daily", str(ROOT / "dot_local/bin/executable_ambient-daily"))
_spec = importlib.util.spec_from_loader("ambient_daily", _loader)
assert _spec is not None
ad = importlib.util.module_from_spec(_spec)
# dataclasses resolve string annotations through sys.modules, so the module
# must be registered before it runs.
sys.modules["ambient_daily"] = ad
_loader.exec_module(ad)

APPS_MD = """---
date: 2026-10-05
---

## 12:52–12:53 · Claude · Ambient Context

file:
url: file:///Applications/Claude.app/

body line

## 13:04–15:16 · Wavebox · Meet · Flipples 定例

url: https://meet.google.com/abc

## 15:20–15:25 · Ghostty · zsh

## 23:57–00:00 · Vivaldi · night reading
"""


# No return annotation: the script is loaded at runtime, so its Config is not a type mypy can see
def make_config(root: Path):
    return ad.Config(
        ac_root=root / "ac",
        vault=root / "vault",
        socket=root / "control.sock",
        prompt_file=root / "prompt.md",
        claude="/nonexistent/claude",
        kb_wait=1.0,
        poll=0.01,
        lock_file=root / "lock",
        notify=False,
    )


class TimelineTest(unittest.TestCase):
    def setUp(self):
        self.blocks = ad.parse_timeline(APPS_MD)

    def test_parses_headings_apps_titles_and_refs(self):
        self.assertEqual(len(self.blocks), 4)
        first = self.blocks[0]
        self.assertEqual((first.start, first.end, first.app, first.title), (772, 773, "Claude", "Ambient Context"))
        self.assertEqual(first.ref, "file:///Applications/Claude.app/")

    def test_title_keeps_inner_separators(self):
        self.assertEqual(self.blocks[1].app, "Wavebox")
        self.assertEqual(self.blocks[1].title, "Meet · Flipples 定例")

    def test_block_ending_at_midnight_ends_at_1440(self):
        self.assertEqual((self.blocks[3].start, self.blocks[3].end), (1437, 1440))

    def test_timeline_text_lists_one_line_per_block(self):
        lines = ad.timeline_text(self.blocks).splitlines()
        self.assertEqual(lines[1], "13:04-15:16 · Wavebox · Meet · Flipples 定例 · https://meet.google.com/abc")
        self.assertEqual(lines[3], "23:57-00:00 · Vivaldi · night reading")

    def test_snap_keeps_range_inside_blocks(self):
        self.assertEqual(ad.snap_range("13:10-15:00", self.blocks), "13:10-15:00")

    def test_snap_moves_ends_in_gaps_to_nearest_block_edge(self):
        self.assertEqual(ad.snap_range("13:00-15:18", self.blocks), "13:04-15:16")

    def test_snap_handles_midnight(self):
        self.assertEqual(ad.snap_range("23:58-00:00", self.blocks), "23:58-00:00")

    def test_snap_accepts_en_dash_and_spaces(self):
        self.assertEqual(ad.snap_range("13:10 – 13:20", self.blocks), "13:10-13:20")

    def test_snap_rejects_garbage(self):
        self.assertIsNone(ad.snap_range("午後", self.blocks))
        self.assertIsNone(ad.snap_range("25:00-26:00", self.blocks))
        self.assertIsNone(ad.snap_range("13:10-13:20", []))

    def test_read_timeline_of_missing_day_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = make_config(Path(tmp))
            self.assertEqual(ad.read_timeline(cfg, dt.date(2026, 10, 5)), [])


MANIFEST = """---
date: 2026-10-05
ingest_apps.disposition: {apps}
ingest_messages.disposition: skipped
ingest_websites.disposition: accepted
---
"""


def write_kb(kb_dir: Path, apps: str = "accepted", missing: tuple = ()) -> None:
    kb_dir.mkdir(parents=True, exist_ok=True)
    (kb_dir / "manifest.md").write_text(MANIFEST.format(apps=apps), encoding="utf-8")
    for name in ad.KB_FILES:
        if name in missing:
            continue
        body = "## Flipples\n\n第2弾の日程を確定 13:04-15:16" if name == "threads.md" else "Nothing evident."
        (kb_dir / name).write_text(f"---\ndate: 2026-10-05\nkind: kb\n---\n\n{body}\n", encoding="utf-8")


class KnowledgeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.kb = Path(self.tmp.name) / "KB" / "2026-10-05"

    def tearDown(self):
        self.tmp.cleanup()

    def test_ready_when_apps_accepted_and_all_files_present(self):
        write_kb(self.kb)
        self.assertTrue(ad.kb_is_ready(self.kb))

    def test_ready_when_apps_skipped(self):
        write_kb(self.kb, apps="skipped")
        self.assertTrue(ad.kb_is_ready(self.kb))

    def test_not_ready_when_any_call_rejected(self):
        write_kb(self.kb, apps='rejected: issues.md: a line carries no time range: "x"')
        self.assertFalse(ad.kb_is_ready(self.kb))

    def test_not_ready_when_a_file_is_missing(self):
        write_kb(self.kb, missing=("threads.md",))
        self.assertFalse(ad.kb_is_ready(self.kb))

    def test_not_ready_without_manifest(self):
        self.assertFalse(ad.kb_is_ready(self.kb))

    def test_read_kb_skips_empty_files_and_frontmatter(self):
        write_kb(self.kb)
        text = ad.read_kb(self.kb)
        self.assertIn("### threads.md", text)
        self.assertIn("第2弾の日程を確定 13:04-15:16", text)
        self.assertNotIn("Nothing evident.", text)
        self.assertNotIn("kind: kb", text)


class FakeAC:
    """A control socket that answers like Ambient Context and records requests."""

    def __init__(self, path: Path, reply):
        fake = self

        class Handler(socketserver.StreamRequestHandler):
            def handle(self):
                request = json.loads(self.rfile.readline().decode("utf-8"))
                fake.requests.append(request)
                self.wfile.write((json.dumps(reply(request)) + "\n").encode("utf-8"))

        self.requests: list[dict] = []
        self.server = socketserver.UnixStreamServer(str(path), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def serve_fake_ac(test: unittest.TestCase, path: Path, reply) -> FakeAC:
    """Starts a FakeAC and registers its shutdown with the test."""
    fake = FakeAC(path, reply)
    # Cleanups run last-in first-out, so the server stops before the temp dir
    # holding its socket (registered in setUp) is removed.
    test.addCleanup(fake.close)
    return fake


def ac_reply(states, on_done=None):
    """Answers ingest_day with job-1, then job_status with the given states in order."""
    remaining = list(states)

    def reply(request):
        if request["op"] == "ingest_day":
            return {"status": "ok", "body": {"job_id": "job-1", "status": "queued"}}
        state = remaining.pop(0) if remaining else "done"
        if state == "done" and on_done:
            on_done()
        if state == "not_found":
            return {"status": "err", "body": {"code": "not_found", "message": "No job"}}
        return {"status": "ok", "body": {"id": "job-1", "status": state}}

    return reply


class EnsureKbTest(unittest.TestCase):
    def setUp(self):
        # Unix socket paths must stay under 104 bytes, so avoid the long $TMPDIR.
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.root = Path(self.tmp.name)
        self.cfg = make_config(self.root)
        self.date = dt.date(2026, 10, 5)
        self.kb = self.cfg.ac_root / "KB" / "2026-10-05"
        apps = self.cfg.ac_root / "Days" / "2026-10-05" / "apps.md"
        apps.parent.mkdir(parents=True)
        apps.write_text(APPS_MD, encoding="utf-8")
        self.addCleanup(self.tmp.cleanup)

    def serve(self, reply) -> FakeAC:
        return serve_fake_ac(self, self.cfg.socket, reply)

    def test_requests_ingest_and_waits_until_done(self):
        fake = self.serve(ac_reply(["queued", "running", "done"], on_done=lambda: write_kb(self.kb)))
        self.assertTrue(ad.ensure_kb(self.cfg, self.date, sleep=lambda _: None))
        ops = [request["op"] for request in fake.requests]
        self.assertEqual(ops, ["ingest_day", "job_status", "job_status", "job_status"])
        self.assertEqual(fake.requests[0]["date"], "2026-10-05")

    def test_failed_object_status_ends_the_wait(self):
        fake = self.serve(ac_reply([{"failed": {"stderr": "boom"}}]))
        self.assertFalse(ad.ensure_kb(self.cfg, self.date, sleep=lambda _: None))
        self.assertEqual(len(fake.requests), 2)

    def test_not_found_after_restart_ends_the_wait_and_trusts_the_manifest(self):
        write_kb(self.kb)
        # The manifest predates apps.md here, so a request is still made.
        os.utime(self.kb / "manifest.md", (0, 0))
        fake = self.serve(ac_reply(["not_found"]))
        self.assertTrue(ad.ensure_kb(self.cfg, self.date, sleep=lambda _: None))
        self.assertEqual([request["op"] for request in fake.requests], ["ingest_day", "job_status"])

    def test_fresh_kb_needs_no_request(self):
        write_kb(self.kb)
        fake = self.serve(ac_reply([]))
        self.assertTrue(ad.ensure_kb(self.cfg, self.date))
        self.assertEqual(fake.requests, [])

    def test_missing_socket_falls_back_to_existing_kb(self):
        write_kb(self.kb, apps="accepted")
        os.utime(self.kb / "manifest.md", (0, 0))
        self.assertTrue(ad.ensure_kb(self.cfg, self.date))

    def test_missing_socket_without_kb_is_not_ready(self):
        self.assertFalse(ad.ensure_kb(self.cfg, self.date))

    def test_gives_up_after_the_wait_limit(self):
        self.serve(ac_reply(["running"] * 1000))
        ticks = iter(range(0, 10_000))
        self.assertFalse(ad.ensure_kb(self.cfg, self.date, sleep=lambda _: None, clock=lambda: next(ticks)))


class VaultTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def note(self, rel: str, text: str) -> None:
        path = self.vault / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_frontmatter_tags_in_every_yaml_shape(self):
        self.assertEqual(ad.frontmatter_tags(["tags:", "  - a", "- b", "title: x"]), ["a", "b"])
        self.assertEqual(ad.frontmatter_tags(["tags: [a, 'b', \"c\"]"]), ["a", "b", "c"])
        self.assertEqual(ad.frontmatter_tags(["tags: solo"]), ["solo"])
        self.assertEqual(ad.frontmatter_tags(["title: x"]), [])

    def test_vocabulary_counts_frontmatter_and_inline_tags(self):
        self.note("Magic/a.md", "---\ntags:\n  - Magic\n---\n\nbody #python\n")
        self.note("Magic/b.md", "---\ntags: [magic]\n---\n\n```\n#fenced\n```\n#ff6b6b\n")
        tags, titles, _ = ad.vault_vocabulary(self.vault)
        self.assertEqual(tags["magic"], 2)
        self.assertEqual(tags["python"], 1)
        self.assertNotIn("fenced", tags)
        self.assertNotIn("ff6b6b", tags)
        self.assertEqual(titles, ["a", "b"])

    def test_titles_skip_daily_templates_and_dot_folders(self):
        self.note("Daily/2026-10-05.md", "x")
        self.note("Templates/for Templater/default.md", "x")
        self.note(".obsidian/plugins/x.md", "x")
        self.note("Hacking Papa/Flipples.md", "x")
        _, titles, _ = ad.vault_vocabulary(self.vault)
        self.assertEqual(titles, ["Flipples"])


FAKE_CLAUDE = """#!/usr/bin/python3
import json, os, sys
log = os.environ["FAKE_CLAUDE_LOG"]
with open(log, "a", encoding="utf-8") as f:
    f.write(json.dumps({"argv": sys.argv[1:], "stdin": sys.stdin.read()}) + "\\n")
mode = os.environ.get("FAKE_CLAUDE_MODE", "ok")
if mode == "garbage":
    print("Error: not logged in", file=sys.stderr)
    sys.exit(1)
payload = json.load(open(os.environ["FAKE_CLAUDE_PAYLOAD"], encoding="utf-8"))
reply = {"type": "result", "is_error": mode == "error", "result": "x", "structured_output": payload}
print(json.dumps(reply))
"""

PAYLOAD = {
    "narrative": [{"text": "午後は**Flipples**の定例で日程を詰めた", "range": "13:00-15:16"}],
    "time_use": [{"range": "13:04-15:16", "category": "会議", "label": "Flipples 定例", "apps": ["Wavebox"]}],
    "outcomes": [{"text": "[[Flipples]] 第2弾のスケジュールを確定 #1082", "range": "13:04-15:16"}],
    "open": [{"text": "Brinno動画消失の原因調査", "range": "15:20-15:25"}],
    "tags": ["Flipples", "#video", "Bad Tag!", "daily"],
}


class FakeClaude:
    def __init__(self, root: Path, payload: dict = PAYLOAD):
        self.path = root / "fake-claude"
        self.path.write_text(FAKE_CLAUDE, encoding="utf-8")
        self.path.chmod(0o755)
        self.log = root / "claude.log"
        payload_file = root / "payload.json"
        payload_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.environ["FAKE_CLAUDE_LOG"] = str(self.log)
        os.environ["FAKE_CLAUDE_PAYLOAD"] = str(payload_file)
        os.environ["FAKE_CLAUDE_MODE"] = "ok"

    def calls(self) -> list:
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]


class GenerateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg = make_config(self.root)
        self.fake = FakeClaude(self.root)
        self.cfg.claude = str(self.fake.path)
        self.blocks = ad.parse_timeline(APPS_MD)

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_prompt_fills_every_placeholder(self):
        template = "{{DATE}}|{{TIMELINE}}|{{KB}}|{{TAGS}}|{{NOTES}}"
        prompt = ad.build_prompt(
            template, dt.date(2026, 10, 5), self.blocks, "KB", Counter({"magic": 14, "aotake": 8}), ["Flipples"]
        )
        self.assertNotIn("{{", prompt)
        self.assertIn("2026-10-05|12:52-12:53 · Claude", prompt)
        self.assertIn("|KB|" + "\n".join(["magic (14)", "aotake (8)"]) + "|Flipples", prompt)

    def test_input_hash_changes_with_kb_only_when_inputs_change(self):
        first = ad.input_hash("t", self.blocks, "kb")
        self.assertEqual(first, ad.input_hash("t", self.blocks, "kb"))
        self.assertNotEqual(first, ad.input_hash("t", self.blocks, "kb2"))
        self.assertRegex(first, r"^[0-9a-f]{16}$")

    def test_generate_returns_structured_output_and_isolates_claude(self):
        self.assertEqual(ad.generate(self.cfg, "prompt body"), PAYLOAD)
        call = self.fake.calls()[0]
        self.assertEqual(call["stdin"], "prompt body")
        for flag in ("-p", "--safe-mode", "--no-session-persistence", "--json-schema"):
            self.assertIn(flag, call["argv"])
        self.assertEqual(call["argv"][call["argv"].index("--tools") + 1], "")
        self.assertEqual(call["argv"][call["argv"].index("--model") + 1], "claude-sonnet-5")

    def test_generate_raises_on_is_error(self):
        os.environ["FAKE_CLAUDE_MODE"] = "error"
        with self.assertRaises(ad.GenerationError):
            ad.generate(self.cfg, "p")

    def test_generate_raises_on_non_json_output(self):
        os.environ["FAKE_CLAUDE_MODE"] = "garbage"
        with self.assertRaises(ad.GenerationError):
            ad.generate(self.cfg, "p")

    def test_generate_raises_when_claude_is_missing(self):
        self.cfg.claude = str(self.root / "nope")
        with self.assertRaises(ad.GenerationError):
            ad.generate(self.cfg, "p")


class NormalizeTest(unittest.TestCase):
    def setUp(self):
        self.blocks = ad.parse_timeline(APPS_MD)

    def test_clean_text(self):
        self.assertEqual(ad.clean_text("a\n  **b**  *c*"), "a b c")
        self.assertEqual(ad.clean_text("PR #1082 と #tag"), "PR #1082 と \\#tag")
        self.assertEqual(ad.clean_text("PR #1082、#5) と [PR #6](u)"), "PR \\#1082、#5) と [PR #6](u)")
        self.assertEqual(ad.clean_text("PR #7をClose"), "PR \\#7をClose")
        self.assertEqual(ad.clean_text("PR #1472/1482"), "PR \\#1472/1482")
        self.assertEqual(ad.clean_text("見た https://e.com/x。"), "見た <https://e.com/x>。")
        self.assertEqual(ad.clean_text("[x](https://e.com) <https://e.org>"), "[x](https://e.com) <https://e.org>")
        self.assertEqual(ad.clean_text("[[Flipples]] と [[壊れ"), "Flipples と 壊れ")
        self.assertEqual(ad.clean_text("[[Flipples]] 確定"), "[[Flipples]] 確定")

    def test_normalize_tags_prefers_shape_and_vocab(self):
        vocab = Counter({"keihinhyojihou": 4, "Mixed_Case": 1})
        tags = ad.normalize_tags(["Flipples", "#video", "Bad Tag!", "daily", "keihinhyojihou", "video"], vocab)
        self.assertEqual(tags, ["flipples", "video", "keihinhyojihou"])

    def test_normalize_snaps_cleans_and_drops_bad_items(self):
        raw = dict(PAYLOAD)
        raw["outcomes"] = PAYLOAD["outcomes"] + [{"text": "時刻なし", "range": "いつか"}]
        note = ad.normalize(raw, self.blocks, Counter())
        self.assertEqual(note.narrative, [("午後はFlipplesの定例で日程を詰めた", "13:04-15:16")])
        self.assertEqual(note.outcomes, [("[[Flipples]] 第2弾のスケジュールを確定 #1082", "13:04-15:16")])
        self.assertEqual(note.time_use, [("13:04-15:16", "会議", "Flipples 定例", ["Wavebox"])])
        self.assertEqual(note.open, [("Brinno動画消失の原因調査", "15:20-15:25")])
        self.assertEqual(note.tags, ["flipples", "video"])

    def test_cited_line_holds_one_sentence(self):
        # The vault guideline wants one sentence per line, and a cited line is
        # one line, so a second sentence joins the first with a comma.
        raw = dict(PAYLOAD, narrative=[{"text": "朝は調査した。昼は「済。」と書いた。", "range": "13:04-15:16"}])
        note = ad.normalize(raw, self.blocks, Counter())
        self.assertEqual(note.narrative, [("朝は調査した、昼は「済。」と書いた", "13:04-15:16")])

    def test_normalize_fails_without_narrative_or_time_use(self):
        raw = dict(PAYLOAD, narrative=[{"text": "x", "range": "garbage"}])
        self.assertIsNone(ad.normalize(raw, self.blocks, Counter()))
        raw = dict(PAYLOAD, time_use=[])
        self.assertIsNone(ad.normalize(raw, self.blocks, Counter()))


EXPECTED_SECTION = """<!-- ambient-context:start -->
<!-- ambient-daily: in=0123456789abcdef tags=flipples,video -->

## Ambient Context

午後はFlipplesの定例で日程を詰めた 13:04-15:16

### 時間の使い方

- 13:04-15:16 会議: Flipples 定例（Wavebox）

### 成果

- [[Flipples]] 第2弾のスケジュールを確定 #1082 13:04-15:16

### 未完了

- [ ] Brinno動画消失の原因調査 15:20-15:25

<!-- ambient-context:end -->"""


class RenderTest(unittest.TestCase):
    def note(self):
        return ad.normalize(PAYLOAD, ad.parse_timeline(APPS_MD), Counter())

    def test_render_section_layout(self):
        lines = ad.render_section(self.note(), "0123456789abcdef")
        self.assertRegex(lines[1], r" out=[0-9a-f]{16} ")
        lines[1] = re.sub(r" out=[0-9a-f]+", "", lines[1])
        self.assertEqual("\n".join(lines), EXPECTED_SECTION)

    def test_empty_optional_sections_are_left_out(self):
        note = self.note()
        note.outcomes = []
        note.open = []
        text = "\n".join(ad.render_section(note, "0" * 16))
        self.assertNotIn("### 成果", text)
        self.assertNotIn("### 未完了", text)
        self.assertTrue(text.endswith("（Wavebox）\n\n<!-- ambient-context:end -->"))

    def test_meta_line_round_trips(self):
        line = ad.render_section(self.note(), "0123456789abcdef")[1]
        match = ad.META_RE.match(line)
        self.assertEqual(match.group(1, 3), ("0123456789abcdef", "flipples,video"))
        self.assertRegex(match.group(2), r"^[0-9a-f]{16}$")


CATEGORIES_MD = """# Categories

- 会議 · #e8590c · Meetings
- 開発 · #1c7ed6 · Coding
- 経営 · #2f9e44 · Running the company
- 連絡 · #f08c00 · Talking to people
- 執筆 · #ae3ec9 · Writing
- 調査 · #0ca678 · Research
- 制作 · #c2255c · Making things
- 私用 · #868e96 · Private
"""

CLIP_APPS_MD = """## 09:00–11:00 · Ghostty · zsh
"""


class CategoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.path = self.root / "categories.md"
        self.path.write_text(CATEGORIES_MD, encoding="utf-8")
        self.cats = ad.read_categories(self.path)
        self.addCleanup(self.tmp.cleanup)

    def test_schema_requires_category(self):
        item = ad.build_schema(self.cats)["properties"]["time_use"]["items"]
        self.assertEqual(item["properties"]["category"]["enum"], [c.name for c in self.cats])
        self.assertIn("category", item["required"])

    def test_categories_file_drives_schema(self):
        self.path.write_text(
            CATEGORIES_MD.replace("- 経営 · #2f9e44 · Running the company\n", "") + "- 事務 · #495057 · Paperwork\n",
            encoding="utf-8",
        )
        cats = ad.read_categories(self.path)
        enum = ad.build_schema(cats)["properties"]["time_use"]["items"]["properties"]["category"]["enum"]
        self.assertNotIn("経営", enum)
        self.assertEqual(enum[-1], "事務")
        prompt = ad.build_prompt("{{CATEGORIES}}", dt.date(2026, 10, 5), [], "", Counter(), [], categories=cats)
        self.assertIn("事務: Paperwork", prompt)
        self.assertNotIn("経営", prompt)

    def test_categories_default_when_missing(self):
        cats = ad.read_categories(self.root / "missing.md")
        self.assertEqual([c.name for c in cats], ["会議", "開発", "経営", "連絡", "執筆", "調査", "制作", "私用"])
        self.assertTrue(all(c.color.startswith("#") and c.description for c in cats))

    def test_category_name_must_be_two_non_ascii_characters(self):
        text = CATEGORIES_MD + "- 移動中 · #495057 · Commuting\n- AI · #495057 · Agents\n"
        with contextlib.redirect_stderr(io.StringIO()) as err:
            cats = ad.read_categories_text(text)
        self.assertEqual(len(cats), 8)
        self.assertIn("移動中", err.getvalue())

    def test_category_line_with_lookalike_separator_is_logged(self):
        # U+30FB looks like the U+00B7 separator, and an IME produces it by default
        text = CATEGORIES_MD + "- 移動 ・ #495057 ・ Commuting\n"
        with contextlib.redirect_stderr(io.StringIO()) as err:
            cats = ad.read_categories_text(text)
        self.assertEqual(len(cats), 8)
        self.assertIn("- 移動 ・ #495057 ・ Commuting", err.getvalue())

    def test_category_change_changes_hash(self):
        blocks = ad.parse_timeline(APPS_MD)
        before = ad.input_hash("t", blocks, "kb", "", ad.categories_text(self.cats))
        changed = ad.read_categories_text(CATEGORIES_MD.replace("Meetings", "Calls"))
        self.assertNotEqual(before, ad.input_hash("t", blocks, "kb", "", ad.categories_text(changed)))

    def test_overlap_clipped(self):
        raw = dict(
            PAYLOAD,
            time_use=[
                {"range": "09:00-10:00", "category": "開発", "label": "A", "apps": []},
                {"range": "09:30-11:00", "category": "会議", "label": "B", "apps": []},
                {"range": "10:30-10:45", "category": "連絡", "label": "C", "apps": []},
            ],
            narrative=[{"text": "x", "range": "09:00-10:00"}],
        )
        note = ad.normalize(raw, ad.parse_timeline(CLIP_APPS_MD), Counter(), categories=self.cats)
        self.assertEqual([(r, c) for r, c, _, _ in note.time_use], [("09:00-10:00", "開発"), ("10:00-11:00", "会議")])

    def test_unknown_category_dropped(self):
        raw = dict(
            PAYLOAD,
            time_use=PAYLOAD["time_use"]
            + [{"range": "15:20-15:25", "category": "雑務", "label": "片付け", "apps": []}],
        )
        note = ad.normalize(raw, ad.parse_timeline(APPS_MD), Counter(), categories=self.cats)
        self.assertEqual([c for _, c, _, _ in note.time_use], ["会議"])

    def test_render_time_use_line(self):
        raw = dict(PAYLOAD, time_use=[{"range": "13:00-15:16", "category": "会議", "label": "定例", "apps": ["Zoom"]}])
        note = ad.normalize(raw, ad.parse_timeline(APPS_MD), Counter())
        self.assertIn("- 13:04-15:16 会議: 定例（Zoom）", ad.render_section(note, "0" * 16))

    def test_relink_keeps_category(self):
        polish = ad.make_polish({"Flipples": "Flipples"}, ad.Glossary(), "")
        section = ["### 時間の使い方", "- 13:04-15:16 会議: Flipples 定例（Flipples）"]
        out = ad.relink_section([ad.START_MARKER, *section, ad.END_MARKER], polish)
        self.assertIn("- 13:04-15:16 会議: [[Flipples]] 定例（Flipples）", out)

    def test_legacy_line_without_category_relinks(self):
        polish = ad.make_polish({"Flipples": "Flipples"}, ad.Glossary(), "")
        body = [ad.START_MARKER, "### 時間の使い方", "- 13:04-15:16 AI: Flipples 定例（Flipples）", ad.END_MARKER]
        self.assertIn("- 13:04-15:16 AI: [[Flipples]] 定例（Flipples）", ad.relink_section(body, polish))


def block(start: int, end: int, app: str):
    return ad.Block(start, end, app, "")


def write_day_note(cfg, date: dt.date, time_use_lines: list[str]) -> Path:
    path = cfg.note_path(date)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = [ad.START_MARKER, "", "## Ambient Context", "", "x 13:04-15:16", "", "### 時間の使い方", ""]
    path.write_text("\n".join([f"# {date}", "", *body, *time_use_lines, "", ad.END_MARKER, ""]), encoding="utf-8")
    return path


class MetricsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg = make_config(self.root)
        self.addCleanup(self.tmp.cleanup)

    def test_fragmentation_counts_app_changes(self):
        blocks = [block(0, 30, "A"), block(30, 60, "A"), block(60, 90, "B"), block(100, 120, "A")]
        self.assertEqual(round(ad.fragmentation(blocks), 1), 1.1)

    def test_zero_length_block_counts_one_minute(self):
        blocks = [block(0, 59, "A"), block(600, 600, "B")]
        self.assertAlmostEqual(ad.fragmentation(blocks), 1.0)

    def test_fragmentation_none_under_one_hour(self):
        self.assertIsNone(ad.fragmentation([block(0, 30, "A"), block(30, 59, "B")]))

    def test_minutes_cross_midnight(self):
        m = ad.metrics_from_note([("23:15-00:02", "開発", "夜", [])], [])
        self.assertEqual(m.minutes["開発"], 47)

    def test_minutes_cover_all_categories(self):
        m = ad.metrics_from_note([("13:00-14:00", "会議", "定例", [])], [])
        self.assertEqual(list(m.minutes), [c.name for c in ad.DEFAULT_CATEGORIES])
        self.assertEqual(m.minutes["会議"], 60)
        self.assertEqual(m.minutes["私用"], 0)
        self.assertIsNone(m.fragmentation)

    def test_hand_edited_overlap_counted_once(self):
        m = ad.metrics_from_note([("10:00-12:00", "会議", "a", []), ("11:00-12:00", "開発", "b", [])], [])
        self.assertEqual((m.minutes["会議"], m.minutes["開発"]), (120, 0))

    def test_old_category_still_counted(self):
        write_day_note(
            self.cfg, dt.date(2026, 10, 5), ["- 10:00-10:30 事務: 書類（Preview）", "- 11:00-12:00 会議: 定例"]
        )
        m = ad.read_day_metrics(self.cfg, dt.date(2026, 10, 5))
        self.assertEqual(m.minutes["事務"], 30)
        self.assertEqual(m.minutes["会議"], 60)
        self.assertEqual(list(m.minutes)[-1], "事務")

    def test_read_day_metrics_legacy_note_is_none(self):
        write_day_note(self.cfg, dt.date(2026, 10, 5), ["- 10:00-10:30 書類の整理（Preview）"])
        self.assertIsNone(ad.read_day_metrics(self.cfg, dt.date(2026, 10, 5)))
        self.assertIsNone(ad.read_day_metrics(self.cfg, dt.date(2026, 10, 6)))

    def test_read_day_metrics_uses_the_capture(self):
        apps = self.cfg.ac_root / "Days" / "2026-10-05" / "apps.md"
        apps.parent.mkdir(parents=True)
        apps.write_text("## 09:00–10:00 · A · x\n\n## 10:00–11:00 · B · y\n", encoding="utf-8")
        write_day_note(self.cfg, dt.date(2026, 10, 5), ["- 09:00-11:00 開発: 実装"])
        self.assertEqual(ad.read_day_metrics(self.cfg, dt.date(2026, 10, 5)).fragmentation, 0.5)


def metrics(frag=12.0, **minutes):
    base = {c.name: 0 for c in ad.DEFAULT_CATEGORIES}
    base.update(minutes)
    return ad.DayMetrics(base, frag)


class ChartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = make_config(Path(self.tmp.name))
        self.cats = list(ad.DEFAULT_CATEGORIES)
        self.addCleanup(self.tmp.cleanup)

    def test_donut_has_slice_per_nonzero_category_and_total(self):
        svg = ad.donut_svg(metrics(会議=120, 開発=210), self.cats)
        self.assertEqual(svg.count('class="slice"'), 2)
        self.assertIn(">5.5h<", svg)
        self.assertIn(">会議 2.0h<", svg)
        self.assertNotIn("経営", svg)

    def test_donut_single_category_is_a_full_ring(self):
        svg = ad.donut_svg(metrics(開発=60), self.cats)
        self.assertEqual(svg.count('class="slice"'), 1)

    def test_donut_all_zero_draws_empty_ring(self):
        svg = ad.donut_svg(metrics(), self.cats)
        self.assertEqual(svg.count('class="slice"'), 0)
        self.assertIn('class="ring"', svg)

    def test_unlisted_category_drawn_gray(self):
        m = metrics(会議=60)
        m.minutes["事務"] = 30
        svg = ad.donut_svg(m, self.cats)
        self.assertGreater(svg.index(">事務 0.5h<"), svg.index(">会議 1.0h<"))
        self.assertIn(f'fill="{ad.UNLISTED_COLOR}"', svg)

    def test_week_svg_seven_columns_and_line_gap(self):
        start = dt.date(2026, 11, 23)
        days = [(start + dt.timedelta(days=i), None if i == 2 else metrics(会議=60 * i)) for i in range(7)]
        svg = ad.week_svg(days, self.cats)
        for label in "月火水木金土日":
            self.assertEqual(svg.count(f">{label}<"), 1)
        self.assertEqual(svg.count('class="frag"'), 2)

    def test_heat_level_thresholds(self):
        # Development time per day: median 1.4h and max 11.4h over 2026-10/11.
        cases = {None: -1, 0: 0, 59: 1, 60: 2, 179: 2, 180: 3, 359: 3, 360: 4}
        for minutes, level in cases.items():
            self.assertEqual(ad.heat_level(minutes), level, minutes)

    def test_month_grid_skips_outside_days(self):
        days = {dt.date(2026, 12, 1) + dt.timedelta(days=i): metrics(開発=30) for i in range(31)}
        svg = ad.month_svg(dt.date(2026, 12, 1), days)
        self.assertEqual(svg.count('class="day"'), 31)
        self.assertNotIn(">30</text><title>2026-11-30", svg)
        self.assertIn("<title>2026-12-31", svg)

    def test_month_calendar_shows_development_in_green(self):
        # The user's main work is development; the calendar shades by it in
        # GitHub-like green, apart from the 開発 category color.
        days = {dt.date(2026, 11, 2): metrics(開発=400, 会議=300), dt.date(2026, 11, 3): metrics(会議=300)}
        svg = ad.month_svg(dt.date(2026, 11, 1), days)
        self.assertIn('fill="#2da44e" fill-opacity="1.0"><title>2026-11-02 開発 6.7h', svg)
        # No development is an empty gray cell, as on GitHub, not a faint green.
        self.assertIn(f'fill="{ad.INK}" fill-opacity="0.12"><title>2026-11-03 開発 0.0h', svg)
        self.assertIn(">開発の時間（灰色の点線は記録なし）<", svg)
        self.assertIn(">6h+<", svg)
        self.assertNotIn("#1c7ed6", svg)

    def test_svg_text_uses_hiragino(self):
        week = [(dt.date(2026, 11, 23) + dt.timedelta(days=i), metrics()) for i in range(7)]
        for svg in (
            ad.donut_svg(metrics(), self.cats),
            ad.week_svg(week, self.cats),
            ad.month_svg(dt.date(2026, 11, 1), {}),
        ):
            self.assertIn('font-family="Hiragino Sans"', svg.split(">", 1)[0])

    def test_svg_unchanged_not_rewritten(self):
        self.assertTrue(ad.write_asset(self.cfg, "ac-day-2026-10-05.svg", "<svg/>"))
        path = self.cfg.assets_dir / "ac-day-2026-10-05.svg"
        os.utime(path, (0, 0))
        self.assertFalse(ad.write_asset(self.cfg, "ac-day-2026-10-05.svg", "<svg/>"))
        self.assertEqual(path.stat().st_mtime, 0)
        self.assertEqual(path.parent, self.cfg.vault / "_assets" / "ambient-daily")

    def test_write_asset_dry_run_writes_nothing(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertTrue(ad.write_asset(self.cfg, "x.svg", "<svg/>", dry_run=True))
        self.assertFalse((self.cfg.assets_dir / "x.svg").exists())


LEGACY_NOTE = """---
created: 2026-10-05 13:02:16+09:00
modified: 2026-10-06 12:14:33+09:00
tags:
  - daily
  - ambient-context
  - personal
---

# 2026-10-01

朝のメモ。

<!-- ambient-context:start -->

## Ambient Context

Source: [Summaries/2026-10-01.md](file:///x) · generated_by: claude-opus-5

### Sessions

- old

<!-- ambient-context:end -->

夜のメモ。
"""

NOW = "2026-10-07 06:00:00+09:00"


class WriteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg = make_config(self.root)
        self.cfg.daily_dir.mkdir(parents=True)
        self.date = dt.date(2026, 10, 1)
        self.path = self.cfg.daily_dir / "2026-10" / "2026-10-01.md"
        self.note = ad.normalize(PAYLOAD, ad.parse_timeline(APPS_MD), Counter())
        self.section = ad.render_section(self.note, "0123456789abcdef")

    def tearDown(self):
        self.tmp.cleanup()

    def test_new_note_layout(self):
        text = ad.compose(None, self.date, self.section, ["flipples"], NOW, touch=True)
        head = f"---\ncreated: {NOW}\ntags:\n  - daily\n  - ambient-context\n  - flipples\nmodified: {NOW}\n---\n\n# 2026-10-01\n\n"
        self.assertTrue(text.startswith(head + "<!-- ambient-context:start -->\n"))
        self.assertTrue(text.endswith("<!-- ambient-context:end -->\n"))

    def test_frontmatter_follows_vault_guideline_order(self):
        # Obsidian Writing Guidelines: created, tags, modified; the numbers come last.
        text = ad.compose(None, self.date, self.section, [], NOW, touch=True, metrics={"ac-会議": 60})
        self.assertTrue(
            text.startswith(
                f"---\ncreated: {NOW}\ntags:\n  - daily\n  - ambient-context\nmodified: {NOW}\nac-会議: 60\n---\n"
            )
        )
        old = f"---\ncreated: {NOW}\nmodified: 2026-01-01 00:00:00+09:00\ntags:\n  - daily\nac-会議: 1\n---\n\n# 2026-10-01\n"
        text = ad.compose(old, self.date, self.section, [], NOW, touch=True, metrics={"ac-会議": 60})
        self.assertTrue(
            text.startswith(
                f"---\ncreated: {NOW}\ntags:\n  - daily\n  - ambient-context\nmodified: {NOW}\nac-会議: 60\n---\n"
            )
        )

    def test_legacy_note_keeps_handwriting_and_linter_keys(self):
        text = ad.compose(LEGACY_NOTE, self.date, self.section, ["flipples"], NOW, touch=True)
        self.assertIn("created: 2026-10-05 13:02:16+09:00", text)
        self.assertIn(f"modified: {NOW}", text)
        self.assertIn("  - personal\n", text)
        self.assertIn("朝のメモ。", text)
        self.assertIn("夜のメモ。", text)
        self.assertNotIn("Source:", text)
        self.assertEqual(text.count(ad.START_MARKER), 1)

    def test_only_tags_this_script_added_are_removed(self):
        first = ad.compose(LEGACY_NOTE, self.date, self.section, ["flipples", "video"], NOW, touch=True)
        second_section = ad.render_section(self.note, "fedcba9876543210")
        second_section[1] = "<!-- ambient-daily: in=fedcba9876543210 tags=flipples -->"
        second = ad.compose(first, self.date, second_section, ["flipples"], NOW, touch=True)
        self.assertNotIn("  - video\n", second)
        self.assertIn("  - personal\n", second)
        self.assertIn("  - flipples\n", second)

    def test_flow_and_unindented_tags_are_merged(self):
        flow = "---\ntags: [personal, daily]\n---\n\n# 2026-10-01\n"
        text = ad.compose(flow, self.date, self.section, ["flipples"], NOW, touch=True)
        self.assertIn("tags:\n  - personal\n  - daily\n  - ambient-context\n  - flipples\n", text)
        bare = "---\ntags:\n- personal\n---\n\n# 2026-10-01\n"
        text = ad.compose(bare, self.date, self.section, ["flipples"], NOW, touch=True)
        self.assertIn("tags:\n  - personal\n  - daily\n", text)

    def test_unbalanced_markers_raise(self):
        broken = "# 2026-10-01\n\n<!-- ambient-context:start -->\nx\n"
        with self.assertRaises(ad.MarkerError):
            ad.compose(broken, self.date, self.section, [], NOW, touch=True)

    def test_write_note_is_idempotent_and_atomic(self):
        self.assertTrue(ad.write_note(self.cfg, self.date, self.section, ["flipples"]))
        before = self.path.read_text(encoding="utf-8")
        self.assertFalse(ad.write_note(self.cfg, self.date, self.section, ["flipples"]))
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["2026-10-01.md"])

    def test_flat_legacy_note_moves_into_month_folder(self):
        legacy = self.cfg.daily_dir / "2026-10-01.md"
        legacy.write_text(LEGACY_NOTE, encoding="utf-8")
        self.assertTrue(ad.write_note(self.cfg, self.date, self.section, ["flipples"]))
        self.assertFalse(legacy.exists())
        self.assertIn("朝のメモ。", self.path.read_text(encoding="utf-8"))

    def test_dry_run_leaves_flat_legacy_note_in_place(self):
        legacy = self.cfg.daily_dir / "2026-10-01.md"
        legacy.write_text(LEGACY_NOTE, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            ad.write_note(self.cfg, self.date, self.section, ["flipples"], dry_run=True)
        self.assertTrue(legacy.exists())
        self.assertFalse(self.path.exists())
        self.assertIn("朝のメモ。", out.getvalue())

    def test_dry_run_writes_nothing(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertTrue(ad.write_note(self.cfg, self.date, self.section, ["flipples"], dry_run=True))
        self.assertFalse(self.path.exists())
        self.assertIn("# 2026-10-01", out.getvalue())

    @unittest.skipUnless(shutil.which("markdownlint-cli2"), "markdownlint-cli2 not installed")
    def test_written_notes_pass_markdownlint(self):
        ad.write_note(self.cfg, self.date, self.section, ["flipples"])
        legacy = self.cfg.daily_dir / "2026-10-02.md"
        legacy.write_text(LEGACY_NOTE.replace("2026-10-01", "2026-10-02"), encoding="utf-8")
        ad.write_note(self.cfg, dt.date(2026, 10, 2), self.section, ["flipples"])
        (self.cfg.vault / ".markdownlint-cli2.jsonc").write_text('{"config":{"MD013":false}}', encoding="utf-8")
        result = subprocess.run(
            ["markdownlint-cli2", "Daily/**/*.md"], cwd=self.cfg.vault, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class DailyChartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.root = Path(self.tmp.name)
        self.cfg = make_config(self.root)
        self.fake = FakeClaude(self.root)
        self.cfg.claude = str(self.fake.path)
        self.cfg.prompt_file.write_text("{{DATE}}\n{{TIMELINE}}\n", encoding="utf-8")
        self.cfg.daily_dir.mkdir(parents=True)
        self.date = dt.date(2026, 10, 5)
        apps = self.cfg.ac_root / "Days" / "2026-10-05" / "apps.md"
        apps.parent.mkdir(parents=True)
        apps.write_text(APPS_MD, encoding="utf-8")
        write_kb(self.cfg.ac_root / "KB" / "2026-10-05")
        self.path = self.cfg.note_path(self.date)
        self.stderr = contextlib.redirect_stderr(io.StringIO())
        self.log = self.stderr.__enter__()
        self.addCleanup(self.tmp.cleanup)

    def tearDown(self):
        self.stderr.__exit__(None, None, None)

    def note(self):
        return ad.normalize(PAYLOAD, ad.parse_timeline(APPS_MD), Counter())

    def hand_edit(self, old: str, new: str) -> None:
        text = self.path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.path.write_text(text.replace(old, new), encoding="utf-8")

    def test_section_embeds_chart_before_time_use(self):
        lines = ad.render_section(self.note(), "0" * 16, metrics(17.3, 会議=132), "ac-day-2026-10-06.svg")
        index = lines.index("### 時間の使い方")
        self.assertEqual(lines[index - 4 : index], ["![[ac-day-2026-10-06.svg]]", "", "細切れ度 17.3 回/時", ""])

    def test_fragmentation_line_omitted_when_none(self):
        lines = ad.render_section(self.note(), "0" * 16, metrics(None, 会議=132), "ac-day-2026-10-06.svg")
        self.assertFalse(any(line.startswith("細切れ度") for line in lines))
        self.assertIn("![[ac-day-2026-10-06.svg]]", lines)

    def test_frontmatter_metrics_written_and_replaced(self):
        section = ad.render_section(self.note(), "0" * 16)
        first = ad.compose(
            LEGACY_NOTE,
            self.date,
            section,
            ["flipples"],
            NOW,
            True,
            ad.frontmatter_metrics(metrics(会議=60), self.cats()),
        )
        second = ad.compose(
            first,
            self.date,
            section,
            ["flipples"],
            NOW,
            True,
            ad.frontmatter_metrics(metrics(5.0, 会議=90), self.cats()),
        )
        self.assertEqual(second.count("ac-会議:"), 1)
        self.assertIn("ac-会議: 90\n", second)
        self.assertIn("ac-細切れ度: 5.0\n", second)
        self.assertIn("created: 2026-10-05 13:02:16+09:00\n", second)
        self.assertIn("  - personal\n", second)
        frontmatter = second.split("---\n")[1].splitlines()
        self.assertEqual(frontmatter[0], "created: 2026-10-05 13:02:16+09:00")
        # Guideline order: modified follows the tag list, the numbers follow modified.
        modified = frontmatter.index(f"modified: {NOW}")
        self.assertTrue(frontmatter[modified - 1].startswith("  - "))
        self.assertTrue(frontmatter[modified + 1].startswith("ac-"))

    def cats(self):
        return list(ad.DEFAULT_CATEGORIES)

    def test_process_day_writes_asset(self):
        self.assertEqual(ad.process_day(self.cfg, self.date), "generated")
        asset = self.cfg.vault / "_assets" / "ambient-daily" / "ac-day-2026-10-05.svg"
        self.assertTrue(asset.exists())
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("![[ac-day-2026-10-05.svg]]", text)
        self.assertIn("ac-会議: 132\n", text)

    def test_relink_keeps_embed_and_metrics_line(self):
        ad.process_day(self.cfg, self.date)
        before = [
            line for line in self.path.read_text(encoding="utf-8").splitlines() if "![[" in line or "細切れ度 " in line
        ]
        self.assertEqual(len(before), 2)
        ad.relink_day(self.cfg, self.date, {"Flipples": "Flipples"}, ad.Glossary())
        after = [
            line for line in self.path.read_text(encoding="utf-8").splitlines() if "![[" in line or "細切れ度 " in line
        ]
        self.assertEqual(before, after)
        _, body = ad.split_frontmatter(self.path.read_text(encoding="utf-8"))
        self.assertFalse(ad.is_hand_edited(body))

    def test_hand_edited_note_not_regenerated(self):
        ad.process_day(self.cfg, self.date)
        self.hand_edit("会議: Flipples 定例", "経営: Flipples 定例")
        self.cfg.prompt_file.write_text("{{DATE}}\nchanged\n{{TIMELINE}}\n", encoding="utf-8")
        ad.process_day(self.cfg, self.date)
        self.assertEqual(len(self.fake.calls()), 1)
        self.assertIn("経営: Flipples 定例", self.path.read_text(encoding="utf-8"))
        self.assertIn("edited by hand; left alone (use --force to regenerate)", self.log.getvalue())
        self.assertEqual(ad.process_day(self.cfg, self.date, force=True), "generated")
        self.assertEqual(len(self.fake.calls()), 2)

    def test_refresh_day_follows_hand_edit(self):
        ad.process_day(self.cfg, self.date)
        self.hand_edit("会議: Flipples 定例", "経営: Flipples 定例")
        ad.refresh_day(self.cfg, self.date)
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("ac-経営: 132\n", text)
        self.assertIn("ac-会議: 0\n", text)
        self.assertIn("- 13:04-15:16 経営: Flipples 定例（Wavebox）", text)
        svg = (self.cfg.assets_dir / "ac-day-2026-10-05.svg").read_text(encoding="utf-8")
        self.assertIn(">経営 2.2h<", svg)
        self.assertEqual(ad.refresh_day(self.cfg, self.date), "skipped")

    def test_refresh_day_does_not_mark_as_generated(self):
        ad.process_day(self.cfg, self.date)
        self.hand_edit("会議: Flipples 定例", "経営: Flipples 定例")
        ad.refresh_day(self.cfg, self.date)
        _, body = ad.split_frontmatter(self.path.read_text(encoding="utf-8"))
        self.assertTrue(ad.is_hand_edited(body))

    def test_generated_note_is_not_hand_edited(self):
        ad.process_day(self.cfg, self.date)
        _, body = ad.split_frontmatter(self.path.read_text(encoding="utf-8"))
        self.assertFalse(ad.is_hand_edited(body))
        self.assertFalse(ad.is_hand_edited(["<!-- ambient-daily: in=0123456789abcdef tags=x -->"]))

    def test_main_refreshes_every_note_without_calling_claude(self):
        ad.process_day(self.cfg, self.date)
        self.hand_edit("会議: Flipples 定例", "経営: Flipples 定例")
        self.assertEqual(ad.main([], cfg=self.cfg, today=dt.date(2026, 10, 30)), 0)
        self.assertIn("ac-経営: 132\n", self.path.read_text(encoding="utf-8"))
        self.assertEqual(len(self.fake.calls()), 1)


SUMMARY = {"paragraphs": ["会議が火曜に集中し、**開発**が細切れになった", "金曜に持ち直した"]}


class PeriodTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.root = Path(self.tmp.name)
        self.cfg = make_config(self.root)
        self.fake = FakeClaude(self.root, SUMMARY)
        self.cfg.claude = str(self.fake.path)
        self.cfg.prompt_file.write_text("day", encoding="utf-8")
        for name in ("week-prompt.md", "month-prompt.md"):
            (self.root / name).write_text("{{PERIOD}}\n{{SOURCE}}\n{{METRICS}}\n{{GLOSSARY}}\n", encoding="utf-8")
        (self.cfg.ac_root / "Days").mkdir(parents=True)
        self.cfg.daily_dir.mkdir(parents=True)
        self.week = ad.parse_period("week", "2026-W48")
        self.stderr = contextlib.redirect_stderr(io.StringIO())
        self.log = self.stderr.__enter__()
        self.addCleanup(self.tmp.cleanup)

    def tearDown(self):
        self.stderr.__exit__(None, None, None)

    def fill_week(self, skip: tuple = ()) -> None:
        for offset in range(7):
            date = self.week.start + dt.timedelta(days=offset)
            if offset not in skip:
                write_day_note(self.cfg, date, [f"- 10:00-11:00 会議: 定例{offset}", "- 11:00-13:00 開発: 実装"])

    def week_text(self) -> str:
        return self.cfg.period_path(self.week).read_text(encoding="utf-8")

    def test_due_periods_only_finished_overlapping_window(self):
        due = ad.due_periods(self.cfg, dt.date(2026, 12, 2))
        self.assertEqual([p.name for p in due], ["2026-W48"])
        self.assertEqual((due[0].start, due[0].end), (dt.date(2026, 11, 23), dt.date(2026, 11, 29)))
        self.assertEqual([p.name for p in ad.due_periods(self.cfg, dt.date(2026, 11, 26))], ["2026-W47"])

    def test_month_waits_for_the_week_holding_its_last_day(self):
        # 2026-11-30 is a Monday, so November is summarized once W49 (to 12-06) is done.
        self.assertNotIn("2026-11", [p.name for p in ad.due_periods(self.cfg, dt.date(2026, 12, 6))])
        self.assertEqual([p.name for p in ad.due_periods(self.cfg, dt.date(2026, 12, 7))], ["2026-W49", "2026-11"])
        # 2026-05-31 is a Sunday: the month is due the next morning.
        self.assertIn("2026-05", [p.name for p in ad.due_periods(self.cfg, dt.date(2026, 6, 1))])
        # The run on 12-07 was missed; 12-13 still sees November (its last week ended 12-06).
        self.assertIn("2026-11", [p.name for p in ad.due_periods(self.cfg, dt.date(2026, 12, 13))])

    def test_week_53_spans_years(self):
        week = ad.parse_period("week", "2026-W53")
        self.assertEqual((week.start, week.end), (dt.date(2026, 12, 28), dt.date(2027, 1, 3)))
        # Period notes sit with the days in Daily/<month>/; a week goes to the month
        # holding its Thursday, the same rule that gives an ISO week its year.
        self.assertEqual(self.cfg.period_path(week), self.cfg.daily_dir / "2026-12" / "2026-W53.md")
        self.assertEqual(
            self.cfg.period_path(ad.parse_period("week", "2026-W49")), self.cfg.daily_dir / "2026-12" / "2026-W49.md"
        )
        self.assertEqual(
            self.cfg.period_path(ad.parse_period("week", "2026-W48")), self.cfg.daily_dir / "2026-11" / "2026-W48.md"
        )
        self.assertEqual(
            self.cfg.period_path(ad.parse_period("month", "2026-11")), self.cfg.daily_dir / "2026-11" / "2026-11.md"
        )
        self.assertEqual(ad.period_of("week", dt.date(2027, 1, 2)).name, "2026-W53")

    def test_week_with_missing_day_renders_gaps(self):
        self.fill_week(skip=(2,))
        self.assertEqual(ad.process_period(self.cfg, self.week), "generated")
        self.assertIn("| 11/25（水） | — | — | — | — | — | — | — | — | — |", self.week_text())

    def test_period_skipped_when_inputs_unchanged(self):
        self.fill_week()
        self.assertEqual(ad.process_period(self.cfg, self.week), "generated")
        self.assertEqual(ad.process_period(self.cfg, self.week), "skipped")
        self.assertEqual(len(self.fake.calls()), 1)

    def test_period_without_any_day_is_skipped(self):
        self.assertEqual(ad.process_period(self.cfg, self.week), "skipped")
        self.assertEqual(self.fake.calls(), [])

    def test_period_section_layout(self):
        self.fill_week()
        ad.process_period(self.cfg, self.week)
        text = self.week_text()
        self.assertIn("\n# 2026-W48\n", text)
        self.assertIn("## 要約\n\n会議が火曜に集中し、開発が細切れになった\n\n金曜に持ち直した\n", text)
        self.assertIn("## 時間の使い方\n\n![[ac-week-2026-W48.svg]]\n", text)
        self.assertIn("| 日付 | 会議 | 開発 | 経営 | 連絡 | 執筆 | 調査 | 制作 | 私用 | 細切れ度 |", text)
        self.assertIn("| 11/23（月） | 1.0h | 2.0h | 0.0h |", text)
        self.assertIn("## Daily Notes\n\n- [[2026-11-23]]\n", text)
        self.assertIn("  - weekly\n  - ambient-context\n", text)
        self.assertTrue((self.cfg.assets_dir / "ac-week-2026-W48.svg").exists())
        month = ad.parse_period("month", "2026-11")
        self.assertEqual(ad.process_period(self.cfg, month), "generated")
        mtext = self.cfg.period_path(month).read_text(encoding="utf-8")
        self.assertIn("![[ac-month-2026-11.svg]]", mtext)
        self.assertIn("## Weekly Notes\n\n- [[2026-W44]]\n- [[2026-W45]]\n", mtext)
        self.assertIn("- [[2026-W48]]\n", mtext)
        self.assertIn("2026-W48\n会議が火曜に集中し", self.fake.calls()[-1]["stdin"])

    def test_summary_is_one_sentence_per_line(self):
        self.assertEqual(
            ad.split_sentences("火曜に会議が続いた。金曜は（理由は不明。）休んだ。土曜は「済。」と書いた。残り"),
            ["火曜に会議が続いた。", "金曜は（理由は不明。）休んだ。", "土曜は「済。」と書いた。", "残り"],
        )
        section = ad.render_period_section("0" * 16, ["A した。B した。", "C した。"], [])
        self.assertIn("## 要約\n\nA した。\nB した。\n\nC した。\n", "\n".join(section))

    def test_week_columns_add_unlisted_category(self):
        self.fill_week()
        write_day_note(self.cfg, self.week.start, ["- 10:00-11:00 事務: 書類"])
        ad.process_period(self.cfg, self.week)
        self.assertIn("| 私用 | 事務 | 細切れ度 |", self.week_text())

    def test_main_week_and_month_flags(self):
        self.fill_week()
        self.assertEqual(ad.main(["--week", "2026-W48"], cfg=self.cfg, today=dt.date(2027, 1, 1)), 0)
        self.assertTrue(self.cfg.period_path(self.week).exists())
        self.assertEqual(len(self.fake.calls()), 1)
        self.assertEqual(ad.main(["--month", "2026-11"], cfg=self.cfg, today=dt.date(2027, 1, 1)), 0)
        self.assertTrue((self.cfg.daily_dir / "2026-11" / "2026-11.md").exists())
        self.assertEqual(len(self.fake.calls()), 2)
        self.assertFalse((self.cfg.daily_dir / "2026-11" / "2026-W47.md").exists())
        self.assertEqual([p.name for p in ad.period_notes(self.cfg)], ["2026-W48", "2026-11"])

    def test_old_period_charts_follow_hand_edit(self):
        self.fill_week()
        ad.process_period(self.cfg, self.week)
        summary = self.week_text().split("## 時間の使い方")[0]
        note = self.cfg.note_path(self.week.start)
        note.write_text(note.read_text(encoding="utf-8").replace("会議: 定例0", "経営: 定例0"), encoding="utf-8")
        self.assertEqual(ad.main([], cfg=self.cfg, today=dt.date(2027, 3, 1)), 0)
        text = self.week_text()
        self.assertIn("| 11/23（月） | 0.0h | 2.0h | 1.0h |", text)
        self.assertEqual(text.split("## 時間の使い方")[0].split("---\n", 2)[2], summary.split("---\n", 2)[2])
        self.assertIn(">経営<", (self.cfg.assets_dir / "ac-week-2026-W48.svg").read_text(encoding="utf-8"))
        self.assertEqual(len(self.fake.calls()), 1)

    def test_hand_edited_period_note_not_regenerated(self):
        self.fill_week()
        ad.process_period(self.cfg, self.week)
        path = self.cfg.period_path(self.week)
        path.write_text(self.week_text().replace("金曜に持ち直した", "金曜は休んだ"), encoding="utf-8")
        note = self.cfg.note_path(self.week.start)
        note.write_text(note.read_text(encoding="utf-8").replace("x 13:04-15:16", "y 13:04-15:16"), encoding="utf-8")
        ad.process_period(self.cfg, self.week)
        self.assertIn("金曜は休んだ", self.week_text())
        self.assertEqual(len(self.fake.calls()), 1)
        self.assertIn("edited by hand; left alone (use --force to regenerate)", self.log.getvalue())
        self.assertEqual(ad.process_period(self.cfg, self.week, force=True), "generated")
        self.assertNotIn("金曜は休んだ", self.week_text())


GLOSSARY_MD = """# glossary

## Guidance

- 敬称は「さん」。

## Replace

- `サーバ` → `サーバー`
- `モニタ` → `モニター`
- `sforzando` → `Sforzando`
- `Mtg` → `打ち合わせ`

## Tag synonyms

- `claude-ai` → `claude`

## Redundant tags

- `git` with `github`

## No link

- `List`
"""

NAMES = {
    "Flipples": "Flipples",
    "思い出レンジ": "思い出レンジ",
    "memory-oven": "思い出レンジ",
    "AgentDeck": "AgentDeck",
    "List": "List",
    "2025": "2025",
}

SOURCE = """## 10:00–10:05 · Vivaldi · Issue #675 · puritysb/AgentDeck
url: https://github.com/sforzando/flipples-jp/pull/1082
## 10:05–10:06 · Wavebox · Re: [sforzando/flipples-jp] fix: 503 (Issue #965)
"""


class LinkAndWordingTest(unittest.TestCase):
    def setUp(self):
        self.glossary = ad.parse_glossary(GLOSSARY_MD)
        self.polish = ad.make_polish(NAMES, self.glossary, SOURCE)

    def polished(self, text: str) -> str:
        return ad.polish_text(ad.clean_text(text), self.polish)

    def test_parse_glossary(self):
        self.assertIn(("サーバ", "サーバー"), self.glossary.replace)
        self.assertEqual(self.glossary.tag_synonyms, {"claude-ai": "claude"})
        self.assertEqual(self.glossary.redundant_tags, [("git", "github")])
        self.assertEqual(self.glossary.no_link, {"List"})
        self.assertIn("敬称", self.glossary.text)

    def test_glossary_line_that_does_not_parse_is_logged(self):
        text = "## Guidance\n\n- 敬称は「さん」\n\n## Replace\n\n- `サーバ` -> `サーバー`\n\n## Redundant tags\n\n- `git` → `github`\n"
        with contextlib.redirect_stderr(io.StringIO()) as err:
            glossary = ad.parse_glossary(text)
        self.assertEqual(glossary.replace, [])
        self.assertEqual(glossary.redundant_tags, [])
        logged = err.getvalue()
        self.assertIn("- `サーバ` -> `サーバー`", logged)
        self.assertIn("- `git` → `github`", logged)
        # Guidance is prose for the prompt, never parsed
        self.assertNotIn("敬称", logged)

    def test_shipped_config_files_parse_without_warnings(self):
        config = ROOT / "private_dot_config/ambient-daily"
        with contextlib.redirect_stderr(io.StringIO()) as err:
            ad.read_categories_text((config / "categories.md").read_text(encoding="utf-8"))
            ad.parse_glossary((config / "glossary.md").read_text(encoding="utf-8"))
        self.assertEqual(err.getvalue(), "")

    def test_vocabulary_maps_aliases_and_drops_shared_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            for rel, text in {
                "Hacking Papa/思い出レンジ.md": "---\naliases:\n  - memory-oven\n---\n",
                "AOTAKE/2024/選考会.md": "x",
                "AOTAKE/2025/選考会.md": "x",
                "Daily/2026-10/2026-10-01.md": "x",
            }.items():
                (vault / rel).parent.mkdir(parents=True, exist_ok=True)
                (vault / rel).write_text(text, encoding="utf-8")
            _, titles, names = ad.vault_vocabulary(vault)
        self.assertEqual(names, {"思い出レンジ": "思い出レンジ", "memory-oven": "思い出レンジ"})
        self.assertEqual(titles, ["思い出レンジ", "選考会"])

    def test_prompt_lists_aliases_and_glossary(self):
        prompt = ad.build_prompt(
            "{{NOTES}}|{{GLOSSARY}}", dt.date(2026, 10, 5), [], "", Counter(), ["思い出レンジ"], NAMES, "G"
        )
        self.assertEqual(prompt, "思い出レンジ (aliases: memory-oven)|G")

    def test_input_hash_follows_glossary(self):
        self.assertNotEqual(ad.input_hash("t", [], "kb", "a"), ad.input_hash("t", [], "kb", "b"))

    def test_existing_wikilinks_are_resolved_or_unwrapped(self):
        self.assertEqual(self.polished("[[memory-oven]]の設計"), "[[思い出レンジ|memory-oven]]の設計")
        self.assertEqual(self.polished("[[Dropbox]]のプラン"), "Dropboxのプラン")
        self.assertEqual(self.polished("[[Flipples|フリップルズ]]"), "[[Flipples|フリップルズ]]")
        self.assertEqual(self.polished("[[2026-10-23]]に注文"), "[[2026-10-23]]に注文")

    def test_mentions_are_linked_as_whole_words(self):
        self.assertEqual(self.polished("Flipplesの定例"), "[[Flipples]]の定例")
        self.assertEqual(self.polished("思い出レンジとmemory-oven"), "[[思い出レンジ]]と[[思い出レンジ|memory-oven]]")
        self.assertEqual(self.polished("flipples-jpとFlipples-jp"), "flipples-jpとFlipples-jp")
        self.assertEqual(self.polished("[[Flipples]]とFlipples"), "[[Flipples]]と[[Flipples]]")
        self.assertEqual(self.polished("Listと2025年"), "Listと2025年")
        self.assertEqual(self.polished("見た https://e.com/Flipples"), "見た <https://e.com/Flipples>")

    def test_github_references_are_linked_when_the_repo_is_known(self):
        self.assertEqual(
            self.polished("PR#1082をマージ"), "[PR #1082](https://github.com/sforzando/flipples-jp/pull/1082)をマージ"
        )
        self.assertEqual(
            self.polished("issue \\#965が再発"),
            "[Issue #965](https://github.com/sforzando/flipples-jp/issues/965)が再発",
        )
        self.assertEqual(
            self.polished("Issue #675・#999"), "[Issue #675](https://github.com/puritysb/AgentDeck/issues/675)・#999"
        )
        self.assertEqual(
            self.polished("Issue puritysb/AgentDeck#544"),
            "[Issue #544](https://github.com/puritysb/AgentDeck/issues/544)",
        )
        self.assertEqual(self.polished("PR invented/repo#7を確認"), "PR \\#7を確認")
        self.assertEqual(self.polished("PR invented/repo#7 を確認"), "PR #7 を確認")
        self.assertEqual(self.polished("approve #8"), "approve #8")
        self.assertEqual(self.polished("#tag"), "\\#tag")

    def test_ambiguous_issue_numbers_stay_plain(self):
        polish = ad.make_polish({}, ad.Glossary(), SOURCE + "github.com/other/repo/issues/1082\n")
        self.assertEqual(ad.polish_text("PR #1082", polish), "PR #1082")

    def test_glossary_replaces_whole_words_only(self):
        self.assertEqual(self.polished("MCPサーバ接続とサーバー"), "MCPサーバー接続とサーバー")
        self.assertEqual(self.polished("LGモニタとモニタリング"), "LGモニターとモニタリング")
        self.assertEqual(self.polished("sforzando社とsforzando/flipples-jp"), "Sforzando社とsforzando/flipples-jp")
        self.assertEqual(self.polished("緊急Mtg"), "緊急打ち合わせ")

    def test_tags_follow_synonyms_and_redundancy(self):
        tags = ad.normalize_tags(["claude-ai", "git", "github", "claude"], Counter(), self.glossary)
        self.assertEqual(tags, ["claude", "github"])

    def test_normalize_polishes_every_text_but_not_apps(self):
        raw = dict(
            PAYLOAD,
            time_use=[{"range": "13:04-15:16", "category": "会議", "label": "Flipples Mtg", "apps": ["Flipples"]}],
        )
        note = ad.normalize(raw, ad.parse_timeline(APPS_MD), Counter(), self.polish)
        self.assertEqual(note.time_use, [("13:04-15:16", "会議", "[[Flipples]] 打ち合わせ", ["Flipples"])])
        self.assertEqual(note.narrative, [("午後は[[Flipples]]の定例で日程を詰めた", "13:04-15:16")])


class RelinkTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.root = Path(self.tmp.name)
        self.cfg = make_config(self.root)
        self.cfg.daily_dir.mkdir(parents=True)
        self.date = dt.date(2026, 10, 1)
        raw = dict(
            PAYLOAD,
            time_use=[{"range": "13:04-15:16", "category": "会議", "label": "Flipples 定例", "apps": ["Flipples"]}],
            open=[{"text": "[[Dropbox]]のプラン検討", "range": "15:20-15:25"}],
        )
        # Written without links, as a note made before the vault note existed.
        note = ad.normalize(raw, ad.parse_timeline(APPS_MD), Counter())
        ad.write_note(self.cfg, self.date, ad.render_section(note, "0123456789abcdef"), note.tags)
        self.path = self.cfg.note_path(self.date)
        self.stderr = contextlib.redirect_stderr(io.StringIO())
        self.stderr.__enter__()

    def tearDown(self):
        self.stderr.__exit__(None, None, None)
        self.tmp.cleanup()

    def test_relink_links_text_but_not_apps_and_keeps_the_hash(self):
        before = self.path.read_text(encoding="utf-8")
        self.assertEqual(ad.relink_day(self.cfg, self.date, {"Flipples": "Flipples"}, ad.Glossary()), "generated")
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("午後は[[Flipples]]の定例で日程を詰めた 13:04-15:16", text)
        self.assertIn("- 13:04-15:16 会議: [[Flipples]] 定例（Flipples）", text)
        self.assertIn("- [ ] Dropboxのプラン検討 15:20-15:25", text)
        self.assertRegex(text, r"<!-- ambient-daily: in=0123456789abcdef out=[0-9a-f]{16} tags=flipples,video -->")
        self.assertEqual(before.count("\n"), text.count("\n"))

    def test_relink_is_idempotent(self):
        names = {"Flipples": "Flipples"}
        ad.relink_day(self.cfg, self.date, names, ad.Glossary())
        after = self.path.read_text(encoding="utf-8")
        self.assertEqual(ad.relink_day(self.cfg, self.date, names, ad.Glossary()), "skipped")
        self.assertEqual(self.path.read_text(encoding="utf-8"), after)

    def test_main_relinks_every_note_without_calling_claude(self):
        (self.cfg.ac_root / "Days").mkdir(parents=True)
        (self.cfg.vault / "Hacking Papa").mkdir(parents=True)
        (self.cfg.vault / "Hacking Papa" / "Flipples.md").write_text("x", encoding="utf-8")
        self.assertEqual(ad.main(["--relink"], cfg=self.cfg, today=dt.date(2026, 10, 7)), 0)
        self.assertIn("[[Flipples]]の定例", self.path.read_text(encoding="utf-8"))


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.root = Path(self.tmp.name)
        self.cfg = make_config(self.root)
        self.fake = FakeClaude(self.root)
        self.cfg.claude = str(self.fake.path)
        self.cfg.prompt_file.write_text("{{DATE}}\n{{TIMELINE}}\n{{KB}}\n{{TAGS}}\n{{NOTES}}\n", encoding="utf-8")
        self.cfg.daily_dir.mkdir(parents=True)
        self.today = dt.date(2026, 10, 7)
        for day in ("2026-09-29", "2026-10-05", "2026-10-07"):
            apps = self.cfg.ac_root / "Days" / day / "apps.md"
            apps.parent.mkdir(parents=True)
            apps.write_text(APPS_MD, encoding="utf-8")
        write_kb(self.cfg.ac_root / "KB" / "2026-10-05")
        self.stderr = contextlib.redirect_stderr(io.StringIO())
        self.log = self.stderr.__enter__()

    def tearDown(self):
        self.stderr.__exit__(None, None, None)
        self.tmp.cleanup()

    def test_target_dates_skip_today_and_the_old(self):
        self.assertEqual(ad.target_dates(self.cfg, self.today), [dt.date(2026, 10, 5)])

    def test_generates_once_then_skips_without_calling_claude(self):
        date = dt.date(2026, 10, 5)
        self.assertEqual(ad.process_day(self.cfg, date), "generated")
        self.assertEqual(ad.process_day(self.cfg, date), "skipped")
        self.assertEqual(len(self.fake.calls()), 1)
        self.assertEqual(ad.process_day(self.cfg, date, force=True), "skipped")
        self.assertEqual(len(self.fake.calls()), 2)

    def test_prompt_carries_kb_and_vault_vocabulary(self):
        (self.cfg.vault / "Hacking Papa").mkdir(parents=True)
        (self.cfg.vault / "Hacking Papa" / "Flipples.md").write_text("---\ntags: [magic]\n---\n", encoding="utf-8")
        ad.process_day(self.cfg, dt.date(2026, 10, 5))
        stdin = self.fake.calls()[0]["stdin"]
        self.assertIn("第2弾の日程を確定 13:04-15:16", stdin)
        self.assertIn("magic (1)", stdin)
        self.assertIn("Flipples", stdin)

    def test_missing_kb_leaves_the_note_alone(self):
        date = dt.date(2026, 9, 30)
        apps = self.cfg.ac_root / "Days" / "2026-09-30" / "apps.md"
        apps.parent.mkdir(parents=True)
        apps.write_text(APPS_MD, encoding="utf-8")
        self.assertEqual(ad.process_day(self.cfg, date), "failed")
        self.assertFalse(self.cfg.note_path(date).exists())
        self.assertEqual(self.fake.calls(), [])

    def test_claude_failure_leaves_the_note_alone(self):
        os.environ["FAKE_CLAUDE_MODE"] = "error"
        self.assertEqual(ad.process_day(self.cfg, dt.date(2026, 10, 5)), "failed")
        self.assertFalse(self.cfg.note_path(dt.date(2026, 10, 5)).exists())

    def test_main_logs_summary_and_returns_failure_code(self):
        self.assertEqual(ad.main([], cfg=self.cfg, today=self.today), 0)
        self.assertIn("checked 1 days, generated 1, skipped 0, failed 0", self.log.getvalue())
        os.environ["FAKE_CLAUDE_MODE"] = "error"
        self.assertEqual(ad.main(["--date", "2026-10-05", "--force"], cfg=self.cfg, today=self.today), 1)

    def test_main_exits_quietly_when_another_run_holds_the_lock(self):
        with open(self.cfg.lock_file, "w") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(ad.main([], cfg=self.cfg, today=self.today), 0)
        self.assertIn("another run is in progress", self.log.getvalue())
        self.assertEqual(self.fake.calls(), [])


class ReviewFixesTest(unittest.TestCase):
    """Regressions found by the final review."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.root = Path(self.tmp.name)
        self.cfg = make_config(self.root)
        self.cfg.daily_dir.mkdir(parents=True)
        self.stderr = contextlib.redirect_stderr(io.StringIO())
        self.log = self.stderr.__enter__()
        self.addCleanup(self.tmp.cleanup)

    def tearDown(self):
        self.stderr.__exit__(None, None, None)

    def test_unexpected_error_in_one_day_is_counted_not_fatal(self):
        apps = self.cfg.ac_root / "Days" / "2026-10-05" / "apps.md"
        apps.parent.mkdir(parents=True)
        apps.write_text(APPS_MD, encoding="utf-8")
        write_kb(self.cfg.ac_root / "KB" / "2026-10-05")
        # No prompt file: process_day hits FileNotFoundError.
        self.assertEqual(ad.main([], cfg=self.cfg, today=dt.date(2026, 10, 7)), 1)
        self.assertIn("checked 1 days, generated 0, skipped 0, failed 1", self.log.getvalue())

    def test_clean_text_cannot_break_note_structure(self):
        self.assertEqual(ad.clean_text("# 見出し"), "\\# 見出し")
        self.assertEqual(ad.clean_text("> 引用"), "&gt; 引用")
        self.assertEqual(ad.clean_text("- 箇条"), "\\- 箇条")
        self.assertEqual(ad.clean_text("a<br>b <https://e.org>"), "a&lt;br&gt;b <https://e.org>")

    def test_unreadable_frontmatter_is_left_alone(self):
        broken = "---\ntitle: x\n--- \n\n# 2026-10-01\n"
        section = ad.render_section(ad.normalize(PAYLOAD, ad.parse_timeline(APPS_MD), Counter()), "0" * 16)
        with self.assertRaises(ad.MarkerError):
            ad.compose(broken, dt.date(2026, 10, 1), section, [], NOW, touch=True)

    def test_rejected_kb_is_rebuilt_with_force(self):
        apps = self.cfg.ac_root / "Days" / "2026-10-05" / "apps.md"
        apps.parent.mkdir(parents=True)
        apps.write_text(APPS_MD, encoding="utf-8")
        write_kb(self.cfg.ac_root / "KB" / "2026-10-05", apps='rejected: issues.md: "x"')
        fake = serve_fake_ac(self, self.cfg.socket, ac_reply([]))
        ad.ensure_kb(self.cfg, dt.date(2026, 10, 5), sleep=lambda _: None)
        self.assertTrue(fake.requests[0]["force"])

    def test_dry_run_does_not_claim_it_wrote(self):
        apps = self.cfg.ac_root / "Days" / "2026-10-05" / "apps.md"
        apps.parent.mkdir(parents=True)
        apps.write_text(APPS_MD, encoding="utf-8")
        write_kb(self.cfg.ac_root / "KB" / "2026-10-05")
        self.cfg.prompt_file.write_text("{{TIMELINE}}", encoding="utf-8")
        self.cfg.claude = str(FakeClaude(self.root).path)
        with contextlib.redirect_stdout(io.StringIO()):
            ad.process_day(self.cfg, dt.date(2026, 10, 5), dry_run=True)
        self.assertNotIn("wrote", self.log.getvalue())
        self.assertIn("would write", self.log.getvalue())

    def test_bare_email_is_wrapped(self):
        # A kana or kanji right before the address is a word character to \\w.
        self.assertEqual(ad.clean_text("宛先natsuki@example.co.jpに送った"), "宛先<natsuki@example.co.jp>に送った")
        self.assertEqual(ad.clean_text("連絡先 a.b@example.co.jp へ"), "連絡先 <a.b@example.co.jp> へ")
        self.assertEqual(ad.clean_text("<a@example.com>"), "<a@example.com>")
        self.assertEqual(ad.clean_text("https://e.com/u@x.com"), "<https://e.com/u@x.com>")

    def test_time_range_replaces_the_closing_period(self):
        raw = dict(PAYLOAD, narrative=[{"text": "定例で日程を詰めた。", "range": "13:04-15:16"}])
        note = ad.normalize(raw, ad.parse_timeline(APPS_MD), Counter())
        lines = ad.render_section(note, "0" * 16)
        self.assertIn("定例で日程を詰めた 13:04-15:16", lines)

    def test_missing_kb_is_requested_without_force(self):
        apps = self.cfg.ac_root / "Days" / "2026-10-05" / "apps.md"
        apps.parent.mkdir(parents=True)
        apps.write_text(APPS_MD, encoding="utf-8")
        fake = serve_fake_ac(self, self.cfg.socket, ac_reply([]))
        ad.ensure_kb(self.cfg, dt.date(2026, 10, 5), sleep=lambda _: None)
        self.assertFalse(fake.requests[0]["force"])


class PromptFileTest(unittest.TestCase):
    def test_prompt_has_every_placeholder(self):
        text = (ROOT / "private_dot_config/ambient-daily/note-prompt.md").read_text(encoding="utf-8")
        for placeholder in ("{{DATE}}", "{{TIMELINE}}", "{{KB}}", "{{TAGS}}", "{{NOTES}}", "{{CATEGORIES}}"):
            self.assertIn(placeholder, text)

    def test_period_prompts_have_every_placeholder(self):
        for name in ("week-prompt.md", "month-prompt.md"):
            text = (ROOT / "private_dot_config/ambient-daily" / name).read_text(encoding="utf-8")
            for placeholder in ("{{PERIOD}}", "{{SOURCE}}", "{{METRICS}}", "{{GLOSSARY}}"):
                self.assertIn(placeholder, text, name)


if __name__ == "__main__":
    unittest.main()
