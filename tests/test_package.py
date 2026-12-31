import contextlib
import importlib
import io
import os
import tomllib
import unittest
from unittest.mock import patch
from cya import __main__

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestPackage(unittest.TestCase):
    def test_the_cya_command_points_to_a_real_function(self):
        with open(os.path.join(PROJECT, "pyproject.toml"), "rb") as file:
            command = tomllib.load(file)["project"]["scripts"]["cya"]

        module, function = command.split(":")

        assert callable(getattr(importlib.import_module(module), function))

    def test_usage_works_without_cya_on_the_path(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            __main__.main([])

        assert "python -m cya install" in output.getvalue()

    def test_the_cya_command_passes_its_arguments_on(self):
        with patch("sys.argv", ["cya", "clear"]), patch("cya.__main__.main", return_value=1) as main:
            assert __main__.run() == 1

        main.assert_called_once_with(["clear"])
