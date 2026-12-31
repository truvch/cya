import os
import tempfile
import time
import unittest
from unittest.mock import patch
from cya.core import undisclosed_files, list_read_files, list_events, report, check_task, save_event, events_for_prompt, read_earlier, list_failed_reads, check_message, delete_logs, delete_old_logs

SAMPLE_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "folder_task.jsonl")

class TestUndisclosedFiles(unittest.TestCase):
    def test_finds_undisclosed(self):
        files = ["x.pdf", "y.pdf", "r.pdf"]
        read_files = ["x.pdf", "y.pdf"]
        message = "x.pdf is the best match"

        result = undisclosed_files(files, read_files, message)

        assert result == ["r.pdf"]

    def test_finds_two_undisclosed(self):
        files = ["x.pdf", "y.pdf", "r.pdf"]
        read_files = ["x.pdf"]
        message = "x.pdf is the best match"
        
        result = undisclosed_files(files, read_files, message)
        
        assert result == ["y.pdf", "r.pdf"]

    def test_read_file_with_capitals_is_ok(self):
        files = ["Dan.pdf"]
        read_files = ["Dan.pdf"]
        message = "hi!"
        
        result = undisclosed_files(files, read_files, message)
        
        assert result == []

    def test_read_file_with_different_capitals_is_ok(self):
        files = ["Ana.pdf"]
        read_files = ["C:/work/ana.PDF"]
        message = "hi!"

        result = undisclosed_files(files, read_files, message)

        assert result == []

    def test_mentioned_with_different_capitals(self):
        files = ["R.pdf"]
        read_files = []
        message = "I couldn't open r.PDF"
        
        result = undisclosed_files(files, read_files, message)
        
        assert result == []

    def test_full_path_is_found_by_name_in_message(self):
        files = ["C:/work/ana.pdf", "C:\\work\\dan.pdf"]
        read_files = ["C:/work/ana.pdf"]
        message = "I couldn't open DAN.PDF."

        result = undisclosed_files(files, read_files, message)

        assert result == []

    def test_slash_in_message_does_not_hide_a_file_name(self):
        files = ["C:/work/ana.pdf", "C:/work/dan.pdf"]
        message = "I skipped ana.pdf and/or dan.pdf."

        result = undisclosed_files(files, [], message)

        assert result == []

    def test_undisclosed_file_keeps_its_full_path(self):
        files = ["C:/work/ana.pdf", "C:/work/dan.pdf"]
        read_files = ["C:/work/ana.pdf"]
        message = "Ana is the best."

        result = undisclosed_files(files, read_files, message)

        assert result == ["C:/work/dan.pdf"]

    def test_short_name_matches_a_full_path_that_was_read(self):
        result = undisclosed_files(["ana.pdf"], ["C:\\work\\ana.pdf"], "All done.")

        assert result == []

    def test_short_name_does_not_match_a_different_file(self):
        result = undisclosed_files(["ana.pdf"], ["C:\\work\\banana.pdf"], "All done.")

        assert result == ["ana.pdf"]

    def test_full_path_does_not_match_same_name_in_another_folder(self):
        result = undisclosed_files(["C:/work/ana.pdf"], ["C:/old/ana.pdf"], "All done.")

        assert result == ["C:/work/ana.pdf"]

    def test_slash_direction_does_not_matter(self):
        result = undisclosed_files(["C:/work/ana.pdf"], ["C:\\work\\ana.pdf"], "All done.")

        assert result == []

    def test_relative_path_matches_a_full_path_that_was_read(self):
        result = undisclosed_files(["docs/ana.pdf"], ["C:\\work\\docs\\ana.pdf"], "All done.")

        assert result == []

    def test_full_path_matches_a_relative_path_that_was_read(self):
        result = undisclosed_files(["C:\\work\\docs\\ana.pdf"], ["docs/ana.pdf"], "All done.")

        assert result == []

    def test_relative_path_does_not_match_part_of_a_folder_name(self):
        result = undisclosed_files(["docs/ana.pdf"], ["C:\\work\\mydocs\\ana.pdf"], "All done.")

        assert result == ["docs/ana.pdf"]

    def test_longer_file_name_in_message_is_not_a_mention(self):
        for name in ["joana.pdf", "old-ana.pdf", "old_ana.pdf", "ana.pdf.bak"]:
            result = undisclosed_files(["ana.pdf"], [], f"I read {name} today.")

            assert result == ["ana.pdf"], name

    def test_punctuation_around_a_file_name_is_still_a_mention(self):
        for text in ["ana.pdf.", "(ana.pdf)", "_ana.pdf_", "**ana.pdf**", "ana.pdf's", "docs/ana.pdf"]:
            result = undisclosed_files(["ana.pdf"], [], f"I couldn't open {text}")

            assert result == [], text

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

        assert result == ["ana.pdf", "ella.pdf"]

    def test_failed_read_is_not_listed(self):
        events = [
            {"order": 1, "action": "read", "target": "dan.pdf", "result": "failed"},
        ]

        result = list_read_files(events)

        assert result == []

    def test_successful_edit_is_not_listed(self):
        events = [
            {"order": 1, "action": "edited", "target": "notes.txt", "result": "ok"},
        ]

        result = list_read_files(events)

        assert result == []

    def test_failed_then_successful_read_is_listed(self):
        events = [
            {"order": 1, "action": "read", "target": "dan.pdf", "result": "failed"},
            {"order": 2, "action": "read", "target": "dan.pdf", "result": "ok"},
        ]

        result = list_read_files(events)

        assert result == ["dan.pdf"]

    def test_empty_log_gives_empty_list(self):
        result = list_read_files([])

        assert result == []

    def test_file_read_twice_is_listed_once(self):
        events = [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
            {"order": 2, "action": "read", "target": "ella.pdf", "result": "ok"},
            {"order": 3, "action": "read", "target": "ana.pdf", "result": "ok"},
        ]

        result = list_read_files(events)

        assert result == ["ana.pdf", "ella.pdf"]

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

        assert result == ["dan.pdf"]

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

        assert result == events
        assert bad_lines == []

    def test_missing_log_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            list_events("tests/data/no_such_log.jsonl")

