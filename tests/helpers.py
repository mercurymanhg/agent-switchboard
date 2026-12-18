"""Shared fixture: an isolated home and project for every test."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sb-test-")).resolve()
        self.home = self.tmp / "home"
        self.project = self.tmp / "proj"
        (self.project / ".git").mkdir(parents=True)
        self._env = dict(os.environ)
        os.environ["SWITCHBOARD_HOME"] = str(self.home / ".switchboard")
        os.environ["SWITCHBOARD_USER_HOME"] = str(self.home)
        for key in ("SWITCHBOARD_OFF", "SWITCHBOARD_DISABLE"):
            os.environ.pop(key, None)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env)
        shutil.rmtree(self.tmp, ignore_errors=True)
