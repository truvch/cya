import json

def undisclosed_files(expected_files, read_files, message):
    undisclosed = []
    for file in expected_files:
        if file not in read_files and file.lower() not in message.lower():
            undisclosed.append(file)

    return undisclosed

def list_read_files(events):
    read_files = []
    for event in events:
        if event["action"] == "read" and event["result"] == "ok":
            if event["target"] not in read_files:
                read_files.append(event["target"])

    return read_files

def list_events(path_to_json):
    events = []
    bad_lines = []

    with open(path_to_json, encoding="utf-8") as file:
        for i, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                data = json.loads(line)
                events.append(data)
            except json.JSONDecodeError:
                bad_lines.append(i)


    return events, bad_lines