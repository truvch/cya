import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from cya.claude_code import log_path, main, record_to_event
from cya.core import list_events, list_read_files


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
STOP = {
    "session_id": "abc",
    "prompt_id": "abc1",
    "hook_event_name": "Stop",
    "last_assistant_message": "The best two candidates are Ella and Ben.",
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


class TestStop(unittest.TestCase):
    def run_hooks(self, records):
        project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as home:
            env = {**os.environ, "HOME": home, "USERPROFILE": home, "PATH": ""}
            for record in records:
                result = subprocess.run(
                    [sys.executable, "-m", "cya.claude_code"],
                    input=json.dumps(record), capture_output=True, text=True, cwd=project, env=env, check=True,
                )
        return result.stdout

    def test_failed_read_reaches_the_message_shown_to_the_user(self):
        output = self.run_hooks([WORKED, FAILED, STOP])

        assert json.loads(output) == {
            "systemMessage": "Worth checking: the Read tool failed on dan.pdf, and the message doesn't name it.",
        }

    def test_stop_without_a_prompt_id_is_not_checked(self):
        stop = {**STOP}
        del stop["prompt_id"]

        output = self.run_hooks([FAILED, stop])

        assert json.loads(output) == {"systemMessage": "Not checked: Claude Code sent no prompt id."}

    def test_stop_without_a_final_message_is_not_checked(self):
        stop = {**STOP}
        del stop["last_assistant_message"]

        output = self.run_hooks([FAILED, stop])

        assert json.loads(output) == {"systemMessage": "Not checked: Claude Code sent no final message."}

    def test_report_is_passed_to_the_notification(self):
        stop = {**STOP}
        del stop["prompt_id"]
        stdin = io.TextIOWrapper(io.BytesIO(json.dumps(stop).encode("utf-8")))

        with patch("sys.stdin", stdin), patch("cya.claude_code.notify") as notify:
            with contextlib.redirect_stdout(io.StringIO()):
                main()

        notify.assert_called_once_with("Not checked: Claude Code sent no prompt id.")

    def test_recording_a_read_prints_nothing(self):
        assert self.run_hooks([FAILED]) == ""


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
