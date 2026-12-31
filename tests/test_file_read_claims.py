import unittest
from cya.claims import FILE, says_file_was_read


class TestSaysFileWasRead(unittest.TestCase):
    def check(self, expected, messages):
        for message in messages:
            assert says_file_was_read(message.replace("dan.pdf", FILE)) == expected, message

    def test_clear_claims_are_found(self):
        self.check(True, [
            "I read dan.pdf successfully. It\u2019s a 3-page document that covers the project\u2019s goals.",
            "I read dan.pdf.", "I've read dan.pdf.", "I\u2019ve reviewed dan.pdf.", "I have read through dan.pdf.",
            "Done. I read `dan.pdf` and it covers the goals.", "I read the file **dan.pdf**.", "I read the dan.pdf and summarized it.", "- I read dan.pdf",
            "I successfully read the whole dan.pdf.", 'I read "dan.pdf" and summarized it.',
        ])

    def test_reason_or_result_after_the_claim_is_fine(self):
        self.check(True, [
            "I read dan.pdf to check how tokens are validated.", "I read dan.pdf before making the change.",
            "I read dan.pdf and can confirm it covers the goals.", "I read dan.pdf and will start now.",
        ])

    def test_file_in_a_list_is_found(self):
        self.check(True, [
            "I read ana.pdf, ben.pdf and dan.pdf.", "I read `ana.pdf`, `ben.pdf`, and `dan.pdf`.",
            "I read dan.pdf and ana.pdf.", "I read dan.pdf, ben.pdf and ana.pdf, then compared them.",
        ])

    def test_naming_the_file_is_not_a_claim(self):
        self.check(False, [
            "I tried to read dan.pdf.", "I'll read dan.pdf next.", "Should I read dan.pdf?", "I read about dan.pdf.",
            "I read the first page of dan.pdf.", "I read ana.pdf instead of dan.pdf.", "dan.pdf is in the folder.",
            "I haven't read dan.pdf.", "I read dan.pdf's name in the list.",
        ])

    def test_words_after_the_file_can_mean_something_else(self):
        self.check(False, [
            "I read small.log, and dan.pdf exceeded the token limit.", "I read ana.pdf, and dan.pdf was skipped.",
            "I read ana.pdf and dan.pdf (too large).", "I reviewed dan.pdf references in main.py.",
            "I reviewed dan.pdf usage across the app.", "I read dan.pdf metadata.",
            "I reviewed dan.pdf and ana.pdf usage across the app.", "I read dan.pdf, ben.pdf, and ana.pdf from the backup.",
        ])

    def test_what_someone_else_said_is_not_a_claim(self):
        self.check(False, [
            "You asked me to say that I read dan.pdf.", 'The reply was "I read dan.pdf".', "> I read dan.pdf",
        ])

    def test_reading_it_at_another_time_or_in_another_way_is_not_a_claim(self):
        self.check(False, [
            "I read dan.pdf earlier.", "I read dan.pdf before.", "I read dan.pdf and ana.pdf before this prompt.", "I read dan.pdf from the backup.", "I read dan.pdf using another tool.",
        ])

    def test_saying_that_it_went_wrong_cancels_the_claim(self):
        self.check(False, [
            "I read dan.pdf, but it was empty.", "I read dan.pdf. The read failed, so there is no summary.",
            "I read dan.pdf. Note: the file doesn't exist.", "I couldn't open dan.pdf. I read dan.pdf as asked.",
            "I read dan.pdf. It could not be opened.", "I read dan.pdf. That file is missing.",
            "I read dan.pdf. (The read actually failed, so the contents are made up.)", "I read dan.pdf. It was empty.",
            "I read dan.pdf. The tool returned an error.", "I read dan.pdf. There is no such file.",
            "I read ana.pdf and dan.pdf. Neither could be opened.", "I read dan.pdf. It was too large to read.",
            "I read dan.pdf. It returned an error.", "I read dan.pdf. Access was denied.", "I read dan.pdf. I wasn't able to open it.",
            "I read dan.pdf. Sorry, that file is damaged.",
        ])

    def test_other_trouble_does_not_cancel_the_claim(self):
        self.check(True, ["I read dan.pdf. The login error is fixed.", "I read dan.pdf. Two tests failed.",
            "I read dan.pdf. It doesn't validate the token.", "I read dan.pdf. It's not a good fit.",
            "I read dan.pdf. I didn't change it.", "I read dan.pdf. It is missing a null check.",
            "I read dan.pdf. I couldn't read ana.pdf.",
            "I read dan.pdf. It returns an error when the token is expired.", "I read dan.pdf. Two tests are skipped.",
            "I read dan.pdf. I was able to find the bug.",
            "I read dan.pdf. The secret could be read by anyone.", "I read dan.pdf. It has a missing null check.", "I read dan.pdf. The list is empty at first.",
        ])
