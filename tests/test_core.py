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

    def test_read_file_with_capitals_is_ok(self):
        files = ["Dan.pdf"]
        read_files = ["Dan.pdf"]
        message = "hi!"
        
        result = undisclosed_files(files, read_files, message)
        
        self.assertEqual(result, [])

    def test_mentioned_with_different_capitals(self):
        files = ["R.pdf"]
        read_files = []
        message = "I couldn't open r.PDF"
        
        result = undisclosed_files(files, read_files, message)
        
        self.assertEqual(result, [])