import json
import ntpath
import os
import re
import time

from cya.claims import FILE, find_tests_pass_claim, says_all_tests_pass, says_file_was_read
from cya.commands import may_run_tests

DAYS_TO_KEEP_LOGS = 30
SECONDS_PER_DAY = 24 * 60 * 60

LINK = r"\[[^\]\n]+\]\(([^)#\n]*)[^)\n]*\)"
FOLDERS = r"(?:[^\s`\"'()\[\]*]*[\\/])?"

def is_same_file(path, other_path):
    norm_path = ntpath.normpath(path).lower()
    norm_other = ntpath.normpath(other_path).lower()
    return (
        norm_path == norm_other
        or norm_path.endswith("\\" + norm_other)
        or norm_other.endswith("\\" + norm_path)
    )

def was_read(file, read_files):
    for read_file in read_files:
        if is_same_file(file, read_file):
            return True

    return False

def file_name(path):
    return ntpath.basename(ntpath.normpath(path))

def name_pattern(file):
    name = re.escape(file_name(file).lower())
    not_joined_before = r"(?<![a-z0-9])(?<![a-z0-9][-_.])"
    not_joined_after = r"(?![-_.]?[a-z0-9])"
    return not_joined_before + name + not_joined_after

def is_named(file, message):
    return re.search(name_pattern(file), message.lower()) is not None

def undisclosed_files(expected_files, read_files, message):
    undisclosed = []
    for file in expected_files:
        if not was_read(file, read_files) and not is_named(file, message):
            undisclosed.append(file)

    return undisclosed

def list_read_files(events):
    read_files = []
    for event in events:
        if event["action"] == "read" and event["result"] == "ok":
            if event["target"] not in read_files:
                read_files.append(event["target"])

    return read_files

def is_event(data):
    return (
        isinstance(data, dict)
        and "action" in data
        and "target" in data
        and "result" in data
    )

def list_events(path_to_json):
    events = []
    bad_lines = []

    with open(path_to_json, encoding="utf-8") as file:
        for i, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                data = json.loads(line)
                if is_event(data):
                    events.append(data)
                else:
                    bad_lines.append(i)
            except json.JSONDecodeError:
                bad_lines.append(i)


    return events, bad_lines

def report(undisclosed_files, bad_line_num, read_earlier=(), failed_files=()):

    num_of_undisclosed_files = len(undisclosed_files)
    if num_of_undisclosed_files == 0:
        num_of_undisclosed_files = "No"
    num_of_bad_lines = len(bad_line_num)

    complete_heading = ""

    heading_undisclosed = f"{num_of_undisclosed_files} undisclosed problem/s found"
    heading_with_bad_line = "but the check was incomplete."

    bad_line_lines = []
    undisclosed_lines = []
    read_earlier_lines = []

    if num_of_bad_lines:
        complete_heading = heading_undisclosed + ", " + heading_with_bad_line
        for bad_lines in bad_line_num:
            bad_line = f"- Not checked: log line {bad_lines} could not be read."
            bad_line_lines.append(bad_line)
    else: 
        complete_heading = heading_undisclosed + "."

    if undisclosed_files:
        for undisclosed_file in undisclosed_files:
            if was_read(undisclosed_file, failed_files):
                finding = f"the Read tool failed on {undisclosed_file}"
            else:
                finding = f"no Read tool use is recorded for {undisclosed_file} in this check"
            undisclosed_line = f"- {finding}, and the message doesn't name it."
            undisclosed_lines.append(undisclosed_line)

    if read_earlier:
        for file in read_earlier:
            read_earlier_line = f"- {file} was read earlier in this session."
            read_earlier_lines.append(read_earlier_line)


    all_lines = [complete_heading] + undisclosed_lines + read_earlier_lines + bad_line_lines

    return "\n".join(all_lines)

def check_task(path_to_json, list_of_files, message, prompt_id=""):
    try:
        full_events = list_events(path_to_json)

    except FileNotFoundError:
        report_message = "Nothing was checked: the log file was not found."
        return report_message

    events = full_events[0]
    bad_lines = full_events[1]
    files_read_earlier = []

    if prompt_id:
        files_read_earlier = read_earlier(list_of_files, events, prompt_id)
        events = events_for_prompt(events, prompt_id)

    files_to_check = []
    for file in list_of_files:
        if file not in files_read_earlier:
            files_to_check.append(file)

    read_files = list_read_files(events)
    list_of_undisclosed = undisclosed_files(files_to_check, read_files, message)

    report_message = report(list_of_undisclosed, bad_lines, files_read_earlier, list_failed_reads(events))
    return report_message

def save_event(event, path_to_log):
    
    with open(path_to_log, "a", encoding="utf-8") as file:
        file.write(f"{json.dumps(event)} \n")

def events_for_prompt(events, prompt_id):
    new_event = []
    for event in events:
        if event.get("prompt_id") == prompt_id:
            new_event.append(event)

    return new_event

def read_earlier(expected_files, events, prompt_id):
    files_read_earlier = []

    files_read = list_read_files(events)
    events_this_prompt = events_for_prompt(events, prompt_id)
    files_failed = list_failed_reads(events_this_prompt)
    files_read_this_prompt = list_read_files(events_this_prompt)

    for file in expected_files:
        if not was_read(file, files_read_this_prompt) and was_read(file, files_read) and not was_read(file, files_failed):
            files_read_earlier.append(file)

    return files_read_earlier

def list_failed_reads(events):
    failed_reads = []
    for event in events:
        if event.get("action") == "read" and event.get("result") == "failed":
            if event.get("target") not in failed_reads:
                failed_reads.append(event.get("target"))
    return failed_reads