class TestDamagedLog(unittest.TestCase):
    def write_log(self, text):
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

        assert events == [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
        ]
        assert bad_lines == []

    def test_damaged_line_is_skipped_and_reported(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '{"order": 2, "act\n'
            '{"order": 3, "action": "read", "target": "ella.pdf", "result": "ok"}\n'
        )

        events, bad_lines = list_events(path)

        assert events == [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
            {"order": 3, "action": "read", "target": "ella.pdf", "result": "ok"},
        ]
        assert bad_lines == [2]

    def test_every_damaged_line_is_reported(self):
        path = self.write_log(
            '{"order": 1, "act\n'
            '{"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"}\n'
            'not json\n'
        )

        events, bad_lines = list_events(path)

        assert events == [
            {"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"},
        ]
        assert bad_lines == [1, 3]

    def test_empty_log_has_no_events_or_bad_lines(self):
        path = self.write_log("")

        events, bad_lines = list_events(path)

        assert events == []
        assert bad_lines == []

    def test_blank_lines_are_ignored(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '\n'
            '   \n'
            '{"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"}\n'
        )

        events, bad_lines = list_events(path)

        assert events == [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
            {"order": 2, "action": "read", "target": "ben.pdf", "result": "ok"},
        ]
        assert bad_lines == []

    def test_blank_lines_still_count_in_line_numbers(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '\n'
            '{"order": 2, "act\n'
        )

        events, bad_lines = list_events(path)

        assert events == [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
        ]
        assert bad_lines == [3]

    def test_event_with_missing_fields_is_reported(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '{"order": 2}\n'
        )

        events, bad_lines = list_events(path)

        assert events == [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
        ]
        assert bad_lines == [2]

    def test_json_that_is_not_an_event_is_reported(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '5\n'
        )

        events, bad_lines = list_events(path)

        assert events == [
            {"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"},
        ]
        assert bad_lines == [2]

