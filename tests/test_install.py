import contextlib
import io
import json
import os
import shlex
import sys
import tempfile
import unittest
from unittest.mock import patch
from cya.__main__ import main
from cya.claude_settings import is_installed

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
            patch("cya.__main__.is_installed", return_value=True),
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


class TestIsInstalled(unittest.TestCase):
    def test_a_python_that_cannot_find_cya_is_noticed(self):
        for exit_code, expected in [(0, True), (1, False)]:
            with patch("cya.claude_settings.subprocess.run") as run:
                run.return_value.returncode = exit_code

                assert is_installed() is expected

            assert run.call_args.args[0] == [sys.executable, "-E", "-P", "-c", "import cya.claude_code"]


class TestInstall(InstallTestCase):
    def test_install_adds_the_hooks(self):
        exit_code, _ = self.run_command("install")

        hooks = json.loads(self.read())["hooks"]
        assert exit_code == 0
        assert sorted(hooks) == ["PostToolUse", "PostToolUseFailure", "Stop"]
        assert hooks["PostToolUse"][0]["matcher"] == "Read|Edit|Write|NotebookEdit|Bash|PowerShell"
        assert "matcher" not in hooks["Stop"][0]

    def test_hook_runs_this_python_and_ignores_the_project(self):
        self.run_command("install")

        command = json.loads(self.read())["hooks"]["Stop"][0]["hooks"][0]["command"]

        assert command.endswith(" -E -P -m cya.claude_code")
        assert sys.executable.replace("\\", "/") in command

    def test_unusual_python_path_reaches_the_shell_unchanged(self):
        for path in ["C:/my tools/python.exe", "C:/Users/O'Brien/python.exe", "/home/a&b/$x/python"]:
            with patch("cya.claude_settings.sys.executable", path):
                self.run_command("install")

            command = json.loads(self.read())["hooks"]["Stop"][0]["hooks"][0]["command"]

            assert shlex.split(command)[0] == path
            assert shlex.quote(path) in command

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

    def test_failed_write_leaves_the_settings_alone(self):
        self.write('{"model": "opus"}')

        with patch("cya.claude_settings.json.dump", side_effect=OSError("disk full")):
            exit_code, output = self.run_command("install")

        assert exit_code == 1
        assert "nothing was changed" in output
        assert self.read() == '{"model": "opus"}'
        assert not os.path.exists(self.settings + ".new-cya")

    def test_install_needs_the_pip_package(self):
        with patch("cya.__main__.is_installed", return_value=False):
            exit_code, output = self.run_command("install")

        assert exit_code == 1
        assert "pip install" in output
        assert not os.path.exists(self.settings)

    def test_settings_that_cannot_be_understood_are_left_alone(self):
        for text in ['{"model": ', "[]", '{"hooks": []}', '{"hooks": {"Stop": {}}}', '{"hooks": {"Stop": ["x"]}}']:
            self.write(text)

            exit_code, output = self.run_command("install")

            assert exit_code == 1, text
            assert "nothing was changed" in output, text
            assert self.read() == text

    def test_sender_that_is_already_registered_is_kept_inside_the_desktop_app(self):
        with (
            patch.dict(os.environ, {"CLAUDE_CODE_ENTRYPOINT": "claude-desktop"}),
            patch("cya.__main__.sys.platform", "win32"),
            patch("cya.__main__.is_registered", return_value=True),
        ):
            _, output = self.run_command("install")

        assert "notifications will come from C.Y.A." in output

    def test_sender_is_not_registered_inside_the_desktop_app(self):
        with (
            patch.dict(os.environ, {"CLAUDE_CODE_ENTRYPOINT": "claude-desktop"}),
            patch("cya.__main__.sys.platform", "win32"),
            patch("cya.__main__.is_registered", return_value=False),
            patch("cya.__main__.register") as register,
        ):
            exit_code, output = self.run_command("install")

        assert exit_code == 0
        assert not register.called
        assert "`python -m cya install` from a normal terminal" in output


