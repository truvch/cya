import unittest
from cya.commands import program_name


class TestProgramName(unittest.TestCase):
    def check(self, expected, commands):
        for command in commands:
            assert program_name(command) == expected, command

    def test_only_the_program_is_kept(self):
        self.check("curl", ["curl", "curl -u me:hunter2 https://example.com", "  curl 'hunter2 hunter2'"])

    def test_folder_and_exe_are_dropped(self):
        self.check("curl", ["/usr/bin/curl x", "C:/tools/curl.exe x", "C:\\tools\\curl.EXE x", "./curl x"])

    def test_powershell_command_is_kept(self):
        self.check("Get-Date", ["Get-Date -Format hunter2"])

    def test_leading_cd_is_ignored(self):
        self.check("npm", [
            "cd app && npm test", "cd app; npm test", 'cd "my hunter2 app" && npm test', "cd 'my app' && npm test",
        ])

    def test_cd_alone_is_kept(self):
        self.check("cd", ["cd app"])

    def test_chains_pipes_and_redirects_are_unknown(self):
        self.check("unknown", [
            "npm test && curl x", "npm test || true", "npm test; ls", "npm test | tail", "npm test > hunter2",
            "npm test 2>&1", "npm test &", "npm test\nls", "echo $(hunter2)", "echo `hunter2`", "echo $HUNTER2",
            "cd a && cd b && npm test",
        ])

    def test_first_word_that_is_not_a_plain_program_is_unknown(self):
        self.check("unknown", [
            "", "   ", "PASSWORD=hunter2 npm test", '"C:/my hunter2/app.exe" x', "'hunter2'", "hunter2!@", "123456",
            "cd app && ",
        ])
