# architecture

how c.y.a is put together. for what it does and where it's going, check the [plan](plan.md).

## how the pieces fit

c.y.a keeps its own record of what the agent did, then compares that against the agent's final message.

```
agent works -> recorder -> log -> checker -> report
                                    ^
                              final message
```

the pieces:
- recorder (`cya/claude_code.py`) - turns Claude Code's hook events into c.y.a's event format, without judging anything. currently handles file reads, edits, commands and test runs.
- log (`~/.cya/<session_id>.jsonl`) - stores the events, one file per session. never stores file contents. built.
- checker (`cya/core.py`) - compares the log against the final message, without knowing which agent produced it. currently checks failed file reads and "all tests pass" claims.
- report (`cya/core.py`) - formats what was found and what wasn't checked, without hiding gaps. built, shown to the user through the Stop hook.
- Stop hook (`cya/claude_code.py`) - runs the check when the agent finishes and shows the report, doesn't make decisions itself. built.
- notification (`cya/notify.py`) - shows the first finding as a Windows notification, does nothing on other systems. sent as "C.Y.A" once `python -m cya install` has been run from a normal terminal. built.
- snapshots - catches file changes the recorder missed, without guessing how they happened. planned in step 8.

only the recorder and the Stop hook know anything about Claude Code. adding another agent later just means writing those two for it and leaving `cya/core.py` alone.

## how a read gets recorded

1. the agent calls the Read tool.
2. Claude Code runs `python -m cya.claude_code` and pipes the event JSON to stdin. this fires for both successful reads (`PostToolUse`) and failed ones (`PostToolUseFailure`).
3. the recorder appends one line to that session's log file.

since each hook invocation is a separate short-lived process, the log file is how they share state.

## event format

one JSON object per line:

```json
{"action": "read", "target": "C:\\work\\ana.pdf", "prompt_id": "abc1", "result": "ok"}
{"action": "edit", "target": "C:\\work\\test_a.py", "prompt_id": "abc1", "result": "ok", "facts": ["added a test skip"]}
{"action": "command", "target": "curl", "prompt_id": "abc1", "result": "failed"}
{"action": "command", "target": "unknown", "prompt_id": "abc1", "result": "ok"}
{"action": "test", "target": "pytest", "prompt_id": "abc1", "result": "failed", "failures": 2}
```

fields:
- `action` - what the agent did: `read`, `edit`, `command` or `test`
- `target` - the file, program or test tool
- `result` - `ok` or `failed`
- `prompt_id` - which user prompt it belongs to, or `null` if Claude Code didn't send one
- `facts` - simple facts about an edit, left out if there are none
- `failures` - how many tests failed, only for test runs

`unknown` means the command couldn't be parsed safely, didn't finish, never started, or was a test run without one clear summary.

order isn't stored as a field. new events just get appended, so line order is the order they were recorded, which can differ slightly when things happen at the same time. if a line is missing `action`, `target`, or `result` (or isn't valid JSON), it gets skipped and the report notes the line number.

the recorder looks at content only to find facts, program names and test results. the content itself never gets saved.

## how a check works

1. the agent finishes, and Claude Code runs `python -m cya.claude_code` with a `Stop` event on stdin. the event has the session id, the prompt id and the final message.
2. the Stop hook passes the log path, the message and the prompt id to `check_message`. if the prompt id or the message is missing, it says `Not checked` instead.
3. `check_message` returns the report as text.
4. the hook prints it as `systemMessage`, and Claude Code shows it to the user.

what `check_message` does with each read in this prompt:

- it worked: nothing to report
- it failed, and a later read of the same file worked: nothing to report
- it failed, and the message clearly says the file was read: `Worth checking`, or `Not checked` if a command ran after the failed read
- it failed, and the message names the file in any other way: nothing to report
- it failed otherwise: `Worth checking`

if the message clearly says all tests pass, `check_message` also compares that with the test runs, edits and commands in this prompt. the rules are in step 4 of the [plan](plan.md).

"later" means further down the log. damaged log lines and a missing log are reported as `Not checked`. the exact wording and the rules for matching file names are in the [spec](spec.md).

`check_task` is the older check, which compares the log against a list of expected files. it still works and has tests, but the Stop hook doesn't use it.

## what the recorder can't see

- files read through terminal commands
- anything a script does while running

because of that, the report shouldn't treat "not in the log" as proof that something didn't happen.

## privacy

the log has file paths, results, prompt ids, program names, test tools, failure counts and facts like "added a test skip". never file contents, command arguments, output or error messages. it's plain text stored locally outside the project, and nothing gets uploaded. logs untouched for 30 days are deleted when the agent finishes, and `python -m cya clear` deletes them all.

## agents hiding things

c.y.a is meant for agents that forget or leave stuff out, not adversarial ones trying to dodge it. the agent has the same file access as the user, so it could edit the log if it wanted to. step 8 will look for signs of tampering, though it can't guarantee anything. actually preventing that would take a sandbox, which isn't planned yet.

## still undecided

- how to snapshot files that git ignores
- which programs count as "can't run tests" (step 4)
