"""Each check must turn red on a deliberate mistake, and stay quiet without one."""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
                    "someone" + "@gmail.com", "/Users" + "/someone/game", "/mnt" + "/project-files/x", "Security" + "Token=1A2B3C"):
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
        self.write("unreal/Source/A.h", "UPROPERTY(ReplicatedUsing=OnRep_Gold)\nUFUNCTION(Server, Reliable)\nUFUNCTION(BlueprintCallable)\n")
        self.write("assets/assets.json", '{"files": [{"path": "horse.uasset"}]}')
        self.assertEqual(len(check.check_engine(self.root)), 7)

    def test_unreal(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.write("unreal/FactoryFighter.uproject", '{"FileVersion": 3}')
        self.write("unreal/Source/FFLink/FFLink.cpp", "// Loads the library of the game.\n")
        self.write("unreal/Source/FFWorld/Fabric.cpp", "// Cloth.\n")
        self.assertEqual(check.check_unreal(self.root), [])
        for name, text in (("unreal/Content/Yard.umap", "x"), ("world/Rock.uasset", "x"), ("unreal/Saved/a.txt", "x"),
                           ("unreal/Content/World/Generated/a.json", "{}"), ("unreal/Content/StarterContent/a.txt", "x"),
                           ("unreal/Source/A.h", "// Copy" + "right Epic Games, Inc. All Rights Reserved.\n"), ("unreal/B.uproject", "{")):
            with self.subTest(name):
                self.write(name, text)
                self.assertEqual(len(check.check_unreal(self.root)), 1)
                (self.root / name).unlink()

    def test_unreal_binary_with_owner(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.write("unreal/Content/Rig.uasset", "x")
        for entry, count in (({"owner": "art", "why": "cannot be scripted"}, 0), ({"owner": "art"}, 1)):
            with self.subTest(entry):
                self.write("unreal/binary-files.json", json.dumps({"unreal/Content/Rig.uasset": entry}))
                self.assertEqual(len(check.check_unreal(self.root)), count)

    def test_github_runs_every_step(self):
        """checks.yml divides the steps over two machines: what one names, the other must leave out."""
        for name in ("checks.yml", "nightly.yml"):
            text = (check.ROOT / ".github/workflows" / name).read_text("utf-8")
            only = re.findall(r"check\.py ((?!--).+)", text)
            others = re.findall(r"check\.py --all-but (.+)", text)
            self.assertEqual((len(only), only), (1, others), name)
            self.assertLessEqual(set(only[0].split()), set(check.STEPS))
        asked = (check.ROOT / ".github/workflows/checks.yml").read_text("utf-8").split("\n  fast:\n")[1]
        for part in ("name: fast checks", "needs: [rust, rest]", "if: always()", '= "success success"'):
            self.assertIn(part, asked)

    def test_all_but(self):
        ran = []
        steps = {name: lambda name=name: ran.append(name) or [] for name in ("a", "b", "netsim")}
        with mock.patch.object(check, "STEPS", steps), mock.patch("builtins.print"):
            self.assertFalse(check.main(["--all-but", "a"]))
        self.assertEqual(sorted(ran), ["b", "netsim"])

    def test_failing_command_is_red(self):
        self.assertEqual(check.run("git", "--version"), [])
        self.assertTrue(check.run("git", "no-such-command"))


if __name__ == "__main__":
    unittest.main()
