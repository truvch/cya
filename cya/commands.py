import ntpath
import re

UNKNOWN = "unknown"

LEADING_CD = r"""\s*cd\s+("[^"]*"|'[^']*'|[^\s;&|"']+)\s*(&&|;)"""
SPECIAL_CHARACTERS = r"[|&;<>()$`\r\n]"
PLAIN_NAME = r"[A-Za-z][\w.+-]*"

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
