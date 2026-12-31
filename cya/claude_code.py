import json
import re
import sys
import os 

from cya.commands import UNKNOWN, may_run_tests, program_name, split_command
from cya.core import check_message, delete_old_logs, log_folder, save_event
from cya.notify import notify
from cya.runs import count_failures, find_test_tool

EDIT_TOOLS = ("Edit", "Write", "NotebookEdit")
COMMAND_TOOLS = ("Bash", "PowerShell")

NEVER_STARTED = r": command not found|CommandNotFoundException|The term .* is\s+not\s+recognized|: cd: "

TEST_SKIP = r"@(unittest\.)?skip(If|Unless)?\b|\.skipTest\(|pytest\.(mark\.)?skip(if)?\b"

def new_event(record, action, target):
    event = {}
    event["action"] = action
    event["target"] = target
    event["prompt_id"] = record.get("prompt_id")
    if record.get("hook_event_name") == "PostToolUse": 
        event["result"] = "ok"
    else:
        event["result"] = "failed"

    return event

def count_test_skips(text):
    return len(re.findall(TEST_SKIP, text or ""))

def added_test_skip(record):
    tool_input = record.get("tool_input", {})
    if record.get("tool_name") == "Write":
        old = record.get("tool_response", {}).get("originalFile")
        new = tool_input.get("content")
    else:
        old = tool_input.get("old_string")
        new = tool_input.get("new_string")

    return count_test_skips(new) > count_test_skips(old)

def edit_event(record):
    tool_input = record.get("tool_input", {})
    target = tool_input.get("file_path") or tool_input.get("notebook_path")

    event = new_event(record, "edit", target)
    if event["result"] == "ok" and str(target).endswith(".py") and added_test_skip(record):
        event["facts"] = ["added a test skip"]

    return event

def command_finished(record):
    response = record.get("tool_response", {})
    return not response.get("backgroundTaskId") and not response.get("interrupted")

def command_started(record):
    return not re.search(NEVER_STARTED, command_output(record))

def command_output(record):
    response = record.get("tool_response", {})
    parts = [response.get("stdout"), response.get("stderr"), record.get("error")]
    return "\n".join(part for part in parts if part)

def is_chain(record):
    command = record.get("tool_input", {}).get("command", "")
    return len(split_command(command)) > 1

def test_run_event(record, tool):
    event = new_event(record, "test", tool)
    failures = count_failures(tool, command_output(record))
    if failures is None:
        return new_event(record, "command", UNKNOWN)
    if failures == 0 and event["result"] == "failed" and not is_chain(record):
        return new_event(record, "command", UNKNOWN)

    event["failures"] = failures
    event["result"] = "failed" if failures else "ok"

    return event

def command_event(record):
    if not command_finished(record):
        return new_event(record, "command", UNKNOWN)

    command = record.get("tool_input", {}).get("command", "")
    test_tool = find_test_tool(command)
    if test_tool == UNKNOWN:
        return new_event(record, "command", UNKNOWN)
    if test_tool:
        return test_run_event(record, test_tool)

    program = program_name(command)
    if may_run_tests(program) and not command_started(record):
        return new_event(record, "command", UNKNOWN)

    return new_event(record, "command", program)

def record_to_event(record):
    tool_name = record.get("tool_name")

    if tool_name == "Read":
        return new_event(record, "read", record.get("tool_input", {}).get("file_path"))
    if tool_name in EDIT_TOOLS:
        return edit_event(record)
    if tool_name in COMMAND_TOOLS:
        return command_event(record)

    return None

def log_path(record):
    session_id = record["session_id"]
    return f"{log_folder()}/{session_id}.jsonl"

def stop_message(record):
    prompt_id = record.get("prompt_id")
    message = record.get("last_assistant_message")

    if not prompt_id:
        return "Not checked: Claude Code sent no prompt id."
    if message is None:
        return "Not checked: Claude Code sent no final message."

    return check_message(log_path(record), message, prompt_id)

def main():
    data = json.load(sys.stdin.buffer)
    if data.get("hook_event_name") == "Stop":
        report = stop_message(data)
        print(json.dumps({"systemMessage": report}))
        notify(report)
        delete_old_logs(log_folder())
        return

    event = record_to_event(data)
    if event is None:
        return

    path = log_path(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    save_event(event, path)

if __name__ == "__main__":
    main()