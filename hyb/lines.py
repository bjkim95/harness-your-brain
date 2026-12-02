"""Recognise the human's prefix lines (p: o: m: u: s:) at the top of a prompt."""

import json
import os
import re

KEYS = ("predict", "otherwise", "understanding", "unchecked", "skip")  # record lines: the human's judgement
SHORTCUTS = {"p": "predict", "o": "otherwise", "m": "understanding", "u": "unchecked", "s": "skip"}
PROCEDURES = ("challenge",)  # procedure lines: call a step, are not stored as judgement
PROCEDURE_SHORTCUTS = {"c": "challenge"}
LANGS = ("en", "ko", "zh", "ja")


def env_lang():
    """Before `hyb init` there is no configured language: take it from the locale (LANG=ko_KR.UTF-8 -> ko)."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        code = (os.environ.get(var) or "")[:2].lower()
        if code:
            return code if code in LANGS else "en"
    return "en"
MAX_SCAN_LINES = 8  # only the top of the prompt is read

_LOCALE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locales")
_cache = {}

# A prompt that starts with a tag such as <cross-session-message ...> was wrapped by
# the agent host, i.e. it came from another session or agent, not from the keyboard.
_WRAPPED = re.compile(r"^<[A-Za-z][\w-]*[\s>/]")
_DELEGATION_MARK = "[hyb unit"
_UNIT_REF = re.compile(r"^#([0-9A-Za-z-]+)\s*")


def locale(lang):
    """Return a locale dict; unknown languages fall back to English."""
    lang = lang if lang in LANGS else "en"
    if lang not in _cache:
        with open(os.path.join(_LOCALE_DIR, lang + ".json"), encoding="utf-8") as fh:
            _cache[lang] = json.load(fh)
    return _cache[lang]


def _norm(text):
    return re.sub(r"\s+", "", text).casefold()


_PREFIX_SHAPE = re.compile(r"^\s*[^:：\s][^:：\n]{0,23}[:：]")


def looks_like_prefix(prompt):
    """Cheap check before any locale file is read: does the top look like `x:` lines at all?"""
    for line in (prompt or "").splitlines()[:MAX_SCAN_LINES]:
        if line.strip():
            return bool(_PREFIX_SHAPE.match(line))
    return False


_TABLE = None


def _alias_table():
    global _TABLE
    if _TABLE is not None:
        return _TABLE
    table = {}
    for lang in LANGS:
        loc = locale(lang)
        for group in ("prefixes", "procedures"):
            for key, aliases in loc.get(group, {}).items():
                for alias in aliases:
                    table[_norm(alias)] = (key, lang)
    _TABLE = table
    return table


def parse_line(line, short_aliases=True):
    """Return (key, lang, body, unit_ref) for a prefix line, else None.

    lang is None when the line used a language-neutral shortcut such as `p:`.
    """
    stripped = line.strip()
    bullet = re.match(r"^[-*•+]\s+(?=\S)", stripped)  # "- p: …" from a habit of writing lists
    if bullet:
        stripped = stripped[bullet.end():]
    m = re.match(r"^([^:：]{1,24})[:：](.*)$", stripped)
    if not m:
        return None
    head, body = _norm(m.group(1)), m.group(2).strip()
    if short_aliases and (head in SHORTCUTS or head in PROCEDURE_SHORTCUTS):
        key, lang = SHORTCUTS.get(head) or PROCEDURE_SHORTCUTS[head], None
    else:
        hit = _alias_table().get(head)
        if hit is None:
            return None
        key, lang = hit
    unit_ref = None
    ref = _UNIT_REF.match(body)
    if ref:
        unit_ref, body = ref.group(1), body[ref.end():].strip()
    return key, lang, body, unit_ref


def parse_prompt(prompt, short_aliases=True, with_joined=False):
    """Split a prompt into its leading prefix lines and the rest (the request).

    Prefix lines must come first, one after another (blank lines allowed).
    An indented line right under a prefix line continues it (a long p: wrapped by hand).
    The first other line ends the block, so a `p: 0.5` further down is ignored.
    With with_joined, also return how many continuation lines were joined.
    """
    found, request, joined = [], [], 0
    lines = (prompt or "").splitlines()
    in_block, after_line = True, False
    for i, line in enumerate(lines):
        if in_block and i < MAX_SCAN_LINES:
            if not line.strip():
                after_line = False
                continue
            parsed = parse_line(line, short_aliases)
            if parsed:
                found.append(parsed)
                after_line = True
                continue
            if after_line and line[:1] in (" ", "\t"):
                key, lang, body, ref = found[-1]
                found[-1] = (key, lang, (body + " " + line.strip()).strip(), ref)
                joined += 1
                continue
            in_block = False
        request.append(line)
    if with_joined:
        return found, "\n".join(request).strip(), joined
    return found, "\n".join(request).strip()


def is_relayed(prompt):
    """True when the prompt was put there by another session or agent."""
    head = (prompt or "").lstrip()
    return bool(_WRAPPED.match(head)) or head.startswith(_DELEGATION_MARK)
