import os
import unittest

from hyb import cli, store
from hyb import lines as L
from tests.helpers import TempProject


class Help(TempProject):
    def test_every_line_and_shortcut_is_listed_in_every_language(self):
        # The cheat sheet is the quick lookup: a line missing from it is a line nobody uses.
        for lang in L.LANGS:
            text = cli.help_text(lang)
            for short, key in L.SHORTCUTS.items():
                self.assertIn(short + ":", text, (lang, short))
                self.assertIn(L.locale(lang)["prefixes"][key][0] + ":", text, (lang, key))

    def test_follows_the_project_language(self):
        r = self.run_cli("help")
        self.assertIn("your own lines", r.stdout)  # no .hyb/: English
        self.init(lang="ko")
        r = self.run_cli("help")
        self.assertIn("사람이 직접 쓰는 줄", r.stdout)


class Tutorial(TempProject):
    def test_english_and_korean_offer_the_same_scenarios(self):
        en, ko = cli.load_tutorials("en"), cli.load_tutorials("ko")
        self.assertEqual(list(en), list(ko))
        self.assertEqual(list(en), ["experiment", "literature", "analysis", "proof"])  # one per research style

    def test_each_scenario_shows_example_lines(self):
        for lang in ("en", "ko"):
            for name, sec in cli.load_tutorials(lang).items():
                body = "\n".join(sec["body"])
                self.assertIn("p:", body, (lang, name))
                self.assertIn("u:", body, (lang, name))

    def test_every_language_has_the_same_tutorials(self):
        from hyb import cli
        names = {lang: list(cli.load_tutorials(lang) or {}) for lang in L.LANGS}
        self.assertEqual(names["en"], ["experiment", "literature", "analysis", "proof"])
        for lang, found in names.items():
            self.assertEqual(found, names["en"], lang)

    def test_unknown_name(self):
        r = self.run_cli("tutorial", "nope")
        self.assertEqual(r.returncode, 1)

    def test_sandbox_is_a_separate_practice_folder(self):
        r = self.run_cli("tutorial", "--sandbox", "--lang", "en")
        self.assertEqual(r.returncode, 0, r.stderr)
        path = r.stdout.split("Practice folder: ")[1].splitlines()[0].strip()
        try:
            self.assertTrue(os.path.isfile(os.path.join(path, ".hyb", "config.json")))
            self.assertFalse(path.startswith(self.proj))  # never inside the current project
        finally:
            import shutil
            shutil.rmtree(path, ignore_errors=True)


class OpenMarkers(TempProject):
    def test_closing_one_unit_removes_only_its_own_marker(self):
        # One file per open unit: no shared index for two panes to overwrite.
        from hyb import hooks
        self.init()
        hooks.user_prompt_submit(self.payload("p: A\n작업 A", session="pane-1"))
        hooks.user_prompt_submit(self.payload("p: B\n작업 B", prompt_id="pid-2", session="pane-2"))
        self.assertEqual(len(os.listdir(store.hyb_dir(self.proj, "units", "open"))), 2)
        hooks.user_prompt_submit(self.payload("u: x", prompt_id="pid-3", session="pane-1"))
        left = store.load_open_index(self.proj)
        self.assertEqual([e["session"] for e in left], ["pane-2"])
        self.assertFalse(os.path.exists(store.hyb_dir(self.proj, "units", "open.json")))

    def test_init_explains_the_folder_to_agents(self):
        self.init()
        with open(store.hyb_dir(self.proj, "README.md")) as fh:
            self.assertIn("Not part of this project's files", fh.read())


if __name__ == "__main__":
    unittest.main()
