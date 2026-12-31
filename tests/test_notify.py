import unittest
from unittest.mock import patch
from cya.notify import POWERSHELL_ID, notification_text, notify
from cya.windows_sender import SENDER_ID

DAN = "Worth checking: the Read tool failed on dan.pdf, and the message doesn't name it."
BEN = "Worth checking: the Read tool failed on ben.pdf, and the message doesn't name it."
TESTS_FAILED = "Problem: the message says all tests pass, but the last recorded run failed."
DAMAGED = "Not checked: log line 2 could not be read."
NOTHING = "nothing to flag. checked: failed file reads"


class TestNotificationText(unittest.TestCase):
    def test_worth_checking_is_shown(self):
        assert notification_text(DAN) == DAN

    def test_problem_is_shown_without_its_evidence_line(self):
        assert notification_text(TESTS_FAILED + "\n  evidence: unittest, 2 failures") == TESTS_FAILED

    def test_other_findings_are_counted(self):
        assert notification_text("\n".join([TESTS_FAILED, DAN, BEN])) == TESTS_FAILED + " (and 2 more)"

    def test_not_checked_lines_are_not_counted(self):
        assert notification_text(DAN + "\n" + DAMAGED) == DAN

    def test_not_checked_and_nothing_to_flag_give_no_text(self):
        for report in [DAMAGED, NOTHING]:
            assert notification_text(report) == "", report


class TestNotify(unittest.TestCase):
    def setUp(self):
        registered = patch("cya.notify.is_registered", return_value=True)
        self.is_registered = registered.start()
        self.addCleanup(registered.stop)

    def test_toast_comes_from_cya_once_registered(self):
        with patch("cya.notify.sys.platform", "win32"), patch("cya.notify.subprocess.Popen") as popen:
            notify(DAN)

        assert popen.call_args.kwargs["env"]["CYA_SENDER"] == SENDER_ID

    def test_toast_comes_from_powershell_until_registered(self):
        self.is_registered.return_value = False

        with patch("cya.notify.sys.platform", "win32"), patch("cya.notify.subprocess.Popen") as popen:
            notify(DAN)

        assert popen.call_args.kwargs["env"]["CYA_SENDER"] == POWERSHELL_ID

    def test_finding_is_sent_to_powershell_on_windows(self):
        with patch("cya.notify.sys.platform", "win32"), patch("cya.notify.subprocess.Popen") as popen:
            notify(DAN)

        assert popen.call_args.args[0][0].endswith("powershell.exe")
        assert popen.call_args.kwargs["env"]["CYA_TEXT"] == DAN

    def test_powershell_is_started_from_the_windows_folder(self):
        with (
            patch.dict("os.environ", {"SystemRoot": "C:\\Windows"}),
            patch("cya.notify.sys.platform", "win32"),
            patch("cya.notify.subprocess.Popen") as popen,
        ):
            notify(DAN)

        program = popen.call_args.args[0][0]
        assert program == "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"

    def test_quiet_report_sends_nothing(self):
        with patch("cya.notify.sys.platform", "win32"), patch("cya.notify.subprocess.Popen") as popen:
            notify(NOTHING)

        assert not popen.called

    def test_other_systems_send_nothing(self):
        with patch("cya.notify.sys.platform", "linux"), patch("cya.notify.subprocess.Popen") as popen:
            notify(DAN)

        assert not popen.called

    def test_powershell_that_cannot_start_is_ignored(self):
        with patch("cya.notify.sys.platform", "win32"), patch("cya.notify.subprocess.Popen", side_effect=OSError):
            notify(DAN)
