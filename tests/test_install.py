import json
import os
import unittest

from hyb import install
from tests.helpers import TempProject


class Install(TempProject):
    def path(self, host):
        return install.target_path(host, "project", self.proj)

    def test_dry_run_writes_nothing(self):
        for host in ("codex", "gemini", "antigravity"):
            path, changed, _ = install.install(host, "project", self.proj, write=False)
            self.assertTrue(changed)
            self.assertFalse(os.path.exists(path), host)

    def test_existing_entries_are_kept_and_backed_up(self):
        # The user's config already has other tools' hooks; losing them would break their setup.
        path = self.path("codex")
        os.makedirs(os.path.dirname(path))
        other = {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "other-tool"}]}],
                           "Stop": [{"hooks": [{"type": "command", "command": "other-stop"}]}]}}
        with open(path, "w") as fh:
            json.dump(other, fh)
        _, changed, backup = install.install("codex", "project", self.proj, write=True)
        self.assertTrue(changed)
        with open(backup) as fh:
            self.assertEqual(json.load(fh), other)
        with open(path) as fh:
            new = json.load(fh)
        commands = [h["command"] for g in new["hooks"]["UserPromptSubmit"] for h in g["hooks"]]
        self.assertEqual(commands[0], "other-tool")
        self.assertIn("hook codex UserPromptSubmit", commands[1])
        self.assertEqual(new["hooks"]["Stop"][0], other["hooks"]["Stop"][0])  # theirs first, hyb's after

    def test_installing_twice_adds_nothing(self):
        install.install("gemini", "project", self.proj, write=True)
        _, changed, backup = install.install("gemini", "project", self.proj, write=True)
        self.assertFalse(changed)
        self.assertIsNone(backup)

    def test_unreadable_config_is_left_untouched(self):
        path = self.path("antigravity")
        os.makedirs(os.path.dirname(path))
        with open(path, "w") as fh:
            fh.write("{ not json")
        with self.assertRaises(install.BadConfig):
            install.install("antigravity", "project", self.proj, write=True)
        with open(path) as fh:
            self.assertEqual(fh.read(), "{ not json")

    def test_each_host_gets_every_event_it_has_in_its_own_shape(self):
        # Without the end-of-turn and tool hooks, receipts went unrecorded and strict held nothing,
        # while `hyb mode strict` said it was on.
        for host, evs in (("codex", ["UserPromptSubmit", "Stop", "PreToolUse"]), ("gemini", ["BeforeAgent"]),
                          ("antigravity", ["PreInvocation", "Stop", "PreToolUse"])):
            install.install(host, "project", self.proj, write=True)
            with open(self.path(host)) as fh:
                data = json.load(fh)
            text = json.dumps(data)
            for event in evs:
                self.assertIn("hook %s %s" % (host, event), text)
            self.assertEqual(list(data["hyb"] if host == "antigravity" else data["hooks"]), evs)

    def test_an_older_prompt_only_install_gets_the_missing_hooks(self):
        path = self.path("codex")
        os.makedirs(os.path.dirname(path))
        with open(path, "w") as fh:
            json.dump({"hooks": {"UserPromptSubmit": [install.entry("codex")]}}, fh)
        _, changed, _ = install.install("codex", "project", self.proj, write=True)
        self.assertTrue(changed)
        with open(path) as fh:
            new = json.load(fh)["hooks"]
        self.assertEqual((len(new["UserPromptSubmit"]), sorted(new)), (1, ["PreToolUse", "Stop", "UserPromptSubmit"]))

    def test_the_tool_hook_starts_python_only_under_a_strict_project(self):
        import subprocess
        cmd = install.command("codex", "PreToolUse")
        payload = json.dumps({"cwd": self.proj, "tool_name": "Bash", "tool_input": {"command": "python train.py"}})
        quiet = subprocess.run(["bash", "-c", cmd], input=payload, capture_output=True, text=True)
        self.assertEqual((quiet.returncode, quiet.stdout), (0, ""))
        self.run_cli("init", "--lang", "en")
        self.run_cli("mode", "strict")
        held = subprocess.run(["bash", "-c", cmd], input=payload, capture_output=True, text=True)
        self.assertIn("deny", held.stdout)

    def test_claude_points_to_the_plugin(self):
        r = self.run_cli("install", "claude", "--lang", "en")
        self.assertIn("/plugin install hyb@harness-your-brain", r.stdout)


if __name__ == "__main__":
    unittest.main()
