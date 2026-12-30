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
- recorder (`cya/claude_code.py`) - turns Claude Code's hook events into c.y.a's event format, without judging anything. currently only handles file reads.
- log (`~/.cya/<session_id>.jsonl`) - stores the events, one file per session. never stores file contents. built.
- checker (`cya/core.py`) - compares the log against the final message, without knowing which agent produced it. currently only checks for failed or missing reads.
- report (`cya/core.py`) - formats what was found and what wasn't checked, without hiding gaps. built, just not hooked up to show the user yet.
- Stop hook (`cya/claude_code.py`) - runs the check when the agent finishes, doesn't make decisions itself. planned in step 2.
- notification (`cya/notify.py`) - shows the first finding as a Windows notification, does nothing on other systems. planned in step 2.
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
```

fields:
- `action` - what the agent did (only `read` right now)
- `target` - the file it acted on
- `result` - `ok` or `failed`
- `prompt_id` - which user prompt it belongs to, or `null` if Claude Code didn't send one

order isn't stored as a field. new events just get appended, so line order is the order they were recorded, which can differ slightly when things happen at the same time. if a line is missing `action`, `target`, or `result` (or isn't valid JSON), it gets skipped and the report notes the line number.

planned (steps 3 and 4): edits, test runs, other commands, `unknown`, and simple facts like "added a test skip". checking for those facts is the only time the recorder looks at content, and the content itself never gets saved.

## how a check works

`check_task` takes the log path, a list of expected files, the final message, and an optional prompt id.

- read during this prompt: nothing to report
- read only in another prompt (and didn't fail in this one): adds a note. the code doesn't check which prompt came first
- not read, or every read during this prompt failed: reported, unless the message mentions the file's name
- no prompt id given: checks the whole log
- log file missing: returns "Nothing was checked: the log file was not found."

known bugs are listed in step 1 of the plan.

## what the recorder can't see

- files read through terminal commands
- anything a script does while running

because of that, the report shouldn't treat "not in the log" as proof that something didn't happen.

## privacy

right now, the log only has file paths, results, and prompt ids. no file contents and no error messages. it's plain text stored locally outside the project, nothing gets uploaded, and old logs aren't auto-deleted yet.

before recording edits and commands, the privacy rules in step 3 of the plan go in first.

## agents hiding things

c.y.a is meant for agents that forget or leave stuff out, not adversarial ones trying to dodge it. the agent has the same file access as the user, so it could edit the log if it wanted to. step 8 will look for signs of tampering, though it can't guarantee anything. actually preventing that would take a sandbox, which isn't planned yet.

## still undecided

- how to snapshot files that git ignores
- which programs count as "can't run tests" (step 4)
