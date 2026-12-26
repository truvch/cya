import os
import unittest
from cya.claude_code import log_path, record_to_event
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

        assert result == {
            "action": "read", "target": "C:\\work\\ana.pdf", "result": "ok",
        }

    def test_read_that_failed(self):
        result = record_to_event(FAILED)

        assert result == {
            "action": "read", "target": "C:\\work\\dan.pdf", "result": "failed",
        }

    def test_core_understands_the_events(self):
        events = [record_to_event(WORKED), record_to_event(FAILED)]

        assert list_read_files(events) == ["C:\\work\\ana.pdf"]


class TestLogPath(unittest.TestCase):
    def test_log_is_named_after_the_session_in_the_home_folder(self):
        result = log_path({"session_id": "chat1"})

        assert result == os.path.expanduser("~") + "/.cya/chat1.jsonl"

    def test_different_sessions_get_different_logs(self):
        assert log_path({"session_id": "chat1"}) != log_path({"session_id": "chat2"})

    def test_prompts_in_one_session_share_a_log(self):
        first = log_path({"session_id": "chat1", "prompt_id": "abc1"})
        second = log_path({"session_id": "chat1", "prompt_id": "abc2"})

        assert first == second
