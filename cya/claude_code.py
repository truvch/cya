def record_to_event(record):

    tool_input = record.get("tool_input", {})

    event = {}
    event["action"] = record.get("tool_name").lower()
    event["target"] = tool_input.get("file_path")
    if record.get("hook_event_name") == "PostToolUse": 
        event["result"] = "ok"
    else:
        event["result"] = "failed"

    return event