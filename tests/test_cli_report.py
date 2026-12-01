import datetime
import os
import unittest

from hyb import hooks, report, store, units
from tests.helpers import TempProject


class Init(TempProject):
    def test_init_keeps_hyb_out_of_commits_without_touching_project_gitignore(self):
        os.makedirs(os.path.join(self.proj, ".git"))
        with open(os.path.join(self.proj, ".git", "HEAD"), "w") as fh:
            fh.write("ref: refs/heads/main\n")  # a real repository, not just an empty .git folder
        gitignore = os.path.join(self.proj, ".gitignore")
        with open(gitignore, "w") as fh:
            fh.write("build/\n")
        sub = os.path.join(self.proj, "src")
        os.makedirs(sub)
        r = self.run_cli("init", "--lang", "ko", cwd=sub)  # from a subfolder: goes to the repo top
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.proj, ".hyb", ".gitignore")) as fh:
            self.assertEqual(fh.read(), "*\n")
        with open(gitignore) as fh:
            self.assertEqual(fh.read(), "build/\n")
        cfg = store.load_config(self.proj)
        self.assertEqual(cfg["since"], datetime.date.today().isoformat())

    def test_init_twice_does_not_reset_since(self):
        self.run_cli("init")
        cfg = store.load_config(self.proj)
        cfg["since"] = "2026-01-01"
        store.write_json(store.hyb_dir(self.proj, "config.json"), cfg)
        self.run_cli("init")
        self.assertEqual(store.load_config(self.proj)["since"], "2026-01-01")


class TerminalLines(TempProject):
    def test_lines_work_without_any_hook(self):
        # For agents without hooks, the terminal is the fallback way to keep the lines.
        self.init()
        self.assertEqual(self.run_cli("p", "수렴할", "것").returncode, 0)
        r = self.run_cli("u", "seed", "하나만")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("마무리", r.stdout)
        unit = [u for u in report._all_units(self.proj)][0]
        self.assertEqual([(l["key"], l["source"]) for l in unit["lines"]],
                         [("predict", "cli"), ("unchecked", "cli")])

    def test_without_hyb_the_terminal_says_so(self):
        r = self.run_cli("p", "x")
        self.assertEqual(r.returncode, 1)
        self.assertIn("hyb init", r.stderr)


class Report(TempProject):
    def setUp(self):
        super().setUp()
        self.init()

    def test_nothing_recorded_reads_not_tracking_not_zero(self):
        # "0 open units" would read like an all-clear; it is really "nothing to see".
        out = report.build(self.proj)
        self.assertIn("아직 기록된 일이 없습니다", out)
        self.assertNotIn("열림 0", out)

    def test_counts_sources_separately(self):
        hooks.user_prompt_submit(self.payload("p: x\ny"))
        hooks.user_prompt_submit(self.payload('<cross-session-message from="x">\np: z\n</cross-session-message>',
                                              prompt_id="pid-2"))
        out = report.build(self.proj, detail=True)
        self.assertIn("예측 1", out)
        self.assertIn("확인 못 함 1", out)  # no Stop yet: not confirmed, and said so
        self.assertIn("전달 메시지: 1", out)
        self.assertIn("전달된 메시지 1개는 내 줄로 저장하지 않음", report.build(self.proj))

    def test_old_open_unit_is_listed_as_expired(self):
        hooks.user_prompt_submit(self.payload("p: x\ny"))
        later = store.now() + datetime.timedelta(days=30)
        out = report.build(self.proj, now=later)
        self.assertIn("u: 없이 14일이 지남: 1개", out)


if __name__ == "__main__":
    unittest.main()
