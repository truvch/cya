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

LEADING_CD = r"""\s*cd\s+("[^"]*"|'[^']*'|[^\s;&|"']+)\s*(&&|;)"""
SPECIAL_CHARACTERS = r"[|&;<>()$`\r\n]"
PLAIN_NAME = r"[A-Za-z][\w.+-]*"

SEPARATORS = "|;\r\n"
UNSAFE_OUTSIDE_QUOTES = "(){}#"
UNSAFE_ANYWHERE = r"`|\$\(|<<|>\||@[\"']|\\[\"'|&;\r\n]|[\u2018-\u201f]"
LOOPS_AND_CONDITIONS = ("case", "for", "foreach", "function", "if", "select", "switch", "until", "while")

def may_run_tests(program):
    return program.lower() not in CANNOT_RUN_TESTS

def drop_leading_cd(command):
    return re.sub("^" + LEADING_CD, "", command)

def program_name(command):
    command = drop_leading_cd(command).strip()
    if not command or re.search(SPECIAL_CHARACTERS, command):
        return UNKNOWN

    first_word = command.split()[0]
    if first_word.startswith(('"', "'")):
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
