import re
import struct
import subprocess
import sys

import build


def test_every_function_of_the_headers_is_exported():
    rust = "".join((build.ROOT / f"crates/{c}/src/c.rs").read_text("utf-8") for c in ("client-core", "menus"))
    assert build.exported() == sorted(re.findall(r'extern "C" fn (ffm?_\w+)', rust))


def test_the_source_hash_sees_content_and_used_crates_only(tmp_path, monkeypatch):
    names = {f.relative_to(build.ROOT).as_posix() for f in build.sources()}
    assert {"Cargo.lock", "crates/client-core/src/c.rs", "crates/menus/src/c.rs", "crates/base/src/lib.rs"} <= names
    assert any(n.startswith("content/data/") for n in names)
    assert not any(n.startswith("crates/server/") or "/tests/" in n for n in names)
    file = tmp_path / "a.rs"
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "sources", lambda: [file])
    hashes = []
    for text in (b"one\n", b"one\r\n", b"two\n"):
        file.write_bytes(text)
        hashes.append(build.source_hash())
    assert hashes[0] == hashes[1] != hashes[2]


def test_one_file_for_both_macs():
    arm, intel = b"arm" * 9000, b"intel" * 5000
    both = build.both_macs(arm, intel)
    assert struct.unpack(">II", both[:8]) == (0xCAFEBABE, 2)
    for n, part in enumerate((arm, intel)):
        _, _, at, size, _ = struct.unpack_from(">5I", both, 8 + 20 * n)
        assert at % 16384 == 0 and both[at:at + size] == part


def test_unknown_systems_are_refused():
    done = subprocess.run([sys.executable, build.__file__, "amiga"], capture_output=True, text=True)
    assert done.returncode == 2 and "unknown: amiga" in done.stderr
