"""Each check must turn red on a deliberate mistake, and stay quiet without one."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import check

RULES = '[internal]\nbase = []\nfactory = ["base"]\ncombat = ["base"]\n[outside]\nzstd = ["base"]\n'


class Checks(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.write("tools/ci/dependencies.toml", RULES)
        for crate in ("base", "factory", "combat"):
            self.write(f"crates/{crate}/Cargo.toml", "[dependencies]\n")
            self.write(f"crates/{crate}/src/lib.rs", "//! Nothing yet.\n")

    def write(self, name, text):
        file = self.root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, "utf-8")

    def test_simulation(self):
        self.assertEqual(check.check_simulation(self.root), [])
        fine = '// f64 and 1.5 in a comment\nlet a = "1.5 f32 HashMap"; let b = x.0.1; for i in 0..10 {}\nlet t = pair.0;\n'
        self.write("crates/factory/src/lib.rs", fine)
        self.assertEqual(check.check_simulation(self.root), [])
        for bad in ("let a: f32 = b;", "let a = 1.5;", "use std::collections::HashMap;",
                    "let t = Instant::now();", "rand::random()"):
            with self.subTest(bad):
                self.write("crates/factory/src/lib.rs", "\n" + bad)
                problems = check.check_simulation(self.root)
                self.assertTrue(problems and problems[0].startswith("crates/factory/src/lib.rs:2:"), problems)

    def test_dependencies(self):
        self.assertEqual(check.check_deps(self.root), [])
        self.write("crates/base/Cargo.toml", '[dependencies]\nzstd = "1"\n')
        self.assertEqual(check.check_deps(self.root), [])
        for bad in ('ff-combat = { path = "../combat" }', 'zstd = "1"', 'fight = { package = "ff-combat", path = "../combat" }'):
            for table in ("dependencies", "dev-dependencies", "target.'cfg(unix)'.dependencies"):
                with self.subTest(bad, table=table):
                    self.write("crates/factory/Cargo.toml", f"[{table}]\n{bad}\n")
                    self.assertEqual(len(check.check_deps(self.root)), 1)
        self.write("crates/factory/Cargo.toml", "[dependencies]\n")
        self.write("crates/surprise/Cargo.toml", "[dependencies]\n")
        self.assertIn("surprise", check.check_deps(self.root)[0])

    def test_files(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.write("a.md", "[good](tools/ci/dependencies.toml) [web](https://example.com) [here](#part)")
        self.assertEqual(check.check_files(self.root), [])
        self.write("a.md", "[bad](missing.md)")
        self.write("big.bin", "x" * (check.LIMIT_BYTES + 1))
        self.write("server.key", "x")
        found = " ".join(check.check_files(self.root))
        for expected in ("missing.md", "big.bin", "server.key"):
            self.assertIn(expected, found)

    def test_secrets(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.write("a.md", "token = tokens[0]; noreply@anthropic.com https://example.com/home/page password: ask")
        self.assertEqual(check.check_secrets(self.root), [])
        # Put together here, so this file itself stays clean.
        for bad in ("gh" + "p_" + "a" * 36, "-----BEGIN RSA " + "PRIVATE KEY-----", "sk" + "-ant-" + "b" * 30,
                    "AKIA" + "C" * 16, "api_key" + " = 'abcdefgh1234'", "https://me" + ":word@example.com",
                    "someone" + "@gmail.com", "/Users" + "/someone/game", "/mnt" + "/project-files/x"):
            with self.subTest(bad):
                self.write("a.md", "fine\n" + bad)
                problems = check.check_secrets(self.root)
                self.assertTrue(problems and problems[0].startswith("a.md:2:"), problems)
                self.assertNotIn(bad, " ".join(problems))

    def test_assets(self):
        entry = {"path": "a.glb", "sha256": "0", "size": 1, "pack": "p", "source": "s", "author": "a", "licence": "CC0-1.0"}
        for change, count in (({}, 0), ({"licence": ""}, 1), ({"licence": "CC-BY-NC-4.0"}, 1), ({"source": ""}, 1),
                              ({"licence": "OFL-1.1"}, 1), ({"licence": "OFL-1.1", "path": "a.ttf"}, 0)):
            with self.subTest(change):
                self.write("assets/assets.json", json.dumps({"files": [{**entry, **change}]}))
                self.assertEqual(len(check.check_assets(self.root)), count)

    def test_engine(self):
        self.write("assets/assets.json", '{"files": [{"path": "horse.glb"}]}')
        self.write("client/game/main.gd", "extends Node3D\n")
        self.assertEqual(check.check_engine(self.root), [])
        self.write("client/game/main.gd", 'extends CharacterBody3D\n@rpc("any_peer")\nvar a = load("res://content/data/items.json")\n')
        self.write("assets/horse.tres", "")
        self.write("assets/assets.json", '{"files": [{"path": "horse.uasset"}]}')
        self.assertEqual(len(check.check_engine(self.root)), 5)

    def test_failing_command_is_red(self):
        self.assertEqual(check.run("git", "--version"), [])
        self.assertTrue(check.run("git", "no-such-command"))


if __name__ == "__main__":
    unittest.main()
