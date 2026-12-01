"""Stage-4 probe (record only) and `hyb update`. Fixtures are synthetic."""

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

from hyb import hooks, probe, report, store
from tests.helpers import BIN, REPO, TempProject


class ReceiptProbe(TempProject):
    def setUp(self):
        super().setUp()
        self.init()
        os.makedirs(os.path.join(self.proj, "results"))
        with open(os.path.join(self.proj, "results", "metrics.csv"), "w") as fh:
            fh.write("step,loss\n")

    def stop(self, text, session="sess-a"):
        hooks.stop({"hook_event_name": "Stop", "session_id": session, "cwd": self.proj,
                    "last_assistant_message": text})

    def receipts(self):
        folder = store.hyb_dir(self.proj, "receipts")
        if not os.path.isdir(folder):
            return []
        out = []
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name), encoding="utf-8") as fh:
                out += [json.loads(line) for line in fh]
        return out

    RECEIPT = ("Verdict: loss plateaued at 0.34, above the predicted 0.30.\n"
               "[path] results/metrics.csv (ran it)\n"
               "[path] results/plot.png (ran it)\n"
               "Ran `python train.py --warmup 500`, e.g. with seed 0, see os.path.exists docs.\n"
               "Details: https://example.org/a/b\n"
               "hyb unit 261201-a3f2")

    def test_paths_are_checked_at_the_moment_the_turn_ends(self):
        # A missing path is what stage 4 would act on; it must be told apart from "could not check".
        self.stop(self.RECEIPT)
        [rec] = self.receipts()
        status = {p["path"]: p["status"] for p in rec["paths"]}
        self.assertEqual(status, {"results/metrics.csv": "exists", "results/plot.png": "missing"})
        self.assertIn("hyb unit 261201-a3f2", rec["text"])  # the raw text is kept for later parsers

    def test_numbers_and_dotted_names_are_not_taken_for_paths(self):
        tokens = [t for t, _ in probe.paths_in("0.34 e.g. os.path.exists train.py 2026/12/01 and see `./a/b.txt`")]
        self.assertEqual(tokens, ["./a/b.txt"])

    def test_slashes_in_prose_are_not_paths(self):
        # Research prose is full of these; each would show up as a "missing path" for the human to chase.
        prose = ("w/o warmup on the train/val split, w/ seed 0, p:/o: and/or loss/acc, top-1/top-5, I/O, "
                 "N/A, seed=0/1/2, v1.2/v1.3, 10 steps/s, run /hyb:report")
        self.assertEqual(probe.paths_in(prose), [])
        real = "saved runs/b/plot.png and results/ and configs/base.yaml, log in /data/exp1/log.txt"
        self.assertEqual([t for t, _ in probe.paths_in(real)],
                         ["runs/b/plot.png", "results/", "configs/base.yaml", "/data/exp1/log.txt"])

    def test_a_probe_failure_does_not_cost_the_source_check(self):
        hooks.user_prompt_submit(self.payload("p: x\ny", transcript_path=self.transcript([])))
        original = probe.record_receipt
        probe.record_receipt = lambda *a: 1 / 0
        try:
            for _ in range(hooks.MAX_STOP_ATTEMPTS):
                self.stop(self.RECEIPT)
        finally:
            probe.record_receipt = original
        types = [e["type"] for e in store.read_events(self.proj)]
        self.assertIn("source_unknown", types)  # the pending line was still resolved
        self.assertIn("hook_error", types)      # and the failure was not silent

    def test_unreadable_location_is_not_reported_as_missing(self):
        locked = os.path.join(self.proj, "locked")
        os.makedirs(locked)
        os.chmod(locked, 0)
        if os.access(locked, os.X_OK):
            self.skipTest("running with permissions that ignore chmod")
        self.stop("[path] locked/inner.txt\nhyb unit 261201-a3f2")
        [item] = self.receipts()[0]["paths"]
        self.assertEqual((item["status"], item["errno"]), ("unchecked", "EACCES"))

    def test_one_file_named_two_ways_counts_once(self):
        self.stop("[path] %s\nsee results/metrics.csv\nhyb unit 261201-a3f2"
                  % os.path.join(self.proj, "results", "metrics.csv"))
        self.assertEqual(len(self.receipts()[0]["paths"]), 1)

    def test_same_stop_twice_is_one_receipt(self):
        self.stop(self.RECEIPT)
        self.stop(self.RECEIPT)  # e.g. hyb installed two ways
        self.assertEqual(len(self.receipts()), 1)

    def test_replies_without_a_receipt_leave_nothing(self):
        self.stop("Done. See results/plot.png")
        self.assertFalse(os.path.exists(store.hyb_dir(self.proj, "receipts")))

    def test_paused_project_records_nothing(self):
        cfg = store.load_config(self.proj)
        cfg["paused"] = store.iso(store.now())
        store.save_config(self.proj, cfg)
        self.stop(self.RECEIPT)
        self.assertEqual(self.receipts(), [])

    def test_report_counts_units_and_lists_missing_paths_for_the_human(self):
        hooks.user_prompt_submit(self.payload("p: plateau below 0.30\nrun it"))
        self.stop(self.RECEIPT)
        self.stop(self.RECEIPT.replace("Verdict", "Follow-up"))  # a second reply about the same unit
        self.assertIn("unit 1개, 답 2개", report.build(self.proj, detail=True))  # stage 4 counts units, not replies
        text = report.build(self.proj)
        self.assertIn("● results/plot.png", text)  # in "needs you": the human opens it
        self.assertIn("없던 경로 (261201-a3f2)", text)


class Update(unittest.TestCase):
    """`hyb update` runs Claude Code's own updater; a fake `claude` records what it was asked."""

    def run_update(self, fail_on=None):
        d = tempfile.mkdtemp(prefix="hyb-update-")
        self.addCleanup(shutil.rmtree, d, True)
        log = os.path.join(d, "calls")
        fake = os.path.join(d, "claude")
        with open(fake, "w") as fh:
            fh.write("#!/bin/sh\necho \"$*\" >> %s\n" % log)
            if fail_on:
                fh.write("case \"$*\" in *%s*) exit 3;; esac\n" % fail_on)
        os.chmod(fake, stat.S_IRWXU)
        env = dict(os.environ, PATH=d + os.pathsep + "/usr/bin:/bin")
        r = subprocess.run([sys.executable, "-I", BIN, "update", "--lang", "en"], env=env, cwd=d,
                           capture_output=True, text=True, timeout=30)
        calls = []
        if os.path.exists(log):
            with open(log) as fh:
                calls = fh.read().splitlines()
        return r, calls

    def test_refreshes_the_marketplace_then_the_plugin(self):
        r, calls = self.run_update()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(calls, ["plugin marketplace update harness-your-brain",
                                 "plugin update hyb@harness-your-brain"])
        self.assertIn("restart your agent sessions", r.stdout)

    def test_a_failed_step_stops_and_says_so(self):
        r, calls = self.run_update(fail_on="marketplace")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(len(calls), 1)  # the plugin was not "updated" from a stale marketplace
        self.assertIn("exit 3", r.stderr)


class Versions(unittest.TestCase):
    def test_every_manifest_carries_the_same_version(self):
        # Installs from a Git marketplace move to new code only when the version moves; a stale manifest
        # hides the change. (A local-folder marketplace is read from the folder at session start.)
        from hyb import __version__
        for parts in ((".claude-plugin", "plugin.json"), (".codex-plugin", "plugin.json"),
                      (".antigravity-plugin", "plugin.json")):
            with open(os.path.join(REPO, *parts), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["version"], __version__, parts)


if __name__ == "__main__":
    unittest.main()
