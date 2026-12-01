"""Shared helpers. All fixtures are synthetic: no real prompts, paths or session ids."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(REPO, "bin", "hyb")


class TempProject(unittest.TestCase):
    """A throwaway project directory per test."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="hyb-test-")
        self.proj = os.path.join(self.dir, "proj")
        os.makedirs(self.proj)

    def tearDown(self):
        for root, dirs, _ in os.walk(self.dir):
            for d in dirs:
                os.chmod(os.path.join(root, d), 0o755)
        shutil.rmtree(self.dir, ignore_errors=True)

    def init(self, lang="ko"):
        from hyb import store
        store.init(self.proj, handle="tester", language=lang)

    def payload(self, prompt, prompt_id="pid-1", session="sess-a", **extra):
        p = {"hook_event_name": "UserPromptSubmit", "session_id": session, "cwd": self.proj,
             "prompt": prompt, "prompt_id": prompt_id}
        p.update(extra)
        return p

    def transcript(self, entries, name="transcript.jsonl"):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as fh:
            for e in entries:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")
        return path

    def run_cli(self, *args, stdin=None, cwd=None):
        return subprocess.run([sys.executable, "-I", BIN] + list(args), input=stdin, cwd=cwd or self.proj,
                              capture_output=True, text=True, timeout=30)

    def all_files(self):
        return sorted(os.path.relpath(os.path.join(r, f), self.dir)
                      for r, _, files in os.walk(self.dir) for f in files)


def prompt_entry(prompt_id, content, origin=None):
    entry = {"type": "user", "promptId": prompt_id, "message": {"role": "user", "content": content}}
    if origin is not None:
        entry["origin"] = origin
    return entry


def tool_result_entry(prompt_id):
    return {"type": "user", "promptId": prompt_id,
            "message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}}
