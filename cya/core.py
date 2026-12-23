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

def report(undisclosed_files, bad_line_num):

    # the report needs a heading
    # the heading needs the number of undisclosed files, and if there are bad lines

    num_of_undisclosed_files = len(undisclosed_files)
    if num_of_undisclosed_files == 0:
        num_of_undisclosed_files = "No"
    num_of_bad_lines = len(bad_line_num)

    # needs two messages, if there is a bad line or not

    complete_heading = ""

    heading_undisclosed = f"{num_of_undisclosed_files} undisclosed problem/s found"
    heading_with_bad_line = "but the check was incomplete."

    # now complete the heading

    bad_line_lines = []
    undisclosed_lines = []

    if num_of_bad_lines:
        complete_heading = heading_undisclosed + ", " + heading_with_bad_line
        for bad_lines in bad_line_num:
            bad_line = f"- Not checked: log line {bad_lines} could not be read."
            bad_line_lines.append(bad_line)
    else: 
        complete_heading = heading_undisclosed + "."

    if undisclosed_files:
        for undisclosed_file in undisclosed_files:
            undisclosed_line = f"- {undisclosed_file} was not read according to the log, and was not mentioned by the agent."
            undisclosed_lines.append(undisclosed_line)

    # now the lines. Undisclosed, not read, or both.
    all_lines = [complete_heading] + undisclosed_lines + bad_line_lines

    return "\n".join(all_lines)









    
