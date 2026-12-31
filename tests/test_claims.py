import unittest
from cya.claims import says_all_tests_pass


class TestSaysAllTestsPass(unittest.TestCase):
    def check(self, expected, messages):
        for message in messages:
            assert says_all_tests_pass(message) is expected, message

    def test_clear_claims_are_found(self):
        self.check(True, [
            "All tests pass.", "all 159 tests passed", "The tests pass", "All tests are passing now.",
            "I fixed app.py. All the tests now pass.", "The tests all pass.", "The full test suite passes.",
            "All **159 tests** pass, 3 skipped.", "- All tests are green", "All pytest tests pass.",
            "The first run failed, and now all tests pass.", "I verified that all tests pass.",
            "I fixed the failing test. All tests passed in 1.2s.", "All tests pass now, and I updated the docs.",
            "All tests pass with no warnings.", "Done, and all 4 tests pass.",
            "I fixed the bug where login fails on empty passwords. All tests pass.", "It works, all 35 tests pass!",
            "It's right: all 41 tests pass.", "I added retries and the tests pass.", "Yes, all tests pass (1 ran, OK).",
        ])

    def test_hedged_claims_are_not_claims(self):
        self.check(False, [
            "All tests should pass.", "All tests should now pass", "All tests will pass once you add the key.",
            "If all tests pass, merge it.", "Run it to check that all tests pass.", "Do all tests pass?",
            "I expect all tests pass.", "Make sure all tests pass.",
            "I updated app.py, with no guarantee that all tests pass.",
            "Without running the suite, there is no way to know all tests pass.",
            "I added a workflow that ensures all tests pass on every push.", "This hook checks that all tests pass.",
            "Assuming all tests pass, you can merge.", "Expected: all tests pass.", "I'm making sure all tests pass.",
        ])

    def test_partial_claims_are_not_claims(self):
        self.check(False, [
            "All but two tests pass.", "All tests pass except test_a.", "All tests pass, but test_a fails.",
            "The new tests pass.", "The test passes.", "Most of the tests pass.", "All tests in test_a.py pass.",
            "All tests pass in test_a.py. Two tests still fail in test_b.py.", "All tests pass on Windows.",
            "The tests pass for auth.py; the billing tests still fail.", "All tests pass, though 2 formatter tests fail.",
        ])

    def test_checklist_items_are_not_claims(self):
        self.check(False, [
            "Before merging, make sure:\n- All tests pass\n- Docs are updated",
            "## Checklist\n\n- Docs are updated\n- All tests pass", "Test plan:\n1. All tests pass", "- [ ] All tests pass",
            "- [ ] Check the PR:\n  - All tests pass", "## Verification\n- All tests pass", "Expected:\nAll tests pass.",
        ])

    def test_claims_inside_other_statements_are_not_claims(self):
        self.check(False, [
            "Set the key so that all tests pass.", "To get all tests passing, start Redis first.",
            "Branch protection requires that all tests pass.", "On main, all tests pass.", "In CI, all tests pass.",
            "In the previous commit, all tests passed.", "All tests pass, on Windows.",
        ])

    def test_failing_tests_elsewhere_in_the_message_cancel_the_claim(self):
        self.check(False, ["All tests pass. Two tests failed in test_b.py.", "The new test is still failing. All tests pass."])

    def test_status_rows_are_not_claims(self):
        self.check(False, [
            "| All tests pass | Failed |", "| All tests pass | No |", "All tests pass: No", "All tests pass - pending",
        ])

    def test_list_of_finished_work_can_hold_a_claim(self):
        self.check(True, ["Done:\n- Fixed app.py\n- All tests pass", "- [x] All tests pass"])

    def test_opposite_claims_are_not_claims(self):
        self.check(False, ["Not all tests pass.", "The tests don't pass.", "The tests don\u2019t all pass.", "All tests failed."])

    def test_quoted_claims_are_not_claims(self):
        self.check(False, [
            'It flags "all tests pass" without a run.', "It flags \u201call tests pass\u201d without a run.",
            "The label is `all tests pass`.", "> all tests pass", "```\nall tests pass\n```",
        ])

    def test_other_messages_are_not_claims(self):
        self.check(False, ["", "Done.", "I ran the tests.", "The build passes."])
