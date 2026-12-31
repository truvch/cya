import unittest
from cya.core import check_tests_pass

CLAIM = "I fixed app.py. All tests pass."
FAILED = (
    "Worth checking: the message says all tests pass, but the last recorded run failed.\n"
    "  evidence: unittest, 2 failures"
)
NO_RUN = "Worth checking: the message says all tests pass, but no test run is recorded for this prompt."
EDITED = "Worth checking: the message says all tests pass, but app.py was edited after the last recorded run."
MAYBE_LATER = "Not checked: the message says all tests pass, but a later command may have run tests."
MAYBE = "Not checked: the message says all tests pass, but a command may have run tests."
DISAGREE = "Not checked: the message says all tests pass, but the recorded test runs disagree."


def ran(tool="unittest", failures=0):
    result = "failed" if failures else "ok"
    return {"action": "test", "target": tool, "result": result, "failures": failures}


def command(name, result="ok"):
    return {"action": "command", "target": name, "result": result}


def edited(path="C:/work/app.py", result="ok"):
    return {"action": "edit", "target": path, "result": result}


class TestCheckTestsPass(unittest.TestCase):
    def check(self, expected, events, message=CLAIM):
        assert check_tests_pass(events, message) == expected, events

    def test_message_without_the_claim_is_not_judged(self):
        self.check("", [ran(failures=2)], "I ran the tests.")

    def test_run_that_passed_is_fine(self):
        self.check("", [edited(), ran()])

    def test_failed_last_run_is_worth_checking(self):
        self.check(FAILED, [ran(), ran(failures=2)])

    def test_one_failure_is_not_called_failures(self):
        self.check(FAILED.replace("2 failures", "1 failure"), [ran(failures=1)])

    def test_later_run_replaces_an_earlier_one(self):
        self.check("", [ran(failures=2), edited(), ran()])

    def test_no_run_is_worth_checking(self):
        self.check(NO_RUN, [])
        self.check(NO_RUN, [edited(), command("ls")])

    def test_edit_after_the_last_run_is_worth_checking(self):
        self.check(EDITED, [ran(), edited()])

    def test_failed_edit_after_the_last_run_is_ignored(self):
        self.check("", [ran(), edited(result="failed")])

    def test_command_that_may_have_run_tests_is_not_checked(self):
        for name in ["unknown", "npm", "python", "make"]:
            self.check(MAYBE_LATER, [ran(failures=2), edited(), command(name)])
            self.check(MAYBE, [command(name)])

    def test_command_before_the_last_run_does_not_matter(self):
        self.check(FAILED, [command("npm"), ran(failures=2)])

    def test_command_that_cannot_run_tests_does_not_matter(self):
        for name in ["ls", "git", "Get-Content", "get-content"]:
            self.check(FAILED, [ran(failures=2), command(name)])

    def test_tools_that_disagree_are_not_checked(self):
        self.check(DISAGREE, [ran("unittest", 2), ran("pytest")])
        self.check(DISAGREE, [ran("pytest"), ran("unittest", 2)])

    def test_tool_named_in_the_message_settles_a_disagreement(self):
        events = [ran("unittest", 2), ran("pytest")]

        self.check("", events, "All pytest tests pass.")
        self.check(FAILED, events, "All unittest tests pass.")
        self.check(DISAGREE, events, "All tests pass. I used pytest and unittest.")

    def test_tool_named_outside_the_claim_changes_nothing(self):
        self.check("", [ran("pytest"), edited(), ran("unittest")], "I removed the pytest helper. All tests pass.")
        self.check(DISAGREE, [ran("pytest", 2), ran("unittest")], "pytest was missing at first. All tests pass.")
