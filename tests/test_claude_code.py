import unittest
from cya.claude_code import record_to_event
from cya.core import list_read_files


# Shortened copies of what Claude Code really sends after a read.
WORKED = {
    "session_id": "abc",
    "hook_event_name": "PostToolUse",
    "tool_name": "Read",
    "tool_input": {"file_path": "C:\\work\\ana.pdf"},
    "tool_response": {"type": "text"},
}
FAILED = {
    "session_id": "abc",
    "hook_event_name": "PostToolUseFailure",
    "tool_name": "Read",
    "tool_input": {"file_path": "C:\\work\\dan.pdf"},
    "error": "File does not exist.",
}


class TestRecordToEvent(unittest.TestCase):
    def test_read_that_worked(self):
        result = record_to_event(WORKED)

        self.assertEqual(result, {
            "action": "read", "target": "C:\\work\\ana.pdf", "result": "ok",
        })

    def test_read_that_failed(self):
        result = record_to_event(FAILED)

        self.assertEqual(result, {
            "action": "read", "target": "C:\\work\\dan.pdf", "result": "failed",
        })

    def test_core_understands_the_events(self):
        events = [record_to_event(WORKED), record_to_event(FAILED)]

        self.assertEqual(list_read_files(events), ["C:\\work\\ana.pdf"])