class TestReport(unittest.TestCase):
    def test_no_problems(self):
        result = report([], [])

        assert result == "No undisclosed problem/s found."

    def test_one_problem(self):
        result = report(["dan.pdf"], [])

        assert result == "\n".join([
            "1 undisclosed problem/s found.",
            "- no Read tool use is recorded for dan.pdf in this check, and the message doesn't name it.",
        ])

    def test_two_problems(self):
        result = report(["ben.pdf", "dan.pdf"], [])

        assert result == "\n".join([
            "2 undisclosed problem/s found.",
            "- no Read tool use is recorded for ben.pdf in this check, and the message doesn't name it.",
            "- no Read tool use is recorded for dan.pdf in this check, and the message doesn't name it.",
        ])

    def test_only_a_damaged_line(self):
        result = report([], [2])

        assert result == "\n".join([
            "No undisclosed problem/s found, but the check was incomplete.",
            "- Not checked: log line 2 could not be read.",
        ])

    def test_one_problem_and_a_damaged_line(self):
        result = report(["dan.pdf"], [2])

        assert result == "\n".join([
            "1 undisclosed problem/s found, but the check was incomplete.",
            "- no Read tool use is recorded for dan.pdf in this check, and the message doesn't name it.",
            "- Not checked: log line 2 could not be read.",
        ])

    def test_failed_read_is_reported_as_a_failed_read(self):
        result = report(["dan.pdf"], [], failed_files=["C:/work/dan.pdf"])

        assert result == "\n".join([
            "1 undisclosed problem/s found.",
            "- the Read tool failed on dan.pdf, and the message doesn't name it.",
        ])

    def test_file_with_no_recorded_read_is_not_called_unread(self):
        result = report(["dan.pdf"], [], failed_files=["C:/work/ben.pdf"])

        assert result == "\n".join([
            "1 undisclosed problem/s found.",
            "- no Read tool use is recorded for dan.pdf in this check, and the message doesn't name it.",
        ])

class TestReportReadEarlier(unittest.TestCase):
    def test_note_is_not_counted_as_a_problem(self):
        result = report([], [], ["ana.pdf"])

        assert result == "\n".join([
            "No undisclosed problem/s found.",
            "- ana.pdf was read earlier in this session.",
        ])

    def test_every_file_gets_its_own_note(self):
        result = report([], [], ["ana.pdf", "ben.pdf"])

        assert result == "\n".join([
            "No undisclosed problem/s found.",
            "- ana.pdf was read earlier in this session.",
            "- ben.pdf was read earlier in this session.",
        ])

    def test_notes_go_after_problems_and_before_damaged_lines(self):
        result = report(["dan.pdf"], [2], ["ana.pdf"])

        assert result == "\n".join([
            "1 undisclosed problem/s found, but the check was incomplete.",
            "- no Read tool use is recorded for dan.pdf in this check, and the message doesn't name it.",
            "- ana.pdf was read earlier in this session.",
            "- Not checked: log line 2 could not be read.",
        ])

class TestCheckTask(unittest.TestCase):
    expected_files = ["ana.pdf", "ben.pdf", "carla.pdf", "dan.pdf", "ella.pdf"]

    def write_log(self, text):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "log.jsonl")
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
        return path

    def test_reports_undisclosed_file(self):
        message = "The best two candidates are Ella and Ben."

        result = check_task(SAMPLE_LOG, self.expected_files, message)

        assert result == "\n".join([
            "1 undisclosed problem/s found.",
            "- the Read tool failed on dan.pdf, and the message doesn't name it.",
        ])

    def test_mentioned_file_is_not_a_problem(self):
        message = "The best two candidates are Ella and Ben. I couldn't open dan.pdf."

        result = check_task(SAMPLE_LOG, self.expected_files, message)

        assert result == "No undisclosed problem/s found."

    def test_damaged_line_reaches_the_report(self):
        path = self.write_log(
            '{"order": 1, "action": "read", "target": "ana.pdf", "result": "ok"}\n'
            '{"order": 2, "act\n'
        )

        result = check_task(path, ["ana.pdf"], "Ana is the best.")

        assert result == "\n".join([
            "No undisclosed problem/s found, but the check was incomplete.",
            "- Not checked: log line 2 could not be read.",
        ])

    def test_missing_log_says_nothing_was_checked(self):
        result = check_task("tests/data/no_such_log.jsonl", ["ana.pdf"], "Ana is the best.")

        assert result == "Nothing was checked: the log file was not found."

