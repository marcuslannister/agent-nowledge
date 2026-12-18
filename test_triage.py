"""Run: python3 -I test_triage.py"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import triage  # noqa: E402


def t(**kw):
    base = {"title": "Fix login bug", "messages": 10, "source": "claude-code", "workspace": "/x"}
    return {**base, **kw}


class Exclusion(unittest.TestCase):
    def test_keeps_normal(self):
        self.assertIsNone(triage.exclusion(t()))

    def test_reasons(self):
        cases = {
            "self": t(title="Build agent-nowledge"),
            "headless": t(source="Antigravity", workspace=None),
            "scaffold": t(workspace="/private/tmp/claude-502/x"),
            "dispatch": t(title="You are a code reviewer for this repo"),
            "short": t(messages=3),
        }
        for reason, thread in cases.items():
            self.assertEqual(triage.exclusion(thread), reason, reason)
        self.assertEqual(triage.exclusion(t(title="/clear")), "short")
        self.assertEqual(triage.exclusion(t(title="[运行约束] 只看不改")), "dispatch")


class ProjectRoot(unittest.TestCase):
    def test_groups_by_git_root(self):
        with tempfile.TemporaryDirectory(dir=Path.home()) as d:
            root = Path(d).resolve()
            (root / ".git").mkdir()
            (root / "src").mkdir()
            self.assertEqual(triage.project_root(str(root / "src")), (root, None))

    def test_uncertain(self):
        self.assertEqual(triage.project_root(None)[1], "no path")
        self.assertEqual(triage.project_root("/tmp/foo")[1], "temp dir")
        self.assertEqual(triage.project_root(str(Path.home()))[1], "home or root")
        self.assertEqual(triage.project_root("/no/such/dir")[1], "missing dir")


class Quoting(unittest.TestCase):
    def test_hostile_path_is_quoted(self):
        import shlex
        evil = "/tmp/a'; rm -rf ~; echo '"
        self.assertEqual(shlex.split(f"cd -- {shlex.quote(evil)}"), ["cd", "--", evil])


if __name__ == "__main__":
    unittest.main()
