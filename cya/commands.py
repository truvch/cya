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
