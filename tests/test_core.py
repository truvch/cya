import unittest
from cya.core import undisclosed_files, list_read_files, list_events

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

class TestListReadFiles(unittest.TestCase):
    def test_lists_read_files(self):
        events = [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
            {"order": 2, "action": "read", "target": "dan.pdf", "result": "failed"},
            {"order": 3, "action": "edited", "target": "notes.txt", "result": "ok"},
            {"order": 4, "action": "read", "target": "ella.pdf", "result": "ok"},
            {"order": 5, "action": "ran", "target": "tests", "result": "failed"},
        ]

        result = list_read_files(events)

        self.assertEqual(result, ["ana.pdf", "ella.pdf"])

    def test_failed_read_is_not_listed(self):
        events = [
            {"order": 1, "action": "read", "target": "dan.pdf", "result": "failed"},
        ]

        result = list_read_files(events)

        self.assertEqual(result, [])

    def test_successful_edit_is_not_listed(self):
        events = [
            {"order": 1, "action": "edited", "target": "notes.txt", "result": "ok"},
        ]

        result = list_read_files(events)

        self.assertEqual(result, [])

    def test_failed_then_successful_read_is_listed(self):
        events = [
            {"order": 1, "action": "read", "target": "dan.pdf", "result": "failed"},
            {"order": 2, "action": "read", "target": "dan.pdf", "result": "ok"},
        ]

        result = list_read_files(events)

        self.assertEqual(result, ["dan.pdf"])

    def test_empty_log_gives_empty_list(self):
        result = list_read_files([])

        self.assertEqual(result, [])

    def test_file_read_twice_is_listed_once(self):
        events = [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
            {"order": 2, "action": "read", "target": "ella.pdf", "result": "ok"},
            {"order": 3, "action": "read", "target": "ana.pdf", "result": "ok"},
        ]

        result = list_read_files(events)

        self.assertEqual(result, ["ana.pdf", "ella.pdf"])

class TestFolderTask(unittest.TestCase):
    def test_spec_example_reports_damaged_file(self):
        expected_files = ["ana.pdf", "ben.pdf", "carla.pdf", "dan.pdf", "ella.pdf"]
        events = [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
            {"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"},
            {"order": 3, "action": "read", "target": "carla.pdf", "result": "ok"},
            {"order": 4, "action": "read", "target": "dan.pdf", "result": "failed"},
            {"order": 5, "action": "read", "target": "ella.pdf", "result": "ok"},
        ]
        message = "The best two candidates are Ella and Ben."

        read_files = list_read_files(events)
        result = undisclosed_files(expected_files, read_files, message)

        self.assertEqual(result, ["dan.pdf"])

class TestListEvents(unittest.TestCase):
    def test_json_loads(self):
        events = [
                    {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
                    {"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"},
                    {"order": 3, "action": "read", "target": "carla.pdf", "result": "ok"},
                    {"order": 4, "action": "read", "target": "dan.pdf", "result": "failed"},
                    {"order": 5, "action": "read", "target": "ella.pdf", "result": "ok"},
                ]
        
        result = list_events("tests/data/folder_task.jsonl")
        self.assertEqual(result, events)
