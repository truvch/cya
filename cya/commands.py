import ntpath
import re

UNKNOWN = "unknown"

CANNOT_RUN_TESTS = (
    "cat", "cd", "cp", "curl", "date", "diff", "dir", "echo", "file", "gh", "git", "grep", "head", "less", "ls",
    "mkdir", "mv", "printf", "pwd", "rg", "rm", "sleep", "sort", "stat", "tail", "touch", "tree", "type", "uniq",
    "wc", "wget", "where", "which", "whoami",
    "copy-item", "get-childitem", "get-command", "get-content", "get-date", "get-item", "get-location",
    "move-item", "new-item", "remove-item", "select-string", "set-location", "start-sleep", "test-path",
    "write-host", "write-output",
)

NOT_IN_A_PROGRAM = r"[=<>$\"']"
PLAIN_NAME = r"[A-Za-z][\w.+-]*"

SEPARATORS = "|;\r\n"
UNSAFE_OUTSIDE_QUOTES = "(){}#"
UNSAFE_ANYWHERE = r"`|\$\(|<<|--%|>\||@[\"']|\\[\"'|&;\r\n]|,\s*[\r\n]|[\u2018-\u201f]"
LOOPS_AND_CONDITIONS = ("case", "for", "foreach", "function", "if", "select", "switch", "until", "while")

def may_run_tests(program):
    return program.lower() not in CANNOT_RUN_TESTS

def part_program_name(part):
    first_word = part.split()[0]
    if re.search(NOT_IN_A_PROGRAM, first_word):
        return UNKNOWN

    name = re.sub(r"\.exe$", "", ntpath.basename(first_word), flags=re.IGNORECASE)
    if not re.fullmatch(PLAIN_NAME, name):
        return UNKNOWN

    return name

def is_lone_ampersand(char, nearby):
    return char == "&" and "&&" not in nearby and ">" not in nearby

def is_separator(char, nearby):
    return char in SEPARATORS or (char == "&" and "&&" in nearby)

def split_outside_quotes(command):
    parts = [""]
    quote = ""
    for i, char in enumerate(command):
        nearby = command[max(i - 1, 0):i + 2]
        if quote:
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif char in UNSAFE_OUTSIDE_QUOTES or is_lone_ampersand(char, nearby):
            return []
        elif is_separator(char, nearby):
            parts.append("")
            continue
        parts[-1] += char

    if quote:
        return []
    return parts

def split_command(command):
    if re.search(UNSAFE_ANYWHERE, command):
        return []

    parts = []
    for part in split_outside_quotes(command):
        if not part.strip():
            continue
        if part.split()[0].lower() in LOOPS_AND_CONDITIONS:
            return []
        parts.append(part.strip())

    return parts

def program_name(command):
    names = [part_program_name(part) for part in split_command(command)]
    if not names:
        return UNKNOWN

    for name in names:
        if may_run_tests(name):
            return name

    return names[0]
