import json
import os
import subprocess
import sys
import tempfile
import unittest
from cya.claude_code import log_path, record_to_event
from cya.core import list_events, list_read_files


# Shortened copies of what Claude Code really sends after a read.
WORKED = {
    "session_id": "abc",
    "prompt_id": "abc1",
    "hook_event_name": "PostToolUse",
    "tool_name": "Read",
    "tool_input": {"file_path": "C:\\work\\ana.pdf"},
    "tool_response": {"type": "text"},
}
FAILED = {
    "session_id": "abc",
    "prompt_id": "abc1",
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
            "prompt_id": "abc1",
        }

    def test_read_that_failed(self):
        result = record_to_event(FAILED)

        assert result == {
            "action": "read", "target": "C:\\work\\dan.pdf", "result": "failed",
            "prompt_id": "abc1",
        }

    def test_missing_prompt_id_is_saved_as_none(self):
        record = {**WORKED}
        del record["prompt_id"]

        result = record_to_event(record)

        assert result["prompt_id"] is None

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


class TestMain(unittest.TestCase):
    def test_each_session_is_saved_in_its_own_log(self):
        # Runs the program like the hook does, with a temporary home folder.
        project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home, "USERPROFILE": home}
            for session_id in ["chat1", "chat2", "chat1"]:
                record = {**WORKED, "session_id": session_id}
                subprocess.run(
                    [sys.executable, "-m", "cya.claude_code"],
                    input=json.dumps(record), text=True, cwd=project, env=env, check=True,
                )

            chat1_events, _ = list_events(os.path.join(home, ".cya", "chat1.jsonl"))
            chat2_events, _ = list_events(os.path.join(home, ".cya", "chat2.jsonl"))

        assert len(chat1_events) == 2
        assert len(chat2_events) == 1

    def test_input_is_read_as_utf8(self):
        # The last byte of a curly quote does not exist in the usual Windows encoding.
        target = "C:\\work\\\u201cana\u201d.pdf"
        record = {**WORKED, "tool_input": {"file_path": target}}
        project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home, "USERPROFILE": home, "PYTHONUTF8": "0", "PYTHONIOENCODING": "cp1252"}
            subprocess.run(
                [sys.executable, "-m", "cya.claude_code"],
                input=json.dumps(record, ensure_ascii=False).encode("utf-8"), cwd=project, env=env, check=True,
            )

            events, _ = list_events(os.path.join(home, ".cya", "abc.jsonl"))

        assert events[0]["target"] == target
