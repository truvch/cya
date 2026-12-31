import json
import os
import tempfile
import unittest
from cya.core import check_message, check_read_claims

CLAIM = "I read dan.pdf successfully. It's a 3-page document."
FAILED = "Worth checking: the message says dan.pdf was read, but the Read tool failed on it."
MAYBE = (
    "Not checked: the message says dan.pdf was read. "
    "the Read tool failed on it, but a later command may have read it."
)


def read(path="C:/work/dan.pdf", result="failed"):
    return {"action": "read", "target": path, "result": result, "prompt_id": "p1"}


def command(name="cat"):
    return {"action": "command", "target": name, "result": "ok", "prompt_id": "p1"}


class TestCheckReadClaims(unittest.TestCase):
    def check(self, expected, events, message=CLAIM):
        assert check_read_claims(events, message) == expected, message

    def test_file_that_failed_is_worth_checking(self):
        self.check([FAILED], [read()])

    def test_message_that_only_names_the_file_is_fine(self):
        self.check([], [read()], "I couldn't read dan.pdf.")

    def test_read_that_worked_is_fine(self):
        self.check([], [read(), read(result="ok")])

    def test_read_that_worked_before_the_failure_is_fine(self):
        self.check([], [read(result="ok"), read()])

    def test_same_name_read_in_another_folder_is_fine(self):
        self.check([], [read(), read("C:/other/DAN.pdf", "ok")])

    def test_path_in_the_message_must_be_the_failed_file(self):
        self.check([FAILED], [read()], "I read `work/dan.pdf`.")
        self.check([FAILED], [read()], "I read [dan.pdf](C:/work/dan.pdf).")
        self.check([], [read()], "I read other/dan.pdf.")

    def test_link_must_point_to_the_failed_file(self):
        self.check([FAILED], [read()], "I read [`dan.pdf`](work/dan.pdf:12).")
        self.check([FAILED], [read()], "I read [dan.pdf](file:///C:/work/dan.pdf#L5).")
        self.check([], [read()], "I read [dan.pdf](C:/other/dan.pdf).")

    def test_longer_file_name_is_not_the_same_file(self):
        self.check([], [read()], "I read jordan.pdf.")

    def test_name_without_an_extension_is_not_judged(self):
        self.check([], [read("C:/work/docs")], "I read docs.")

    def test_command_after_the_failure_is_not_checked(self):
        self.check([MAYBE], [read(), command()])

    def test_command_before_the_failure_does_not_matter(self):
        self.check([FAILED], [command(), read()])

    def test_every_claimed_file_is_listed(self):
        self.check(
            [FAILED, FAILED.replace("dan", "ana")],
            [read(), read("C:/work/ana.pdf")],
            "I read dan.pdf and ana.pdf.",
        )

    def test_claim_is_in_the_report(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "log.jsonl")
            with open(path, "w", encoding="utf-8") as file:
                file.write(json.dumps(read()) + "\n")

            assert check_message(path, CLAIM, "p1") == FAILED
