import ast
import os
import unittest

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = os.path.join(PROJECT, "cya", "core.py")


def imported_names(path):
    with open(path, encoding="utf-8") as file:
        tree = ast.parse(file.read())

    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                names.append(item.name)
        elif isinstance(node, ast.ImportFrom):
            for item in node.names:
                names.append(f"{node.module}.{item.name}")

    return names


class TestCoreBoundary(unittest.TestCase):
    def test_core_does_not_import_the_claude_code_adapter(self):
        for name in imported_names(CORE):
            assert "claude_code" not in name.split("."), (
                f"cya/core.py imports {name}, but the core must work with any agent. "
                "Move the code that needs it to cya/claude_code.py."
            )
