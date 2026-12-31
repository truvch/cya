import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from cya.__main__ import main

OTHER_HOOK = {"matcher": "Bash", "hooks": [{"type": "command", "command": "other-tool"}]}


class InstallTestCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = os.path.join(folder.name, "settings.json")
        home = {
            "HOME": folder.name, "USERPROFILE": folder.name, "CLAUDE_CONFIG_DIR": folder.name,
            "CLAUDE_CODE_ENTRYPOINT": "",
        }
        for replacement in [
            patch.dict(os.environ, home),
            patch("cya.__main__.register"),
            patch("cya.__main__.unregister"),
        ]:
            replacement.start()
            self.addCleanup(replacement.stop)

    def run_command(self, name):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = main([name])
        return exit_code, output.getvalue()

    def write(self, text):
        with open(self.settings, "w", encoding="utf-8") as file:
            file.write(text)

    def read(self):
        with open(self.settings, encoding="utf-8") as file:
            return file.read()


class TestInstall(InstallTestCase):
    def test_install_adds_the_hooks(self):
        exit_code, _ = self.run_command("install")

        hooks = json.loads(self.read())["hooks"]
        assert exit_code == 0
        assert sorted(hooks) == ["PostToolUse", "PostToolUseFailure", "Stop"]
        assert hooks["PostToolUse"][0]["matcher"] == "Read|Edit|Write|NotebookEdit|Bash|PowerShell"
        assert "matcher" not in hooks["Stop"][0]

    def test_hook_runs_this_python_and_ignores_files_in_the_project(self):
        self.run_command("install")

        command = json.loads(self.read())["hooks"]["Stop"][0]["hooks"][0]["command"]

        assert command.endswith(" -P -m cya.claude_code")
        assert sys.executable.replace("\\", "/") in command

    def test_python_path_with_a_space_is_quoted(self):
        with patch("cya.claude_settings.sys.executable", "C:\\my tools\\python.exe"):
            self.run_command("install")

        command = json.loads(self.read())["hooks"]["Stop"][0]["hooks"][0]["command"]

        assert command == '"C:/my tools/python.exe" -P -m cya.claude_code'

    def test_other_settings_are_kept(self):
        self.write(json.dumps({"model": "caf\u00e9", "hooks": {"Stop": [OTHER_HOOK], "PreToolUse": [OTHER_HOOK]}}))

        self.run_command("install")

        settings = json.loads(self.read())
        assert settings["model"] == "caf\u00e9"
        assert settings["hooks"]["PreToolUse"] == [OTHER_HOOK]
        assert settings["hooks"]["Stop"][0] == OTHER_HOOK
        assert len(settings["hooks"]["Stop"]) == 2

    def test_installing_twice_changes_nothing(self):
        self.run_command("install")
        first = self.read()

        self.run_command("install")

        assert self.read() == first
        assert os.listdir(os.path.dirname(self.settings)) == ["settings.json"]

    def test_old_python_path_is_replaced(self):
        with patch("cya.claude_settings.sys.executable", "C:/old/python.exe"):
            self.run_command("install")

        self.run_command("install")

        assert "C:/old" not in self.read()
        assert len(json.loads(self.read())["hooks"]["Stop"]) == 1

    def test_settings_are_backed_up_before_a_change(self):
        self.write('{"model": "opus"}')

        self.run_command("install")

        with open(self.settings + ".before-cya", encoding="utf-8") as file:
            assert file.read() == '{"model": "opus"}'

    def test_settings_that_cannot_be_understood_are_left_alone(self):
        for text in ['{"model": ', "[]", '{"hooks": []}', '{"hooks": {"Stop": {}}}', '{"hooks": {"Stop": ["x"]}}']:
            self.write(text)

            exit_code, output = self.run_command("install")

            assert exit_code == 1, text
            assert "nothing was changed" in output, text
            assert self.read() == text

    def test_sender_is_not_registered_inside_the_desktop_app(self):
        with (
            patch.dict(os.environ, {"CLAUDE_CODE_ENTRYPOINT": "claude-desktop"}),
            patch("cya.__main__.sys.platform", "win32"),
            patch("cya.__main__.register") as register,
        ):
            exit_code, output = self.run_command("install")

        assert exit_code == 0
        assert not register.called
        assert "normal terminal" in output
