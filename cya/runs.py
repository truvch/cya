import re

from cya.commands import UNKNOWN, part_program_name, split_command

PYTHON = r"python[\d.]*|py"
PYTHON_OPTION = r"-[WX]\s*\S+|-[\d.]+|-[bBdEiIOPqsSuvx]+"
TEST_MODULE = rf"\S+\s+(?:(?:{PYTHON_OPTION})\s+)*-m\s+(unittest|pytest)(?:\s|$)"

UNITTEST_RAN = r"^Ran (\d+) tests? in "
UNITTEST_SKIPPED = r"skipped=(\d+)"
UNITTEST_SUMMARY = r"^(?:OK|FAILED)(?: \(.*\))?$"
UNITTEST_FAILURES = r"(?:(?<!expected )failures|errors|unexpected successes)=(\d+)"

PYTEST_SUMMARY = r"^=*\s*\d+ [a-z]+(?:, \d+ [a-z ]+)* in [\d.]+s(?: \([\d:]+\))?\s*=*$"
PYTEST_FAILURES = r"(\d+) (?:failed|errors?)\b"

def part_test_tool(part):
    program = part_program_name(part)
    if program == "pytest":
        return "pytest"

    module = re.match(TEST_MODULE, part)
    if re.fullmatch(PYTHON, program) and module:
        return module.group(1)

    return ""

def find_test_tool(command):
    found = ""
    for part in split_command(command):
        tool = part_test_tool(part)
        if found and tool and tool != found:
            return UNKNOWN
        found = found or tool

    return found

def find_one(pattern, output):
    lines = []
    for line in output.splitlines():
        if re.search(pattern, line.strip()):
            lines.append(line)

    if len(lines) != 1:
        return ""
    return lines[0]

def add_up(pattern, summary):
    total = 0
    for number in re.findall(pattern, summary):
        total += int(number)
    return total

def count_failures(tool, output):
    if tool == "unittest":
        summary = find_one(UNITTEST_SUMMARY, output)
        ran = add_up(UNITTEST_RAN, find_one(UNITTEST_RAN, output).strip())
        skipped = add_up(UNITTEST_SKIPPED, summary)
        failures = add_up(UNITTEST_FAILURES, summary)
        if not summary or (not failures and ran <= skipped):
            return None
        return failures

    summary = find_one(PYTEST_SUMMARY, output)
    failures = add_up(PYTEST_FAILURES, summary)
    if not failures and " passed" not in summary:
        return None
    return failures