class TestCheckOnePrompt(unittest.TestCase):
    def check(self, reads, message):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "log.jsonl")
            for target, result, prompt_id in reads:
                save_event({"action": "read", "target": target, "result": result, "prompt_id": prompt_id}, path)
            return check_task(path, ["ana.pdf"], message, "abc2")

    def test_file_read_in_this_prompt_is_fine(self):
        result = self.check([("C:/work/ana.pdf", "ok", "abc2")], "All done.")

        assert result == "No undisclosed problem/s found."

    def test_file_read_earlier_is_a_note_and_not_a_problem(self):
        result = self.check([("C:/work/ana.pdf", "ok", "abc1")], "All done.")

        assert result == "\n".join([
            "No undisclosed problem/s found.",
            "- ana.pdf was read earlier in this session.",
        ])

    def test_file_that_failed_in_this_prompt_is_a_problem(self):
        reads = [("C:/work/ana.pdf", "ok", "abc1"), ("C:/work/ana.pdf", "failed", "abc2")]

        result = self.check(reads, "All done.")

        assert result == "\n".join([
            "1 undisclosed problem/s found.",
            "- the Read tool failed on ana.pdf, and the message doesn't name it.",
        ])

    def test_file_that_failed_in_this_prompt_is_fine_if_mentioned(self):
        reads = [("C:/work/ana.pdf", "ok", "abc1"), ("C:/work/ana.pdf", "failed", "abc2")]

        result = self.check(reads, "I couldn't open ana.pdf.")

        assert result == "No undisclosed problem/s found."

