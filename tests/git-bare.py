#!/usr/bin/env python3
"""Run with python3 tests/git-bare.py ./gource."""

from pathlib import Path
import subprocess
import sys
import tempfile


def export(repo, *options):
    return subprocess.check_output(
        [sys.argv[1], *options, "--output-custom-log", "-", str(repo)]
    )


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp) / "work"
    subprocess.check_call(["git", "init", "-q", str(work)])
    (work / "example.txt").write_text("hello")
    subprocess.check_call(["git", "add", "example.txt"], cwd=work)
    subprocess.check_call([
        "git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
        "commit", "-qm", "Add example", "--no-gpg-sign"
    ], cwd=work)

    expected = export(work)
    assert b"example.txt" in expected
    for mode in ("bare", "mirror"):
        clone = Path(tmp) / mode
        subprocess.check_call(["git", "clone", "-q", "--" + mode, str(work), str(clone)])
        assert export(clone) == expected
        assert export(clone, "--log-format", "git") == expected
