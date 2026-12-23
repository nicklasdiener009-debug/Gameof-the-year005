"""The night worker's guard rails, with a stand-in for the model and for cargo. Needs git only."""
import datetime
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

import night

JOB = {"id": "one", "crate": "one", "file": "crates/one/tests/local_one.rs", "least": 2, "read": [], "what": "it"}
GOOD = "//! one\n#[test]\nfn a() {}\n#[test]\nfn b() {}\n"


def git(folder, *words):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@invalid", *words], cwd=folder, check=True,
                          capture_output=True, text=True).stdout.strip()


class Fake(night.Night):
    red = None

    def tests(self, job, log):
        return self.red if (self.repo / job["file"]).exists() else None


class NightTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.origin, start = self.folder / "origin.git", self.folder / "start"
        git(self.folder, "init", "-q", "--bare", "-b", "main", self.origin)
        git(self.folder, "clone", "-q", self.origin, start)
        (start / ".gitignore").write_text("*.tmp\n")
        (start / "src.rs").write_text("\n")
        git(start, "add", ".")
        git(start, "commit", "-qm", "start")
        git(start, "push", "-q", "origin", "HEAD:main")
        self.main = git(self.origin, "rev-parse", "main")
        self.asked, self.requests = [], []

    def night(self, *writes):
        """writes: what the model does at each try, {file: text}."""
        tries = list(writes)

        def agent(prompt, again, log):
            self.asked.append(prompt)
            for name, text in (tries.pop(0) if tries else {}).items():
                file = worker.repo / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(text)

        worker = Fake(self.folder / "work", time.time() + 7200, agent=agent,
                      pull_request=lambda job, branch, body: self.requests.append((branch, body)))
        worker.fetch(self.origin)
        return worker

    def branches(self):
        return git(self.origin, "branch", "--format=%(refname:short)").split()

    def test_a_good_job_goes_to_its_own_branch_and_is_not_done_twice(self):
        worker = self.night({JOB["file"]: "// BUG: odd\n" + GOOD})
        worker.work_through([JOB], 5)
        self.assertEqual(self.branches(), ["local-ai/one", "main"])
        self.assertEqual(git(self.origin, "rev-parse", "main"), self.main)
        self.assertIn("// BUG: odd", self.requests[0][1])
        self.assertEqual(git(self.origin, "diff", "--name-only", "main", "local-ai/one"), JOB["file"])
        (worker.ai / "state.json").unlink()
        worker.work_through([JOB], 5)
        self.assertEqual(len(self.asked), 1)

    def test_any_other_file_throws_the_job_away(self):
        for name in ("src.rs", "crates/one/build.rs", "hidden.tmp", ".opencode/x.json"):
            worker = self.night({JOB["file"]: GOOD, name: "x"})
            self.assertTrue(worker.do(JOB).startswith("thrown away"), name)
            self.assertEqual(self.branches(), ["main"])

    def test_too_few_or_switched_off_tests_are_sent_back_and_given_up(self):
        worker = self.night({JOB["file"]: "#[test]\nfn a() {}\n// #[test]\n"}, {JOB["file"]: "#[ignore]\n" + GOOD}, {})
        self.assertEqual(worker.do(JOB), "given up")
        self.assertIn("1 tests", self.asked[1])
        self.assertIn("switched off", self.asked[2])
        self.assertEqual(self.branches(), ["main"])

    def test_a_test_that_reaches_out_is_never_run(self):
        for line in ("use std::process::Command;", "use std::{collections::BTreeMap, fs};", "use std as s;",
                     "fn c() { unsafe {} }", "include!(\"x\");", "#[path = \"x\"] mod y;", "use std::*;", "std::r#fs::read(1);",
                     "const S: &str = \"//\"; fn c() { std::fs::read(S); }", "std/**/::fs::read(1);", "macro_rules! m {}"):
            self.assertIn("tests may use of std only", night.weak(GOOD + line, 2) or "", line)
        self.assertIsNone(night.weak(GOOD + "use std::collections::BTreeMap;", 2))

    def test_a_red_test_is_never_pushed(self):
        worker = self.night({JOB["file"]: GOOD})
        worker.red = "cargo test failed"
        self.assertEqual(worker.do(JOB), "given up")
        self.assertEqual(self.branches(), ["main"])

    def test_the_model_may_only_read_and_write_its_one_file(self):
        allowed = night.config(JOB["file"])["permission"]
        self.assertEqual(allowed["edit"]["*"], "deny")
        self.assertEqual(allowed["write"]["*"], "deny")
        self.assertEqual(allowed["*"], "deny")
        self.assertEqual(allowed["external_directory"], "deny")
        self.assertEqual(set(allowed) - {"*", "external_directory"}, {"read", "glob", "grep", "list", "edit", "write"})

    def test_a_16_gb_card_is_filled_and_a_small_one_keeps_the_experts_in_memory(self):
        context, settings = night.plan(16380)
        self.assertEqual(context, 131072)
        for word in ("-ngl", "-cmoe", "-ot"):  # any of these stops llama.cpp from fitting by itself
            self.assertNotIn(word, settings[0])
        for memory in (0, 8188):
            context, settings = night.plan(memory)
            self.assertEqual(context, 65536)
            self.assertIn("-cmoe", settings[0])
        self.assertEqual(night.config(JOB["file"], context=131072)["provider"]["local"]["models"]["qwen"]["limit"]
                         ["context"], 131072)

    def test_jobs_are_new_files_in_crates_that_exist(self):
        root = Path(__file__).resolve().parents[2]
        jobs = night.watch.get(root / "tools/local-ai/jobs.json", {})["jobs"]
        self.assertEqual(len({job["id"] for job in jobs}), len(jobs))
        for job in jobs:
            self.assertRegex(job["file"], rf"^crates/{job['crate']}/tests/local_\w+\.rs$")
            self.assertTrue((root / "crates" / job["crate"] / "Cargo.toml").is_file(), job["id"])

    def test_until_a_clock_time(self):
        evening = datetime.datetime(2026, 12, 23, 22, 0)
        self.assertEqual(night.end_time(8, "07:00", evening), datetime.datetime(2026, 12, 24, 7, 0).timestamp())


if __name__ == "__main__":
    unittest.main()