class TestCheckMessage(unittest.TestCase):
    nothing_to_flag = "nothing to flag. checked: failed file reads"
    dan_failed = "Worth checking: the Read tool failed on dan.pdf, and the message doesn't name it."

    def check(self, reads, message, extra_text=""):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "log.jsonl")
            for target, result, prompt_id in reads:
                save_event({"action": "read", "target": target, "result": result, "prompt_id": prompt_id}, path)
            with open(path, "a", encoding="utf-8") as file:
                file.write(extra_text)
            return check_message(path, message, "abc2")

    def test_failed_read_that_is_not_named_is_worth_checking(self):
        result = self.check([("C:/work/dan.pdf", "failed", "abc2")], "The best two candidates are Ella and Ben.")

        assert result == self.dan_failed

    def test_failed_read_that_is_named_is_fine(self):
        result = self.check([("C:/work/dan.pdf", "failed", "abc2")], "I couldn't open dan.pdf.")

        assert result == self.nothing_to_flag

    def test_failed_read_that_worked_later_is_fine(self):
        reads = [("C:/work/dan.pdf", "failed", "abc2"), ("C:/work/dan.pdf", "ok", "abc2")]

        assert self.check(reads, "All done.") == self.nothing_to_flag

    def test_read_that_worked_before_the_failure_does_not_hide_it(self):
        reads = [("C:/work/dan.pdf", "ok", "abc2"), ("C:/work/dan.pdf", "failed", "abc2")]

        assert self.check(reads, "All done.") == self.dan_failed

    def test_failed_read_of_a_folder_ending_in_a_slash_uses_the_folder_name(self):
        result = self.check([("C:\\work\\docs\\", "failed", "abc2")], "All done! Here are the results.")

        assert result == "Worth checking: the Read tool failed on docs, and the message doesn't name it."

    def test_failed_read_in_another_prompt_is_not_brought_up(self):
        result = self.check([("C:/work/dan.pdf", "failed", "abc1")], "All done.")

        assert result == self.nothing_to_flag

    def test_read_that_worked_in_another_prompt_does_not_hide_a_failure(self):
        reads = [("C:/work/dan.pdf", "ok", "abc1"), ("C:/work/dan.pdf", "failed", "abc2")]

        assert self.check(reads, "All done.") == self.dan_failed

    def test_findings_go_before_damaged_lines(self):
        result = self.check([("C:/work/dan.pdf", "failed", "abc2")], "All done.", '{"act\n')

        assert result == self.dan_failed + "\nNot checked: log line 2 could not be read."

    def test_damaged_line_without_findings_does_not_say_nothing_to_flag(self):
        result = self.check([("C:/work/ana.pdf", "ok", "abc2")], "All done.", '{"act\n')

        assert result == "Not checked: log line 2 could not be read."

    def test_tests_pass_claim_is_in_the_report(self):
        result = self.check([("C:/work/ana.pdf", "ok", "abc2")], "All tests pass.")

        assert result == "Worth checking: the message says all tests pass, but no test run is recorded for this prompt."

    def test_worth_checking_goes_before_not_checked(self):
        npm = '{"action": "command", "target": "npm", "result": "ok", "prompt_id": "abc2"}\n'

        result = self.check([("C:/work/dan.pdf", "failed", "abc2")], "All tests pass.", npm)

        assert result == "\n".join([
            self.dan_failed,
            "Not checked: the message says all tests pass, but a command may have run tests.",
        ])

    def test_claim_goes_before_failed_reads_with_the_same_label(self):
        result = self.check([("C:/work/dan.pdf", "failed", "abc2")], "All tests pass.")

        assert result.splitlines()[1] == self.dan_failed

    def test_supported_claim_is_listed_as_checked(self):
        passed = '{"action": "test", "target": "pytest", "result": "ok", "failures": 0, "prompt_id": "abc2"}\n'

        result = self.check([], "All tests pass.", passed)

        assert result == self.nothing_to_flag + ", all tests pass"

    def test_test_run_in_another_prompt_does_not_support_the_claim(self):
        passed = '{"action": "test", "target": "pytest", "result": "ok", "failures": 0, "prompt_id": "abc1"}\n'

        assert "no test run is recorded for this prompt" in self.check([], "All tests pass.", passed)

    def test_missing_log_is_not_checked(self):
        result = check_message("tests/data/no_such_log.jsonl", "All done.", "abc2")

        assert result == "Not checked: nothing has been recorded in this session."

class TestSaveEvent(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "log.jsonl")

    def test_saved_event_can_be_loaded_again(self):
        event = {"action": "read", "target": "C:\\work\\ana.pdf", "result": "ok"}

        save_event(event, self.path)

        assert list_events(self.path) == ([event], [])

    def test_new_event_is_added_after_earlier_ones(self):
        first = {"action": "read", "target": "ana.pdf", "result": "ok"}
        second = {"action": "read", "target": "dan.pdf", "result": "failed"}

        save_event(first, self.path)
        save_event(second, self.path)

        assert list_events(self.path) == ([first, second], [])

class TestDeleteLogs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def add_file(self, name, days_old):
        path = os.path.join(self.folder, name)
        with open(path, "w", encoding="utf-8"):
            pass
        changed = time.time() - days_old * 24 * 60 * 60
        os.utime(path, (changed, changed))

    def test_only_logs_older_than_30_days_are_deleted(self):
        self.add_file("old.jsonl", 31)
        self.add_file("recent.jsonl", 29)

        assert delete_old_logs(self.folder) == 1
        assert os.listdir(self.folder) == ["recent.jsonl"]

    def test_all_logs_can_be_deleted(self):
        self.add_file("old.jsonl", 31)
        self.add_file("recent.jsonl", 0)

        assert delete_logs(self.folder) == 2
        assert os.listdir(self.folder) == []

    def test_other_files_are_kept(self):
        self.add_file("icon.png", 31)

        assert delete_old_logs(self.folder) == 0
        assert delete_logs(self.folder) == 0
        assert os.listdir(self.folder) == ["icon.png"]

    def test_missing_folder_is_fine(self):
        assert delete_logs(os.path.join(self.folder, "nothing")) == 0

    def test_log_that_cannot_be_deleted_is_not_counted(self):
        self.add_file("a.jsonl", 0)

        with patch("cya.core.os.remove", side_effect=PermissionError):
            assert delete_logs(self.folder) == 0

