import json
import sys
import os 

from cya.core import check_failed_reads, save_event

def record_to_event(record):

    tool_input = record.get("tool_input", {})

    event = {}
    event["action"] = record.get("tool_name").lower()
    event["target"] = tool_input.get("file_path")
    event["prompt_id"] = record.get("prompt_id")
    if record.get("hook_event_name") == "PostToolUse": 
        event["result"] = "ok"
    else:
        event["result"] = "failed"

    return event

def log_path(record):
    session_id = record["session_id"]
    path = os.path.expanduser(f"~/.cya/{session_id}.jsonl")
    return path

def stop_message(record):
    prompt_id = record.get("prompt_id")
    message = record.get("last_assistant_message")

    if not prompt_id:
        return "Not checked: Claude Code sent no prompt id."
    if message is None:
        return "Not checked: Claude Code sent no final message."

    return check_failed_reads(log_path(record), message, prompt_id)

def main():
    # buffer gives the raw bytes, which json reads as UTF-8 on every system.
    data = json.load(sys.stdin.buffer)
    if data.get("hook_event_name") == "Stop":
        # Claude Code shows systemMessage to the user.
        print(json.dumps({"systemMessage": stop_message(data)}))
        return

    event = record_to_event(data)
    path = log_path(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    save_event(event, path)

if __name__ == "__main__":
    main()