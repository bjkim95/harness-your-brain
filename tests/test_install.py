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
        self.assertEqual(new["hooks"]["Stop"], other["hooks"]["Stop"])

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

    def test_each_host_gets_its_own_event_and_shape(self):
        for host, event in (("codex", "UserPromptSubmit"), ("gemini", "BeforeAgent"),
                            ("antigravity", "PreInvocation")):
            install.install(host, "project", self.proj, write=True)
            with open(self.path(host)) as fh:
                data = json.load(fh)
            text = json.dumps(data)
            self.assertIn("hook %s %s" % (host, event), text)
            if host == "antigravity":
                self.assertEqual(list(data["hyb"]), ["PreInvocation"])
            else:
                self.assertIn(event, data["hooks"])

    def test_claude_points_to_the_plugin(self):
        r = self.run_cli("install", "claude", "--lang", "en")
        self.assertIn("/plugin install hyb@harness-your-brain", r.stdout)


if __name__ == "__main__":
    unittest.main()
