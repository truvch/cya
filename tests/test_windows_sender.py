import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from cya import windows_sender
from cya.__main__ import main

if sys.platform == "win32":
    import winreg

TEST_PARENT = r"Software\CYA.Tests"


@unittest.skipUnless(sys.platform == "win32", "the registry only exists on Windows")
class TestWindowsSender(unittest.TestCase):
    def setUp(self):
        key = patch("cya.windows_sender.SENDER_KEY", TEST_PARENT + r"\sender")
        key.start()
        self.addCleanup(key.stop)
        winreg.CreateKey(winreg.HKEY_CURRENT_USER, TEST_PARENT).Close()
        self.addCleanup(winreg.DeleteKey, winreg.HKEY_CURRENT_USER, TEST_PARENT)
        self.addCleanup(windows_sender.unregister)

    def saved_values(self):
        values = {}
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, windows_sender.SENDER_KEY) as key:
            for i in range(winreg.QueryInfoKey(key)[1]):
                name, value, _ = winreg.EnumValue(key, i)
                values[name] = value
        return values

    def test_register_saves_only_the_display_name(self):
        windows_sender.register()

        assert self.saved_values() == {"DisplayName": "C.Y.A"}

    def test_registering_twice_changes_nothing(self):
        windows_sender.register()
        windows_sender.register()

        assert self.saved_values() == {"DisplayName": "C.Y.A"}

    def test_is_registered_follows_register_and_unregister(self):
        before = windows_sender.is_registered()
        windows_sender.register()
        during = windows_sender.is_registered()
        windows_sender.unregister()
        after = windows_sender.is_registered()

        assert (before, during, after) == (False, True, False)

    def test_unregistering_twice_is_fine(self):
        windows_sender.register()

        windows_sender.unregister()
        windows_sender.unregister()

    def test_unregister_leaves_other_senders_alone(self):
        other = TEST_PARENT + r"\other"
        winreg.CreateKey(winreg.HKEY_CURRENT_USER, other).Close()
        self.addCleanup(winreg.DeleteKey, winreg.HKEY_CURRENT_USER, other)
        windows_sender.register()

        windows_sender.unregister()

        winreg.OpenKey(winreg.HKEY_CURRENT_USER, other).Close()


class TestCommands(unittest.TestCase):
    def run_command(self, arguments, platform="win32"):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": folder, "CLAUDE_CODE_ENTRYPOINT": ""}),
            patch("cya.__main__.is_installed", return_value=True),
            patch("cya.__main__.sys.platform", platform),
            patch("cya.__main__.register") as register,
            patch("cya.__main__.unregister") as unregister,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            exit_code = main(arguments)
        return exit_code, register.called, unregister.called

    def test_install_registers_the_sender(self):
        assert self.run_command(["install"]) == (0, True, False)

    def test_uninstall_removes_the_sender(self):
        assert self.run_command(["uninstall"]) == (0, False, True)

    def test_unknown_command_does_nothing(self):
        for arguments in [[], ["remove"], ["install", "extra"]]:
            assert self.run_command(arguments) == (1, False, False), arguments

    def test_other_systems_do_nothing(self):
        for name in ["install", "uninstall"]:
            assert self.run_command([name], platform="linux") == (0, False, False), name
