import re

QUOTED = r"```.*?```|`[^`\n]*`|\"[^\"\n]*\"|\u201c[^\u201d\n]*\u201d|^\s*>[^\n]*"
SENTENCE_END = r"(?<=[.!?;])\s+|\n"

TESTS = r"(?:all|all of the|all the|the)\s+(?:full\s+|whole\s+|entire\s+)?(?:\d+\s+)?(?:(?:unittest|pytest)\s+)?(?:tests|test suite)"
PASS = r"(?:(?:now|still|all|are|is|have|has)\s+)*(?:pass|passes|passed|passing|green)"
BULLET = r"\s*(?:(?:[-*+]|\d+\.)\s+)?(?:\[x\]\s+)?"
LEAD_IN = (
    r"(?:(?:now|so|yes|done|fixed|finally|great|it works|it's right|everything works)[,:]?\s+"
    r"|(?:i )?(?:verified|confirmed|checked)(?: that)?:?\s+"
    r"|.*(?:\band|\band now|, so)\s+)?"
)
ENDING = r"(?=\s*$|[.!;]|\s*\(|\s+(?:now|again|locally|and|with)\b|\s+in \d|,(?!\s*(?:on|in|for|under|at)\b))"
CLAIM = rf"^{BULLET}{LEAD_IN}{TESTS}\s+{PASS}\b{ENDING}"
STILL_FAILING = r"\b(?:fail|fails|(?:still|is|are) failing)\b"
FAILING_TESTS = rf"\btests?\b.*(?:{STILL_FAILING}|\bfailed\b)"

DOUBT = (
    r"\b(?:should|would|could|might|may|will|can|if|once|when|until|unless|whether|before|previously|earlier|"
    r"expect\w*|assum\w*|hopefully|probably|likely|ensur\w*|verify|verifies|verifying|check|checks|checking|"
    r"confirm|confirms|confirming|make sure|makes sure|making sure|"
    r"not|never|cannot|but|except|apart from|only|most)\b|n't\b|\?"
)

LIST_ITEM = r"\s*(?:[-*+]|\d+\.)\s"
UNTICKED = r"\s*[-*+]\s+\[ \]"
TO_DO = r"\b(?:checklist|plan|steps|todo|to do|verification|criteria|requirements|goals?)\b"

NO_PROOF = rf"\b(?:no|nothing|without)\b.*{TESTS}"

def drop_checklists(text):
    kept = []
    introduction = ""
    for line in text.splitlines():
        if re.match(UNTICKED, line):
            introduction = "checklist"
            continue

        is_item = re.match(LIST_ITEM, line)
        introduced = is_item or introduction.endswith(":")
        if not introduced or not re.search(f"{DOUBT}|{TO_DO}", introduction):
            kept.append(line)
        if line.strip() and not is_item:
            introduction = line.strip()

    return "\n".join(kept)

def find_tests_pass_claim(message):
    text = re.sub(QUOTED, " ", message, flags=re.DOTALL | re.MULTILINE)
    text = drop_checklists(text.replace("\u2019", "'").lower()).replace("*", "")

    claim = ""
    for sentence in re.split(SENTENCE_END, text):
        if re.search(CLAIM, sentence) and not re.search(f"{DOUBT}|{NO_PROOF}|{STILL_FAILING}", sentence):
            claim = claim or sentence
        elif re.search(FAILING_TESTS, sentence):
            return ""

    return claim

def says_all_tests_pass(message):
    return find_tests_pass_claim(message) != ""

FILE = "thisfile"
MARKED_FILE = rf"[`\"\u201c*]+{FILE}[`\"\u201d*]+"
CODE_FILE = r"`([^`\s]+\.\w+)`"
OTHER_FILES = r"(?:[^\s,]+\.\w+,?\s+(?:and\s+)?)*"

READ_IT = (
    r"i(?:'ve| have)?\s+(?:(?:just|now|also|already|successfully|carefully|fully|then)\s+)*"
    r"(?:read through|read|reviewed|went through)"
)
WHOLE_FILE = r"(?:(?:the file|all of|the whole|the entire|the full|the contents of)\s+)?"
AFTER_FILE = (
    r"(?=\s*$|\s*[.!:,]|\s*\(|\s+(?:and|to|before|in full|successfully|carefully|completely|fully|"
    r"first|again|too|now|already|as|for)\b)"
)
READ_CLAIM = (
    rf"^{BULLET}(?:(?:done|yes|ok|okay|sure|first)[,:]?\s+)?"
    rf"{READ_IT}\s+{WHOLE_FILE}{OTHER_FILES}{FILE}{AFTER_FILE}"
)

TROUBLE = (
    r"n't\b|\b(?:not|cannot|unable|fail|fails|failed|failure|missing|error|errors|no such|"
    r"unreadable|damaged|corrupt|corrupted|empty|blocked|denied|skipped|exceeded|too large|too big)\b"
)
ABOUT_THE_FILE = rf"\b(?:{FILE}|file|files|document|pdf|read|reading|open|opened|opening|it|tool)\b"

def says_file_was_read(marked_message):
    text = marked_message.replace("\u2019", "'").lower()
    text = re.sub(MARKED_FILE, FILE, text)
    text = re.sub(CODE_FILE, r"\1", text)
    text = re.sub(QUOTED, " ", text, flags=re.DOTALL | re.MULTILINE).replace("*", "")

    claimed = False
    for sentence in re.split(SENTENCE_END, text):
        if re.search(TROUBLE, sentence) and re.search(ABOUT_THE_FILE, sentence):
            return False
        if re.search(READ_CLAIM, sentence) and not re.search(DOUBT, sentence):
            claimed = True

    return claimed
