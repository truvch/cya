import unittest
from cya.runs import count_failures, find_test_tool

RAN = "\r\n----------------------------------------------------------------------\r\nRan 5 tests in 0.001s\r\n\r\n"


class TestFindTestTool(unittest.TestCase):
    def check(self, expected, commands):
        for command in commands:
            assert find_test_tool(command) == expected, command

    def test_finds_pytest(self):
        self.check("pytest", [
            "pytest", "pytest -q tests", "python -m pytest", "python3 -m pytest -q", "py -m pytest",
            ".venv/Scripts/python.exe -m pytest", "cd app && pytest", "cd app; python -m pytest",
        ])

    def test_finds_unittest(self):
        self.check("unittest", ["python -m unittest", "python3.13 -m unittest discover", "cd app && python -m unittest"])

    def test_python_options_before_the_test_tool_are_allowed(self):
        self.check("pytest", [
            "py -3 -m pytest", "py -3.12 -m pytest", "python -u -m pytest", "python -W ignore -X dev -m pytest",
        ])

    def test_other_commands_are_not_test_tools(self):
        self.check("", [
            "", "npm test", "python app.py", "python -m http.server", "pip install pytest", "cat pytest",
            "python app.py -m pytest", "python -c -m pytest", "echo 'a; pytest'", "echo pytest | tail",
        ])

    def test_finds_the_test_tool_inside_a_chain(self):
        self.check("pytest", [
            "pytest | tail -5", "python -m pytest | tail", "pytest && echo done", "pytest 2>&1 | tail", "ls; pytest",
            "cd a && cd b && pytest", "cd $DIR && pytest", "npm test; pytest", "ls\npytest",
        ])
        self.check("unittest", ["python -m unittest 2>&1 | tail -3"])

    def test_two_runs_of_one_test_tool_are_unknown(self):
        self.check("unknown", ["pytest a; pytest b", "pytest a && python -m pytest b"])

    def test_two_different_test_tools_are_unknown(self):
        self.check("unknown", ["pytest; python -m unittest", "python -m unittest | tail && python -m pytest | tail"])

    def test_test_tool_in_a_command_that_cannot_be_split_safely_is_not_found(self):
        self.check("", ["pytest &", "echo $(pytest)", "for f in a; do pytest; done", "cat <<EOF\npytest\nEOF"])


class TestCountFailures(unittest.TestCase):
    def check(self, tool, cases):
        for output, expected in cases:
            assert count_failures(tool, output) == expected, output

    def test_reads_the_unittest_summary(self):
        self.check("unittest", [
            (RAN + "OK", 0),
            (RAN + "OK (skipped=2)", 0),
            (RAN + "FAILED (failures=1)", 1),
            (RAN + "FAILED (failures=2, errors=1, skipped=4)", 3),
            (RAN + "FAILED (unexpected successes=1)", 1),
        ])

    def test_expected_failures_are_not_failures(self):
        self.check("unittest", [
            (RAN + "OK (expected failures=1)", 0),
            (RAN + "FAILED (failures=1, expected failures=2)", 1),
        ])

    def test_reads_the_pytest_summary(self):
        self.check("pytest", [
            ("1 passed in 0.01s", 0),
            ("===== 5 passed, 2 skipped, 1 warning in 1.20s =====", 0),
            ("===== 1 failed, 4 passed in 0.50s =====", 1),
            ("===== 2 failed, 1 passed, 3 errors in 75.10s (0:01:15) =====", 5),
            ("===== 1 passed, 1 xfailed in 0.01s =====", 0),
        ])

    def test_unclear_output_gives_none(self):
        self.check("unittest", [
            ("", None),
            ("OK", None),
            ("Ran 0 tests in 0.000s\n\nOK", None),
            ("Ran 0 tests in 0.000s\n\nNO TESTS RAN", None),
            (RAN + "OK" + RAN + "FAILED (failures=1)", None),
            (RAN + "OK (skipped=5)", None),
        ])
        self.check("pytest", [
            ("", None),
            ("no tests ran in 0.01s", None),
            ("3 skipped in 0.01s", None),
            ("5 tests collected in 0.01s", None),
            ("1 passed in 0.01s\n1 failed in 0.01s", None),
        ])
