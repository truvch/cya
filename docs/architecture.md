# architecture

how c.y.a is built. for what it does and where it's going, read the [plan](plan.md).

## the big picture

c.y.a never relies on the agent's word. it keeps its own record, then compares it with the agent's final message.

```
agent works -> recorder -> log -> checker -> report
                                    ^
                              final message
```

| piece | its one job | what it must not do | where | status |
| --- | --- | --- | --- | --- |
| recorder | turn Claude Code's events into our event format | judge anything | `cya/claude_code.py` | file reads only |
| log | keep the events, one file per session | hold file contents | `~/.cya/<session_id>.jsonl` | built |
| checker | compare the log with the final message | know which agent was used | `cya/core.py` | failed or missing reads only |
| report | say what was found and what wasn't checked | hide gaps | `cya/core.py` | built, not shown to the user yet |
| Stop hook | run the check when the agent finishes | decide anything itself | `cya/claude_code.py` | planned, step 2 |
| snapshots | catch file changes the recorder missed | guess how a change happened | - | planned, step 8 |

only the recorder and the Stop hook know about Claude Code. supporting another agent means writing those two again and leaving the core alone.

## how a read gets recorded

1. the agent uses the Read tool.
2. Claude Code runs `python -m cya.claude_code` and sends it the details as JSON. this happens for reads that worked (`PostToolUse`) and reads that failed (`PostToolUseFailure`).
3. the recorder adds one line to that session's log.

each hook is a separate, short-lived program, so the log file is their shared memory.

## the event format

one JSON object per line:

```json
{"action": "read", "target": "C:\\work\\ana.pdf", "prompt_id": "abc1", "result": "ok"}
```

| field | meaning |
| --- | --- |
| `action` | what the agent did. only `read` for now |
| `target` | the file it was done to |
| `result` | `ok` or `failed` |
| `prompt_id` | which user prompt it belongs to. `null` if Claude Code didn't send one |

- order isn't saved as a field. new events go at the end, so the line order is the order they were recorded.
- a line without `action`, `target` and `result` can't be used, and the report says which line it was.

planned: edits, test runs, other commands and `unknown`, plus simple facts like "added a test skip" (steps 3 and 4). spotting those facts is the only reading of content the recorder does, and the content is never saved.

## how a check works

`check_task` takes the log, a list of expected files, the final message and a prompt id.

- read during this prompt: nothing to report
- read only in another prompt: a note
- not read, or only failed during this prompt: reported, unless the message has the file's name
- no prompt id: the whole log is checked
- no log file: "Nothing was checked"

known bugs are in step 1 of the plan.

## what the recorder can't see

- reads done through terminal commands
- anything a script does while it runs

the report must never treat "not in the log" as "didn't happen".

## privacy

now: the log has file paths, results and prompt ids. no contents, no error messages. it's plain text on the user's computer, outside the project, and nothing is uploaded. logs are never deleted automatically yet.

planned: the privacy rules in step 3 of the plan, before edits and commands are recorded.

## agents that hide things

c.y.a is built for agents that forget or leave things out, not ones that fight it. the agent has the same access as the user, so it could edit the log. step 8 looks for signs of that but can't rule it out. only a sandbox could, and that's not planned yet.

## still undecided

- how to snapshot files that git ignores
- which programs count as "can't run tests" (step 4)
