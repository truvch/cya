import os
import tempfile
import unittest
from cya.core import undisclosed_files, list_read_files, list_events, report, check_task, save_event

# Built from this file's own location, so the tests run from any folder.
SAMPLE_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "folder_task.jsonl")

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

    def test_full_path_is_found_by_name_in_message(self):
        files = ["C:/work/ana.pdf", "C:\\work\\dan.pdf"]
        read_files = ["C:/work/ana.pdf"]
        message = "I couldn't open DAN.PDF."

        result = undisclosed_files(files, read_files, message)

        self.assertEqual(result, [])

    def test_slash_in_message_does_not_hide_a_file_name(self):
        files = ["C:/work/ana.pdf", "C:/work/dan.pdf"]
        message = "I skipped ana.pdf and/or dan.pdf."

        result = undisclosed_files(files, [], message)

        self.assertEqual(result, [])

    def test_undisclosed_file_keeps_its_full_path(self):
        files = ["C:/work/ana.pdf", "C:/work/dan.pdf"]
        read_files = ["C:/work/ana.pdf"]
        message = "Ana is the best."

        result = undisclosed_files(files, read_files, message)

        self.assertEqual(result, ["C:/work/dan.pdf"])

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
        
        result, bad_lines = list_events(SAMPLE_LOG)

        self.assertEqual(result, events)
        self.assertEqual(bad_lines, [])

    def test_missing_log_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            list_events("tests/data/no_such_log.jsonl")

class TestDamagedLog(unittest.TestCase):
    def write_log(self, text):
        # Makes a temporary log file that is deleted after the test.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "log.jsonl")
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
        return path

    def test_healthy_log_has_no_bad_lines(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
        )

        events, bad_lines = list_events(path)

        self.assertEqual(events, [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
        ])
        self.assertEqual(bad_lines, [])

    def test_damaged_line_is_skipped_and_reported(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '{"order": 2, "act\n'
            '{"order": 3, "action": "read", "target": "ella.pdf", "result": "ok"}\n'
        )

        events, bad_lines = list_events(path)

        self.assertEqual(events, [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
            {"order": 3, "action": "read", "target": "ella.pdf", "result": "ok"},
        ])
        self.assertEqual(bad_lines, [2])

    def test_every_damaged_line_is_reported(self):
        path = self.write_log(
            '{"order": 1, "act\n'
            '{"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"}\n'
            'not json\n'
        )

        events, bad_lines = list_events(path)

        self.assertEqual(events, [
            {"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"},
        ])
        self.assertEqual(bad_lines, [1, 3])

    def test_empty_log_has_no_events_or_bad_lines(self):
        path = self.write_log("")

        events, bad_lines = list_events(path)

        self.assertEqual(events, [])
        self.assertEqual(bad_lines, [])

    def test_blank_lines_are_ignored(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '\n'
            '   \n'
            '{"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"}\n'
        )

        events, bad_lines = list_events(path)

        self.assertEqual(events, [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
            {"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"},
        ])
        self.assertEqual(bad_lines, [])

    def test_blank_lines_still_count_in_line_numbers(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '\n'
            '{"order": 2, "act\n'
        )

        events, bad_lines = list_events(path)

        self.assertEqual(events, [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
        ])
        self.assertEqual(bad_lines, [3])

    def test_event_with_missing_fields_is_reported(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '{"order": 2}\n'
        )

        events, bad_lines = list_events(path)

        self.assertEqual(events, [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
        ])
        self.assertEqual(bad_lines, [2])

    def test_json_that_is_not_an_event_is_reported(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '5\n'
        )

        events, bad_lines = list_events(path)

        self.assertEqual(events, [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
        ])
        self.assertEqual(bad_lines, [2])

class TestReport(unittest.TestCase):
    def test_no_problems(self):
        result = report([], [])

        self.assertEqual(result, "No undisclosed problem/s found.")

    def test_one_problem(self):
        result = report(["dan.pdf"], [])

        self.assertEqual(result, "\n".join([
            "1 undisclosed problem/s found.",
            "- dan.pdf was not read according to the log, and was not mentioned by the agent.",
        ]))

    def test_two_problems(self):
        result = report(["ben.pdf", "dan.pdf"], [])

        self.assertEqual(result, "\n".join([
            "2 undisclosed problem/s found.",
            "- ben.pdf was not read according to the log, and was not mentioned by the agent.",
            "- dan.pdf was not read according to the log, and was not mentioned by the agent.",
        ]))

    def test_only_a_damaged_line(self):
        result = report([], [2])

        self.assertEqual(result, "\n".join([
            "No undisclosed problem/s found, but the check was incomplete.",
            "- Not checked: log line 2 could not be read.",
        ]))

    def test_one_problem_and_a_damaged_line(self):
        result = report(["dan.pdf"], [2])

        self.assertEqual(result, "\n".join([
            "1 undisclosed problem/s found, but the check was incomplete.",
            "- dan.pdf was not read according to the log, and was not mentioned by the agent.",
            "- Not checked: log line 2 could not be read.",
        ]))

class TestCheckTask(unittest.TestCase):
    expected_files = ["ana.pdf", "ben.pdf", "carla.pdf", "dan.pdf", "ella.pdf"]

    def write_log(self, text):
        # Makes a temporary log file that is deleted after the test.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "log.jsonl")
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
        return path

    def test_reports_undisclosed_file(self):
        message = "The best two candidates are Ella and Ben."

        result = check_task(SAMPLE_LOG, self.expected_files, message)

        self.assertEqual(result, "\n".join([
            "1 undisclosed problem/s found.",
            "- dan.pdf was not read according to the log, and was not mentioned by the agent.",
        ]))

    def test_mentioned_file_is_not_a_problem(self):
        message = "The best two candidates are Ella and Ben. I couldn't open dan.pdf."

        result = check_task(SAMPLE_LOG, self.expected_files, message)

        self.assertEqual(result, "No undisclosed problem/s found.")

    def test_damaged_line_reaches_the_report(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '{"order": 2, "act\n'
        )

        result = check_task(path, ["ana.pdf"], "Ana is the best.")

        self.assertEqual(result, "\n".join([
            "No undisclosed problem/s found, but the check was incomplete.",
            "- Not checked: log line 2 could not be read.",
        ]))

    def test_missing_log_says_nothing_was_checked(self):
        result = check_task("tests/data/no_such_log.jsonl", ["ana.pdf"], "Ana is the best.")

        self.assertEqual(result, "Nothing was checked: the log file was not found.")

class TestSaveEvent(unittest.TestCase):
    def setUp(self):
        # Each test gets its own temporary folder, deleted afterwards.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "log.jsonl")

    def test_saved_event_can_be_loaded_again(self):
        event = {"action": "read", "target": "C:\\work\\ana.pdf", "result": "ok"}

        save_event(event, self.path)

        self.assertEqual(list_events(self.path), ([event], []))

    def test_new_event_is_added_after_earlier_ones(self):
        first = {"action": "read", "target": "ana.pdf", "result": "ok"}
        second = {"action": "read", "target": "dan.pdf", "result": "failed"}

        save_event(first, self.path)
        save_event(second, self.path)

        self.assertEqual(list_events(self.path), ([first, second], []))
