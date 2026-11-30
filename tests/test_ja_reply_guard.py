"""Tests for private_dot_claude/hooks/executable_ja-reply-guard.py.

The hook is driven entirely by the JSON Claude Code writes to stdin, so every
test runs it as a subprocess with a crafted payload and an isolated state
directory, then asserts on what it printed and which marker files it left.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "private_dot_claude" / "hooks" / "executable_ja-reply-guard.py"

ENGLISH_REPLY = (
    "I checked the settings file and the hook is registered correctly. "
    "The next step is to run the tests and confirm that nothing regressed."
)
JAPANESE_REPLY = (
    "設定ファイルを確認したところ、hook は正しく登録されていました。"
    "次はテストを実行して、既存の動作が壊れていないかを確かめます。"
)


class JaReplyGuardTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.state_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_hook(self, payload, entrypoint: str = "cli"):
        env = dict(os.environ)
        env["JA_REPLY_GUARD_STATE_DIR"] = str(self.state_dir)
        env["CLAUDE_CODE_ENTRYPOINT"] = entrypoint
        stdin = payload if isinstance(payload, str) else json.dumps(payload)
        proc = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=stdin,
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout) if proc.stdout.strip() else None

    def stop(self, message: str, active: bool = False, **extra):
        payload = {
            "session_id": "s1",
            "hook_event_name": "Stop",
            "stop_hook_active": active,
            "last_assistant_message": message,
        }
        payload.update(extra)
        return self.run_hook(payload)

    def prompt(self, text: str):
        return self.run_hook({"session_id": "s1", "hook_event_name": "UserPromptSubmit", "prompt": text})

    def marker(self) -> Path:
        return self.state_dir / "s1.stop-marker"

    # --- reminder injection -------------------------------------------------

    def test_post_tool_use_injects_japanese_reminder(self):
        out = self.run_hook({"session_id": "s1", "hook_event_name": "PostToolUse"})
        spec = out["hookSpecificOutput"]
        self.assertEqual(spec["hookEventName"], "PostToolUse")
        self.assertIn("日本語", spec["additionalContext"])

    def test_post_tool_use_failure_echoes_its_event_name(self):
        out = self.run_hook({"session_id": "s1", "hook_event_name": "PostToolUseFailure"})
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PostToolUseFailure")

    def test_subagent_tool_calls_get_no_reminder(self):
        out = self.run_hook({"session_id": "s1", "hook_event_name": "PostToolUse", "agent_id": "a1"})
        self.assertIsNone(out)

    def test_japanese_prompt_injects_reminder(self):
        out = self.prompt("この設定を見直して")
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")

    # --- user writing in English opts out ----------------------------------

    def test_english_prompt_disables_reminder_and_stop_check(self):
        self.assertIsNone(self.prompt("Please explain how this hook works in detail"))
        self.assertIsNone(self.run_hook({"session_id": "s1", "hook_event_name": "PostToolUse"}))
        self.assertIsNone(self.stop(ENGLISH_REPLY))

    def test_short_latin_prompt_keeps_previous_language(self):
        self.prompt("Please explain how this hook works in detail")
        self.prompt("ok")
        self.assertIsNone(self.stop(ENGLISH_REPLY))
        self.prompt("日本語でお願い")
        self.prompt("yes")
        self.assertIsNotNone(self.stop(ENGLISH_REPLY))

    # --- Stop detection -----------------------------------------------------

    def test_english_reply_is_sent_back_once(self):
        out = self.stop(ENGLISH_REPLY)
        spec = out["hookSpecificOutput"]
        self.assertEqual(spec["hookEventName"], "Stop")
        self.assertIn("日本語で書き直して", spec["additionalContext"])
        self.assertTrue(self.marker().exists())

    def test_continuation_after_own_feedback_passes(self):
        self.stop(ENGLISH_REPLY)
        self.assertIsNone(self.stop(ENGLISH_REPLY, active=True))
        self.assertFalse(self.marker().exists())

    def test_continuation_started_by_another_hook_is_still_checked(self):
        self.assertIsNotNone(self.stop(ENGLISH_REPLY, active=True))

    def test_japanese_reply_passes_and_clears_stale_marker(self):
        self.marker().write_text("")
        self.assertIsNone(self.stop(JAPANESE_REPLY))
        self.assertFalse(self.marker().exists())

    def test_short_english_reply_passes(self):
        self.assertIsNone(self.stop("Done. All tests pass."))

    def test_code_urls_and_paths_do_not_count_as_english(self):
        reply = (
            "修正しました。\n\n```python\n"
            "def handle_request(payload):\n    return process(payload)  # long english code\n"
            "```\n\n"
            "詳細は [公式ドキュメント](https://code.claude.com/docs/en/hooks) と "
            "`private_dot_claude/hooks/executable_ja-reply-guard.py` を参照してください。\n"
            "> The transcript file is written asynchronously and may lag behind.\n"
        )
        self.assertIsNone(self.stop(reply))

    def test_japanese_reply_full_of_identifiers_passes(self):
        reply = (
            "`last_assistant_message` を読み、stop_hook_active が true なら marker を確認します。"
            "PostToolUse と PostToolUseFailure では additionalContext を返します。"
            "CLAUDE_CODE_ENTRYPOINT が sdk-cli のときは何もしません。"
        )
        self.assertIsNone(self.stop(reply))

    def test_missing_message_passes(self):
        self.assertIsNone(self.run_hook({"session_id": "s1", "hook_event_name": "Stop"}))

    # --- scope and fail-open ------------------------------------------------

    def test_headless_runs_are_left_alone(self):
        payload = {
            "session_id": "s1",
            "hook_event_name": "Stop",
            "stop_hook_active": False,
            "last_assistant_message": ENGLISH_REPLY,
        }
        self.assertIsNone(self.run_hook(payload, entrypoint="sdk-cli"))
        self.assertIsNone(self.run_hook({"session_id": "s1", "hook_event_name": "PostToolUse"}, entrypoint="sdk-cli"))

    def test_invalid_input_fails_open(self):
        self.assertIsNone(self.run_hook("not json"))

    def test_unsafe_session_id_does_not_escape_state_dir(self):
        out = self.run_hook(
            {
                "session_id": "../escape",
                "hook_event_name": "Stop",
                "stop_hook_active": False,
                "last_assistant_message": ENGLISH_REPLY,
            }
        )
        self.assertIsNotNone(out)
        self.assertFalse((self.state_dir.parent / "escape.stop-marker").exists())


if __name__ == "__main__":
    unittest.main()