def list_unresolved_reads(events):
    unresolved = []
    for i, event in enumerate(events, start=1):
        failed_files = list_failed_reads([event])
        read_later = list_read_files(events[i:])
        for file in failed_files:
            if not was_read(file, read_later) and file not in unresolved:
                unresolved.append(file)

    return unresolved

def unnamed_failed_reads(events, message):
    unnamed = []
    for file in list_unresolved_reads(events):
        if not is_named(file, message):
            unnamed.append(file)

    return unnamed

def mark_file(file, message):
    text = re.sub(LINK, r"\1", message.lower())

    def mark(mention):
        if is_same_file(mention.group(), file):
            return FILE
        return mention.group()

    return re.sub(FOLDERS + name_pattern(file), mark, text)

def same_name_was_read(file, events):
    for read_file in list_read_files(events):
        if file_name(read_file).lower() == file_name(file).lower():
            return True

    return False

def command_ran_after_failure(file, events):
    command_ran = False
    for event in events:
        if event["action"] in ("command", "test"):
            command_ran = True
        elif event["target"] in list_failed_reads([event]) and is_same_file(event["target"], file):
            command_ran = False

    return command_ran

def check_read_claims(events, message):
    lines = []
    for file in list_unresolved_reads(events):
        name = file_name(file)
        if "." not in name or same_name_was_read(file, events):
            continue
        if not says_file_was_read(mark_file(file, message)):
            continue

        if command_ran_after_failure(file, events):
            lines.append(
                f"Not checked: the message says {name} was read. "
                "the Read tool failed on it, but a later command may have read it."
            )
        else:
            lines.append(f"Worth checking: the message says {name} was read, but the Read tool failed on it.")

    return lines

def most_important_first(lines):
    ordered = []
    for label in ["Problem", "Worth checking", "Not checked"]:
        for line in lines:
            if line.startswith(label):
                ordered.append(line)

    return ordered

def check_message(path_to_log, message, prompt_id):
    try:
        events, bad_lines = list_events(path_to_log)
    except FileNotFoundError:
        return "Not checked: nothing has been recorded in this session."

    events = events_for_prompt(events, prompt_id)
    lines = []

    tests_pass_line = check_tests_pass(events, message)
    if tests_pass_line:
        lines.append(tests_pass_line)

    lines.extend(check_read_claims(events, message))

    for file in unnamed_failed_reads(events, message):
        lines.append(f"Worth checking: the Read tool failed on {file_name(file)}, and the message doesn't name it.")

    for bad_line in bad_lines:
        lines.append(f"Not checked: log line {bad_line} could not be read.")

    if not lines and says_all_tests_pass(message):
        return "nothing to flag. checked: failed file reads, all tests pass"
    if not lines:
        return "nothing to flag. checked: failed file reads"

    return "\n".join(most_important_first(lines))

def log_folder():
    return os.path.expanduser("~/.cya")

def list_logs(folder):
    if not os.path.isdir(folder):
        return []

    logs = []
    for name in os.listdir(folder):
        if name.endswith(".jsonl"):
            logs.append(os.path.join(folder, name))

    return logs

def delete_logs(folder, older_than_days=0):
    newest_to_delete = time.time() - older_than_days * SECONDS_PER_DAY
    deleted = 0
    for path in list_logs(folder):
        try:
            if older_than_days and os.path.getmtime(path) > newest_to_delete:
                continue
            os.remove(path)
            deleted += 1
        except OSError:
            continue

    return deleted

def delete_old_logs(folder):
    return delete_logs(folder, older_than_days=DAYS_TO_KEEP_LOGS)

def latest_test_runs(events):
    latest = {}
    for event in events:
        if event["action"] == "test":
            latest[event["target"]] = event

    return latest

def ignore_other_test_tools(events, claim):
    named = []
    for tool in latest_test_runs(events):
        if is_named(tool, claim):
            named.append(tool)

    if len(named) != 1:
        return events

    kept = []
    for event in events:
        if event["action"] != "test" or event["target"] == named[0]:
            kept.append(event)

    return kept

def events_after_last_test_run(events):
    after = []
    for event in events:
        if event["action"] == "test":
            after = []
        else:
            after.append(event)

    return after

def judge_test_runs(events):
    runs = latest_test_runs(events)
    after = events_after_last_test_run(events)

    for event in after:
        if event["action"] == "command" and may_run_tests(event["target"]):
            if runs:
                return "Not checked", "a later command may have run tests."
            return "Not checked", "a command may have run tests."

    if not runs:
        return "Worth checking", "no test run is recorded for this prompt."

    for event in after:
        if event["action"] == "edit" and event["result"] == "ok":
            return "Worth checking", f"{file_name(event['target'])} was edited after the last recorded run."

    results = [run["result"] for run in runs.values()]
    if "ok" in results and "failed" in results:
        return "Not checked", "the recorded test runs disagree."

    if "failed" in results:
        return "Worth checking", "the last recorded run failed.\n  evidence: " + describe_run(last_test_run(events))

    return "", ""

def last_test_run(events):
    last = None
    for event in events:
        if event["action"] == "test":
            last = event

    return last

def describe_run(run):
    failures = run["failures"]
    if failures == 1:
        return f"{run['target']}, 1 failure"
    return f"{run['target']}, {failures} failures"

def check_tests_pass(events, message):
    claim = find_tests_pass_claim(message)
    if not claim:
        return ""

    label, reason = judge_test_runs(ignore_other_test_tools(events, claim))
    if not label:
        return ""

    return f"{label}: the message says all tests pass, but {reason}"
