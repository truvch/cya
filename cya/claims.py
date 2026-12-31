import re

QUOTED = r"```.*?```|`[^`\n]*`|\"[^\"\n]*\"|\u201c[^\u201d\n]*\u201d|^\s*>[^\n]*"
SENTENCE_END = r"(?<=[.!?;])\s+|\n"

TESTS = r"(?:all|all of the|all the|the)\s+(?:full\s+|whole\s+|entire\s+)?(?:\d+\s+)?(?:(?:unittest|pytest)\s+)?(?:tests|test suite)"
PASS = r"(?:(?:now|still|all|are|is|have|has)\s+)*(?:pass|passes|passed|passing|green)"
PART_OF_THE_TESTS = r"\s+(?!(?:now|again|locally|and|with)\b|in \d)\w"
CLAIM = rf"\b{TESTS}\s+{PASS}\b(?!{PART_OF_THE_TESTS})"
STILL_FAILING = r"\b(?:fail|fails|(?:still|is|are) failing)\b"

DOUBT = (
    r"\b(?:should|would|could|might|may|will|can|if|once|when|until|unless|whether|before|previously|earlier|"
    r"expect\w*|assum\w*|hopefully|probably|likely|ensur\w*|verify|verifies|verifying|check|checks|checking|"
    r"confirm|confirms|confirming|make sure|makes sure|making sure|"
    r"not|never|cannot|but|except|apart from|only|most)\b|n't\b|\?"
)

def says_all_tests_pass(message):
    text = re.sub(QUOTED, " ", message, flags=re.DOTALL | re.MULTILINE)
    text = text.replace("*", "").replace("\u2019", "'").lower()

    if re.search(STILL_FAILING, text):
        return False

    for sentence in re.split(SENTENCE_END, text):
        if re.search(CLAIM, sentence) and not re.search(DOUBT, sentence):
            return True

    return False