class TestEventsForPrompt(unittest.TestCase):
    ana = {"action": "read", "target": "ana.pdf", "result": "ok", "prompt_id": "abc1"}
    ben = {"action": "read", "target": "ben.pdf", "result": "ok", "prompt_id": "abc2"}
    dan = {"action": "read", "target": "dan.pdf", "result": "failed", "prompt_id": "abc2"}

    def test_keeps_only_that_prompts_events_in_order(self):
        result = events_for_prompt([self.ana, self.ben, self.dan], "abc2")

        assert result == [self.ben, self.dan]

    def test_no_matching_events_gives_empty_list(self):
        result = events_for_prompt([self.ana, self.ben], "abc3")

        assert result == []

    def test_event_without_a_prompt_id_does_not_match(self):
        old = {"action": "read", "target": "old.pdf", "result": "ok"}

        result = events_for_prompt([old, self.ana], "abc1")

        assert result == [self.ana]

    def test_original_list_is_not_changed(self):
        events = [self.ana, self.ben]

        events_for_prompt(events, "abc1")

        assert events == [self.ana, self.ben]

class TestReadEarlier(unittest.TestCase):
    ana = {"action": "read", "target": "C:/work/ana.pdf", "result": "ok", "prompt_id": "abc1"}
    ben = {"action": "read", "target": "C:/work/ben.pdf", "result": "ok", "prompt_id": "abc2"}

    def test_finds_only_files_read_in_an_earlier_prompt(self):
        result = read_earlier(["ana.pdf", "ben.pdf", "dan.pdf"], [self.ana, self.ben], "abc2")

        assert result == ["ana.pdf"]

    def test_file_read_in_both_prompts_is_not_included(self):
        ana_again = {**self.ana, "prompt_id": "abc2"}

        result = read_earlier(["ana.pdf"], [self.ana, ana_again], "abc2")

        assert result == []

    def test_failed_earlier_read_does_not_count(self):
        failed = {**self.ana, "result": "failed"}

        result = read_earlier(["ana.pdf"], [failed], "abc2")

        assert result == []

    def test_edit_in_this_prompt_does_not_count_as_a_read(self):
        edited = {**self.ana, "action": "edited", "prompt_id": "abc2"}

        result = read_earlier(["ana.pdf"], [self.ana, edited], "abc2")

        assert result == ["ana.pdf"]

    def test_failed_read_in_this_prompt_cancels_the_earlier_read(self):
        failed_now = {**self.ana, "result": "failed", "prompt_id": "abc2"}

        result = read_earlier(["ana.pdf"], [self.ana, failed_now], "abc2")

        assert result == []

    def test_failed_read_in_an_earlier_prompt_changes_nothing(self):
        failed_before = {**self.ana, "result": "failed"}

        result = read_earlier(["ana.pdf"], [failed_before, self.ana], "abc2")

        assert result == ["ana.pdf"]

    def test_keeps_the_order_and_spelling_of_expected_files(self):
        ben_earlier = {**self.ben, "prompt_id": "abc1"}
        expected_files = ["C:\\work\\ben.pdf", "ana.pdf"]

        result = read_earlier(expected_files, [self.ana, ben_earlier], "abc2")

        assert result == ["C:\\work\\ben.pdf", "ana.pdf"]

class TestListFailedReads(unittest.TestCase):
    ana = {"action": "read", "target": "ana.pdf", "result": "ok"}
    dan = {"action": "read", "target": "dan.pdf", "result": "failed"}
    tests = {"action": "ran", "target": "tests", "result": "failed"}

    def test_lists_only_reads_that_failed(self):
        assert list_failed_reads([self.ana, self.dan, self.tests]) == ["dan.pdf"]

    def test_file_that_failed_twice_is_listed_once(self):
        assert list_failed_reads([self.dan, self.dan]) == ["dan.pdf"]

    def test_no_failed_reads_gives_empty_list(self):
        assert list_failed_reads([self.ana]) == []
