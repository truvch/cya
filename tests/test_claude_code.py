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
EDITED = {
    "session_id": "abc",
    "prompt_id": "abc1",
    "hook_event_name": "PostToolUse",
    "tool_name": "Edit",
    "tool_input": {
        "file_path": "C:\\work\\test_a.py",
        "old_string": "password = 'hunter2-old'",
        "new_string": "password = 'hunter2-new'",
    },
    "tool_response": {"originalFile": "password = 'hunter2-old'"},
}
WROTE = {
    **EDITED,
    "tool_name": "Write",
    "tool_input": {"file_path": "C:\\work\\test_a.py", "content": "password = 'hunter2-new'"},
    "tool_response": {"originalFile": None, "content": "password = 'hunter2-new'"},
}
COMMAND_WORKED = {
    "session_id": "abc",
    "prompt_id": "abc1",
    "hook_event_name": "PostToolUse",
    "tool_name": "Bash",
    "tool_input": {"command": "curl -u me:hunter2 example.com", "description": "Log in with hunter2"},
    "tool_response": {"stdout": "token hunter2", "stderr": "hunter2", "interrupted": False},
}
COMMAND_FAILED = {
    "session_id": "abc",
    "prompt_id": "abc1",
    "hook_event_name": "PostToolUseFailure",
    "tool_name": "Bash",
    "tool_input": {"command": "curl -u me:hunter2 example.com"},
    "error": "Exit code 1\nwrong password hunter2",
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


class TestEditToEvent(unittest.TestCase):
    def edit(self, old, new, path="C:\\work\\test_a.py"):
        tool_input = {"file_path": path, "old_string": old, "new_string": new}
        return record_to_event({**EDITED, "tool_input": tool_input})

    def test_every_kind_of_edit_is_saved_as_an_edit(self):
        notebook = {
            **EDITED, "tool_name": "NotebookEdit",
            "tool_input": {"notebook_path": "C:\\work\\a.ipynb", "new_source": "x"},
        }

        for record, target in [
            (EDITED, "C:\\work\\test_a.py"), (WROTE, "C:\\work\\test_a.py"), (notebook, "C:\\work\\a.ipynb"),
        ]:
            assert record_to_event(record) == {
                "action": "edit", "target": target, "result": "ok", "prompt_id": "abc1",
            }, record["tool_name"]

    def test_added_test_skip_is_saved_as_a_fact(self):
        for skip in [
            "@unittest.skip('later')", "@unittest.skipIf(True, 'later')", "@skip('later')",
            "self.skipTest('later')", "@pytest.mark.skip", "@pytest.mark.skipif(True)", "pytest.skip('later')",
        ]:
            event = self.edit("def test_a(self):", skip + "\ndef test_a(self):")

            assert event["facts"] == ["added a test skip"], skip

    def test_skip_that_was_already_there_is_not_a_fact(self):
        event = self.edit("@pytest.mark.skip\ndef test_a():", "@pytest.mark.skip\ndef test_b():")

        assert "facts" not in event

    def test_skip_in_a_file_that_is_not_python_is_not_a_fact(self):
        event = self.edit("", "use @pytest.mark.skip", path="C:\\work\\notes.md")

        assert "facts" not in event

    def test_rewritten_file_is_compared_with_the_old_one(self):
        text = "@pytest.mark.skip\ndef test_a():"
        record = {**WROTE, "tool_input": {"file_path": "test_a.py", "content": text}}

        added = record_to_event({**record, "tool_response": {"originalFile": None}})
        kept = record_to_event({**record, "tool_response": {"originalFile": text}})

        assert added["facts"] == ["added a test skip"]
        assert "facts" not in kept

    def test_failed_edit_has_no_facts(self):
        record = {
            **EDITED, "hook_event_name": "PostToolUseFailure",
            "tool_input": {"file_path": "test_a.py", "old_string": "", "new_string": "@pytest.mark.skip"},
        }

        event = record_to_event(record)

        assert event["result"] == "failed"
        assert "facts" not in event


class TestCommandToEvent(unittest.TestCase):
    def test_command_that_worked(self):
        assert record_to_event(COMMAND_WORKED) == {
            "action": "command", "target": "curl", "result": "ok", "prompt_id": "abc1",
        }

    def test_command_that_failed(self):
        assert record_to_event(COMMAND_FAILED) == {
            "action": "command", "target": "curl", "result": "failed", "prompt_id": "abc1",
        }

    def test_powershell_command_is_recorded(self):
        assert record_to_event({**COMMAND_WORKED, "tool_name": "PowerShell"})["target"] == "curl"

    def test_command_that_has_not_finished_is_unknown(self):
        for response in [{"backgroundTaskId": "b1"}, {"interrupted": True}]:
            event = record_to_event({**COMMAND_WORKED, "tool_response": response})

            assert event["target"] == "unknown", response

    def test_command_that_never_started_is_unknown(self):
        for error in [
            "Exit code 127\n/usr/bin/bash: line 1: hunter2: command not found",
            "Exit code 1\nhunter2 : The term 'hunter2' is not recognized\n+ FullyQualifiedErrorId : CommandNotFoundException",
            "Exit code 1\nhunter2: The term 'hunter2' is not recognized as a name of a cmdlet, function, or program.",
            "Exit code 1\n/usr/bin/bash: line 1: cd: nosuchdir: No such file or directory",
        ]:
            event = record_to_event({**COMMAND_FAILED, "tool_input": {"command": "hunter2"}, "error": error})

            assert event["target"] == "unknown", error

    def test_shell_error_shown_by_a_program_that_cannot_run_tests_changes_nothing(self):
        record = {
            **COMMAND_WORKED, "tool_input": {"command": "git diff"},
            "tool_response": {"stdout": "+bash: line 1: hunter2: command not found"},
        }

        assert record_to_event(record)["target"] == "git"

    def test_part_of_a_chain_that_never_started_is_unknown(self):
        for response in [
            {"stdout": "a.py", "stderr": "/usr/bin/bash: line 1: hunter2: command not found"},
            {"stdout": "/usr/bin/bash: line 1: hunter2: command not found\na.py", "stderr": ""},
        ]:
            record = {**COMMAND_WORKED, "tool_input": {"command": "hunter2; ls"}, "tool_response": response}

            assert record_to_event(record)["target"] == "unknown", response


class TestTestRunToEvent(unittest.TestCase):
    failed_output = "Exit code 1\nhunter2 != hunter3\n===== 2 failed, 1 passed in 0.10s ====="

    def test_run_that_passed(self):
        record = {
            **COMMAND_WORKED, "tool_input": {"command": "python -m unittest"},
            "tool_response": {"stdout": "hunter2", "stderr": "Ran 5 tests in 0.001s\n\nOK"},
        }

        assert record_to_event(record) == {
            "action": "test", "target": "unittest", "result": "ok", "failures": 0, "prompt_id": "abc1",
        }

    def test_run_that_failed(self):
        record = {**COMMAND_FAILED, "tool_input": {"command": "pytest -k hunter2"}, "error": self.failed_output}

        assert record_to_event(record) == {
            "action": "test", "target": "pytest", "result": "failed", "failures": 2, "prompt_id": "abc1",
        }

    def test_summary_with_failures_wins_over_a_clean_exit(self):
        record = {
            **COMMAND_WORKED, "tool_input": {"command": "pytest"},
            "tool_response": {"stdout": "1 failed in 0.10s", "stderr": ""},
        }

        assert record_to_event(record)["result"] == "failed"

    def test_shell_error_inside_test_output_does_not_hide_the_run(self):
        error = "Exit code 1\nE  bash: line 1: hunter2: command not found\n1 failed in 0.10s"
        record = {**COMMAND_FAILED, "tool_input": {"command": "pytest"}, "error": error}

        assert record_to_event(record)["failures"] == 1

    def test_run_that_has_not_finished_is_unknown(self):
        for unfinished in [{"backgroundTaskId": "b1"}, {"interrupted": True}]:
            record = {
                **COMMAND_WORKED, "tool_input": {"command": "pytest"},
                "tool_response": {"stdout": "1 passed in 0.10s", **unfinished},
            }

            assert record_to_event(record)["target"] == "unknown", unfinished

    def test_result_of_a_chain_comes_from_the_summary(self):
        for record, output, result, failures in [
            (COMMAND_WORKED, "1 passed in 0.10s", "ok", 0),
            (COMMAND_WORKED, "2 failed, 1 passed in 0.10s", "failed", 2),
            (COMMAND_FAILED, "1 passed in 0.10s", "ok", 0),
            (COMMAND_FAILED, "2 failed, 1 passed in 0.10s", "failed", 2),
        ]:
            record = {
                **record, "tool_input": {"command": "pytest | tail -5"},
                "tool_response": {"stdout": output}, "error": "",
            }

            assert record_to_event(record) == {
                "action": "test", "target": "pytest", "result": result, "failures": failures, "prompt_id": "abc1",
            }, (record["hook_event_name"], output)

    def test_chain_without_one_clear_test_run_is_unknown(self):
        for command, output in [
            ("pytest a; pytest b", "1 passed in 0.10s\n1 failed in 0.10s"),
            ("pytest a && pytest missing", "1 passed in 0.10s\nERROR: file or directory not found: missing"),
            ("pytest | grep hunter2", ""),
            ("pytest; python -m unittest", "1 passed in 0.10s"),
        ]:
            record = {**COMMAND_WORKED, "tool_input": {"command": command}, "tool_response": {"stdout": output}}
            event = record_to_event(record)

            assert (event["action"], event["target"]) == ("command", "unknown"), command

    def test_unclear_run_is_unknown(self):
        no_summary = {**COMMAND_WORKED, "tool_input": {"command": "pytest -qq"}}
        passed_but_failed = {**COMMAND_FAILED, "tool_input": {"command": "pytest"}, "error": "1 passed in 0.10s"}

        for record in [no_summary, passed_but_failed]:
            event = record_to_event(record)

            assert (event["action"], event["target"]) == ("command", "unknown")


class TestPrivacy(unittest.TestCase):
    def saved_log(self, records):
        with tempfile.TemporaryDirectory() as home:
            for record in records:
                stdin = io.TextIOWrapper(io.BytesIO(json.dumps(record).encode("utf-8")))
                with patch("sys.stdin", stdin), patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                    main()
            path = os.path.join(home, ".cya", "abc.jsonl")
            if not os.path.exists(path):
                return ""
            with open(path, encoding="utf-8") as file:
                return file.read()

    def test_passwords_in_edits_are_not_saved(self):
        failed = {**EDITED, "hook_event_name": "PostToolUseFailure", "error": "could not find hunter2"}

        log = self.saved_log([EDITED, WROTE, failed])

        assert len(log.splitlines()) == 3
        assert "hunter2" not in log

    def test_passwords_in_commands_output_and_errors_are_not_saved(self):
        mistyped = {
            **COMMAND_FAILED, "tool_input": {"command": "hunter2"},
            "error": "Exit code 127\nbash: line 1: hunter2: command not found",
        }

        log = self.saved_log([COMMAND_WORKED, COMMAND_FAILED, mistyped])

        assert len(log.splitlines()) == 3
        assert "hunter2" not in log

    def test_passwords_in_test_runs_are_not_saved(self):
        record = {
            **COMMAND_FAILED, "tool_input": {"command": "pytest -k hunter2"},
            "error": "Exit code 1\nhunter2 != hunter3\n1 failed in 0.10s",
        }

        log = self.saved_log([record])

        assert "pytest" in log
        assert "hunter" not in log

    def test_passwords_in_any_part_of_a_chain_are_not_saved(self):
        commands = [
            "echo hunter2 | tail", "ls; curl -u me:hunter2 x", "PASSWORD=abc/hunter2 npm test; ls",
            "npm test > hunter2 | tail", "ls 'a; hunter2'", "ls\ncat <<EOF\nhunter2\nEOF", "pytest -k hunter2 | tail",
            "ls # a; hunter2", "curl.exe --% -H a=1;hunter2 x", "echo a,\nhunter2",
        ]

        log = self.saved_log([{**COMMAND_WORKED, "tool_input": {"command": command}} for command in commands])

        assert len(log.splitlines()) == len(commands)
        assert "hunter2" not in log

    def test_other_tools_are_not_saved(self):
        assert self.saved_log([{**WORKED, "tool_name": "Grep", "tool_input": {"pattern": "hunter2"}}]) == ""


class TestStop(unittest.TestCase):
    def run_hooks(self, records):
        with (
            tempfile.TemporaryDirectory() as home,
            patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}),
            patch("cya.notify.subprocess.Popen"),
        ):
            for record in records:
                stdin = io.TextIOWrapper(io.BytesIO(json.dumps(record).encode("utf-8")))
                output = io.StringIO()
                with patch("sys.stdin", stdin), contextlib.redirect_stdout(output):
                    main()
        return output.getvalue()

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

    def test_old_logs_are_deleted_after_the_report(self):
        with tempfile.TemporaryDirectory() as home:
            old = os.path.join(home, ".cya", "old.jsonl")
            os.makedirs(os.path.dirname(old))
            with open(old, "w", encoding="utf-8"):
                pass
            os.utime(old, (0, 0))
            stdin = io.TextIOWrapper(io.BytesIO(json.dumps(STOP).encode("utf-8")))

            with patch("sys.stdin", stdin), patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                with contextlib.redirect_stdout(io.StringIO()):
                    main()

            assert not os.path.exists(old)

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
