import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import patch
from cya.__main__ import main


class TestClear(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        environment = patch.dict(os.environ, {"HOME": home.name, "USERPROFILE": home.name})
        environment.start()
        self.addCleanup(environment.stop)
        self.folder = os.path.join(home.name, ".cya")

    def clear(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = main(["clear"])
        return exit_code, output.getvalue()

    def add_files(self, names):
        os.makedirs(self.folder)
        for name in names:
            with open(os.path.join(self.folder, name), "w", encoding="utf-8"):
                pass

    def test_clear_deletes_logs_and_nothing_else(self):
        self.add_files(["a.jsonl", "b.jsonl", "icon.png"])

        assert self.clear() == (0, "deleted 2 of 2 logs.\n")
        assert os.listdir(self.folder) == ["icon.png"]

    def test_clear_works_on_every_system(self):
        self.add_files(["a.jsonl"])

        with patch("cya.__main__.sys.platform", "linux"):
            assert self.clear() == (0, "deleted 1 of 1 logs.\n")

    def test_clear_without_logs_is_fine(self):
        assert self.clear() == (0, "deleted 0 of 0 logs.\n")

    def test_clear_says_when_a_log_could_not_be_deleted(self):
        self.add_files(["a.jsonl"])

        with patch("cya.core.os.remove", side_effect=PermissionError):
            assert self.clear() == (1, "deleted 0 of 1 logs.\n")
