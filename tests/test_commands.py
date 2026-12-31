import unittest
from cya.commands import program_name, split_command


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

    def test_first_part_that_may_have_run_tests_is_kept(self):
        self.check("npm", [
            "npm test && curl x", "npm test || true", "npm test; ls", "npm test | tail", "npm test > hunter2",
            "npm test 2>&1", "npm test\nls", "cd a && cd b && npm test", "ls | npm test", "npm test; make test",
        ])

    def test_first_part_is_kept_when_none_could_run_tests(self):
        self.check("echo", ["echo hunter2 | tail", "echo $HUNTER2", "echo 'a; hunter2'; ls"])
        self.check("cd", ["cd app && ls", "cd app && "])

    def test_command_that_cannot_be_split_safely_is_unknown(self):
        self.check("unknown", [
            "npm test &", "echo $(hunter2)", "echo `hunter2`", "for f in a; do ls; done", "echo 'hunter2; ls",
            "cat <<EOF\nhunter2\nEOF",
        ])

    def test_path_in_a_setting_or_redirect_is_not_a_program(self):
        self.check("unknown", [
            "PASSWORD=abc/hunter2 npm test", 'PASSWORD="abc/hunter2 x" npm test', "$env:PASSWORD='abc/hunter2'; ls",
            "2>/tmp/hunter2 npm test", "npm>/tmp/hunter2", "$HOME/hunter2",
        ])

    def test_first_word_that_is_not_a_plain_program_is_unknown(self):
        self.check("unknown", [
            "", "   ", "PASSWORD=hunter2 npm test", '"C:/my hunter2/app.exe" x', "'hunter2'", "hunter2!@", "123456",
        ])


class TestSplitCommand(unittest.TestCase):
    def check_unsafe(self, commands):
        for command in commands:
            assert split_command(command) == [], command

    def test_separators_split_a_command(self):
        for separator in ["|", "||", "&&", ";", "\n", "\r\n"]:
            command = f"npm test{separator}curl x"

            assert split_command(command) == ["npm test", "curl x"], repr(separator)

    def test_every_part_is_kept_in_order(self):
        assert split_command("cd app && npm test | tail -5; ls") == ["cd app", "npm test", "tail -5", "ls"]

    def test_empty_parts_are_dropped(self):
        assert split_command("\nnpm test |\n  tail;\n") == ["npm test", "tail"]
        assert split_command("  ") == []

    def test_separators_inside_quotes_do_not_split(self):
        for command in ['echo "a; b"', "echo 'a && b | c'", 'echo "a\nb"', "echo \"it's; fine\"", "echo '\"; b'"]:
            assert split_command(command) == [command], command

    def test_redirects_stay_with_their_command(self):
        for redirect in ["2>&1", ">&2", "&> out.txt", "> out.txt", ">> out.txt", "2>/dev/null", "< in.txt"]:
            command = f"npm test {redirect}"

            assert split_command(command + " | tail") == [command, "tail"], redirect

    def test_variables_are_allowed(self):
        assert split_command('cd "$DIR" && ls $HOME') == ['cd "$DIR"', "ls $HOME"]

    def test_unclosed_quotes_are_unsafe(self):
        self.check_unsafe(['echo "a; b', "echo 'a; b", "echo it's; ls"])

    def test_commands_inside_commands_are_unsafe(self):
        self.check_unsafe(["echo $(ls)", 'echo "$(ls)"', "echo `ls`", "(cd app; ls)", "diff <(ls a) b", "& { ls; pwd }"])

    def test_loops_and_conditions_are_unsafe(self):
        self.check_unsafe([
            "for f in a b; do ls; done", "while true; do ls; done", "until ls; do pwd; done",
            "cd app; if ls; then pwd; fi", "foreach ($f in $files) { ls }", "If ($a) { ls }",
        ])

    def test_text_blocks_are_unsafe(self):
        self.check_unsafe(["cat <<EOF\nhunter2\nEOF", "cat <<'EOF'\nhunter2\nEOF", "echo @'\nhunter2\n'@", 'echo @"\nhunter2\n"@'])

    def test_comments_are_unsafe(self):
        self.check_unsafe(["ls # then; hunter2", "# hunter2\nls", "<# a; hunter2 #>"])

    def test_background_commands_are_unsafe(self):
        self.check_unsafe(["npm test &", "npm test & hunter2", "npm test |& hunter2"])

    def test_escaped_quotes_and_separators_are_unsafe(self):
        self.check_unsafe(['echo "a\\"; hunter2 \\" "', "echo a\\; hunter2", "curl -H \\\nhunter2"])

    def test_other_ways_to_hide_text_are_unsafe(self):
        self.check_unsafe(["npm test >| hunter2", "curl --% a;hunter2", "echo a,\nhunter2", "echo \u201ca; hunter2\u201d"])
