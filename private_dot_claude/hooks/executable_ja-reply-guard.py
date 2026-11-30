#!/usr/bin/python3
"""Keep Claude Code replying in Japanese.

Neither the `language` setting nor CLAUDE.md survives long tool chains: the
model drifts into English right after reading English tool output
(anthropics/claude-code#96326). This hook works on two layers:

- Prevention: UserPromptSubmit / PostToolUse / PostToolUseFailure re-inject a
  short reminder next to the tool result, where the drift starts. A reminder
  only in the system prompt is too far from the point of generation.
- Safety net: Stop inspects `last_assistant_message` and, when it is mostly
  English, asks for a Japanese rewrite once via `additionalContext` (non-error
  feedback, so no "hook error" notice in the UI).

Runs under the system python (3.9) on purpose: a stale Homebrew python makes
the hook fail silently, which is exactly the failure mode we cannot notice.
Every error path exits 0 with no output so a bug never blocks a session.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

REMINDER = (
    "ユーザーへの文章（作業中の一言・質問・最終報告）は日本語で書く。"
    "ツール出力や資料が英語でも同じ。コード・識別子・コマンド・引用は原文のまま。"
)
REWRITE_REQUEST = (
    "直前の回答が英語で書かれていました。同じ内容を日本語で書き直してください"
    "（コード・識別子・コマンド・引用は原文のまま）。新しいツール作業は始めないこと。"
    "ユーザーが英語での回答を明示的に求めていた場合は書き直さず、その旨を日本語で一行だけ述べてください。"
)

# Thresholds come from thinceller/dotfiles#110, calibrated on 339 real replies:
# English replies scored <= 0.07 and Japanese ones >= 0.28 even with tables.
MIN_LATIN = 40
MAX_JA_RATIO = 0.15
# A prompt needs this many Latin words before we treat the user as writing in
# English; "ok" or "yes" says nothing about the conversation language.
MIN_ENGLISH_PROMPT_WORDS = 4

JA_CHARS = re.compile(r"[぀-ヿ㐀-䶿一-鿿ｦ-ﾟ]")
LATIN_CHARS = re.compile(r"[A-Za-z]")
LATIN_WORDS = re.compile(r"[A-Za-z]{2,}")

# Strip spans that stay in their original language by design, so a Japanese
# reply quoting code, links or logs is not mistaken for an English one.
STRIP_PATTERNS = [
    re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.S | re.M),
    re.compile(r"`[^`\n]*`"),
    re.compile(r"\]\([^)]*\)"),
    re.compile(r"https?://\S+"),
    re.compile(r"\S*/\S+"),
    re.compile(r"^\s*>.*$", re.M),
    re.compile(r"<[^>\n]+>"),
]


def state_dir() -> Path:
    # TMPDIR is per-user on macOS and pruned by the OS, so per-session files
    # never need an explicit cleanup hook.
    override = os.environ.get("JA_REPLY_GUARD_STATE_DIR")
    path = Path(override) if override else Path(tempfile.gettempdir()) / "claude-ja-reply-guard"
    path.mkdir(parents=True, exist_ok=True)
    return path


def session_key(payload: dict) -> str:
    # session_id becomes a file name; never let it walk out of the state dir.
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(payload.get("session_id") or "unknown"))


def wants_japanese(key: str) -> bool:
    try:
        return json.loads((state_dir() / f"{key}.json").read_text()).get("japanese", True)
    except (OSError, ValueError, AttributeError):
        return True


def record_prompt_language(key: str, prompt: str) -> bool:
    if JA_CHARS.search(prompt):
        japanese = True
    elif len(LATIN_WORDS.findall(prompt)) >= MIN_ENGLISH_PROMPT_WORDS:
        # CLAUDE.md says to match the user's language, so an English prompt
        # legitimately gets an English reply.
        japanese = False
    else:
        return wants_japanese(key)
    (state_dir() / f"{key}.json").write_text(json.dumps({"japanese": japanese}))
    return japanese


def looks_english(text: str) -> bool:
    for pattern in STRIP_PATTERNS:
        text = pattern.sub(" ", text)
    latin = len(LATIN_CHARS.findall(text))
    if latin < MIN_LATIN:
        return False
    ja = len(JA_CHARS.findall(text))
    return ja / (ja + latin) < MAX_JA_RATIO


def context(event: str, text: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}, ensure_ascii=False))


def handle_stop(payload: dict, key: str) -> None:
    marker = state_dir() / f"{key}.stop-marker"
    # stop_hook_active is true after ANY Stop hook continued the turn (AgentDeck
    # inbox delivery does too). Only our own marker proves the rewrite already
    # happened; without it an English reply after another hook would slip by.
    if payload.get("stop_hook_active") and marker.exists():
        marker.unlink()
        return
    marker.unlink(missing_ok=True)
    message = payload.get("last_assistant_message")
    if not isinstance(message, str) or not wants_japanese(key) or not looks_english(message):
        return
    marker.write_text("")
    context("Stop", REWRITE_REQUEST)


def main() -> None:
    # `claude -p` callers (commit message generators, ambient-daily) expect the
    # language their own prompt asks for; a rewrite would corrupt their output.
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk"):
        return
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return
    if not isinstance(payload, dict):
        return
    event = payload.get("hook_event_name")
    key = session_key(payload)

    if event == "UserPromptSubmit":
        if record_prompt_language(key, str(payload.get("prompt") or "")):
            context(event, REMINDER)
    elif event in ("PostToolUse", "PostToolUseFailure"):
        # Subagent reports are read by the main agent, not the user, so their
        # language does not matter and the reminder would only cost tokens.
        if not payload.get("agent_id") and wants_japanese(key):
            context(event, REMINDER)
    elif event == "Stop":
        handle_stop(payload, key)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - fail open: never break the session
        pass
    sys.exit(0)
