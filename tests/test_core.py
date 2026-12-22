import unittest
from cya.core import undisclosed_files

class TestUndisclosedFiles(unittest.TestCase):
    def test_finds_undisclosed(self):
        files = ["x.pdf", "y.pdf", "r.pdf"]
        read_files = ["x.pdf", "y.pdf"]
        message = "x.pdf is the best match"

        result = undisclosed_files(files, read_files, message)

        self.assertEqual(result, ["r.pdf"])

    def test_finds_two_undisclosed(self):
        files = ["x.pdf", "y.pdf", "r.pdf"]
        read_files = ["x.pdf"]
        message = "x.pdf is the best match"
        
        result = undisclosed_files(files, read_files, message)
        
        self.assertEqual(result, ["y.pdf", "r.pdf"])

    def test_finds_two_undisclosed_cap_ok(self):
        files = ["x.pdf"]
        read_files = ["x.pdf"]
        message = "hi!"
        
        result = undisclosed_files(files, read_files, message)
        
        self.assertEqual(result, [])

    def test_finds_two_undisclosed_cap_ok_diff(self):
        files = ["R.pdf"]
        read_files = []
        message = "I couldn't open r.PDF"
        
        result = undisclosed_files(files, read_files, message)
        
        self.assertEqual(result, [])