class TestUninstall(InstallTestCase):
    def test_uninstall_restores_the_settings(self):
        for settings in [{"model": "opus"}, {"hooks": {"Stop": [OTHER_HOOK], "PreToolUse": [OTHER_HOOK]}}]:
            self.write(json.dumps(settings))

            self.run_command("install")
            exit_code, _ = self.run_command("uninstall")

            assert exit_code == 0
            assert json.loads(self.read()) == settings

    def test_uninstall_keeps_a_hook_that_shares_a_group_with_cya(self):
        self.run_command("install")
        settings = json.loads(self.read())
        settings["hooks"]["Stop"][0]["hooks"].append(OTHER_HOOK["hooks"][0])
        self.write(json.dumps(settings))

        self.run_command("uninstall")

        assert json.loads(self.read()) == {"hooks": {"Stop": [{"hooks": OTHER_HOOK["hooks"]}]}}

    def test_uninstall_without_install_changes_nothing(self):
        assert self.run_command("uninstall")[0] == 0
        assert not os.path.exists(self.settings)

        self.write('{"model":   "opus"}')
        self.run_command("uninstall")

        assert self.read() == '{"model":   "opus"}'

    def test_uninstall_keeps_the_logs_and_says_how_to_delete_them(self):
        folder = os.path.join(os.path.dirname(self.settings), ".cya")
        os.makedirs(folder)
        with open(os.path.join(folder, "a.jsonl"), "w", encoding="utf-8"):
            pass

        _, output = self.run_command("uninstall")

        assert os.listdir(folder) == ["a.jsonl"]
        assert "`python -m cya clear`" in output

    def test_uninstall_leaves_settings_it_cannot_understand(self):
        self.write("{")

        assert self.run_command("uninstall")[0] == 1
        assert self.read() == "{"

    def test_uninstall_in_the_desktop_app_says_the_sender_is_still_there(self):
        with (
            patch.dict(os.environ, {"CLAUDE_CODE_ENTRYPOINT": "claude-desktop"}),
            patch("cya.__main__.sys.platform", "win32"),
        ):
            _, output = self.run_command("uninstall")

        assert "`python -m cya uninstall` from a normal terminal" in output


class TestStatus(InstallTestCase):
    def test_status_before_and_after_install(self):
        assert "hooks: not connected" in self.run_command("status")[1]

        self.run_command("install")

        assert "hooks: connected" in self.run_command("status")[1]

    def test_hooks_added_after_cya_do_not_matter(self):
        self.run_command("install")
        settings = json.loads(self.read())
        settings["hooks"]["Stop"].append(OTHER_HOOK)
        self.write(json.dumps(settings))

        assert "hooks: connected" in self.run_command("status")[1]
        self.run_command("install")
        assert json.loads(self.read()) == settings

    def test_status_says_when_the_hooks_use_another_python(self):
        with patch("cya.claude_settings.sys.executable", "C:/old/python.exe"):
            self.run_command("install")

        assert "hooks: out of date. run `python -m cya install` again." in self.run_command("status")[1]

    def test_status_names_the_notification_sender(self):
        for platform, registered, expected in [
            ("win32", True, "notifications: from C.Y.A"),
            ("win32", False, "notifications: from PowerShell"),
            ("linux", False, "notifications: only on Windows"),
        ]:
            with patch("cya.__main__.sys.platform", platform), patch("cya.__main__.is_registered", return_value=registered):
                assert expected in self.run_command("status")[1], expected

    def test_status_counts_the_logs(self):
        with patch("cya.__main__.list_logs", return_value=["a.jsonl", "b.jsonl"]):
            assert "logs: 2" in self.run_command("status")[1]

    def test_status_changes_nothing(self):
        self.write('{"model":   "opus"}')

        self.run_command("status")

        assert self.read() == '{"model":   "opus"}'

    def test_status_says_when_the_settings_cannot_be_understood(self):
        self.write("{")

        exit_code, output = self.run_command("status")

        assert exit_code == 1
        assert "hooks: unknown" in output
