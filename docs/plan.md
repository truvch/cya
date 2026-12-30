# Plan

## What C.Y.A. is

C.Y.A. checks what a coding agent tells you against a record of what it did. It verifies evidence, not whether the code is correct.

**Main user:** someone who builds with coding agents and can read code, but doesn't have time to check everything the agent did.

It looks in both directions:

- **What the agent didn't say:** something in the record is missing from the final message.
- **What the agent can't back up:** something in the final message isn't supported by the record.

## Accuracy rule

A false alarm costs more than a miss.

- Every line in a report must be provable from the record, and show its evidence.
- If the record can't settle something, the report says "Not checked".

| Label | Meaning |
| --- | --- |
| Problem | The record directly contradicts the message |
| Worth checking | It happened, and we couldn't find it in the message |
| Not checked | The record can't settle it |

### False alarms and noise

- **False alarm:** a report line that is untrue, or claims more than the record proves.
- **Noise:** a line that is true, but tells the user something the message already made clear.

| | Target | What we do about it |
| --- | --- | --- |
| False alarm | Zero | Treat it as a bug: write a failing test, then fix it |
| Noise | Low, never zero | Measure it, and change or drop checks that make too much |

We publish the measured false alarm and noise rates. We never claim to be always right.

### When a check can be trusted

A **chance** is one time a check had something to judge, such as a message that says "tests pass".

| Stage | Needed, with zero false alarms | What it can say |
| --- | --- | --- |
| New | Nothing yet | "Worth checking" only |
| Trusted | 100 chances, from at least 20 sessions and 3 projects | "Problem", for direct contradictions |
| Stable | 300 chances, from at least 50 sessions and 5 projects | Same, and we call it stable |

- A person reviews every line the check reports.
- After a false alarm, the check goes back to New. The count restarts with new sessions once it's fixed.
- Changing how a check decides also restarts its count.
- We publish the count with the rate: "0 false alarms in 100 chances, so the true rate could be up to about 3%."

## Reports save time

- One line when there's nothing to look at, including what wasn't checked.
- Problems first, then "Worth checking", then "Not checked".
- Each finding points to its evidence, such as the file, command or test run.

## Steps

### 0. Update the docs

- Match the architecture doc to the code.
- Match the spec to this plan, and remove the checklist.
- Record decisions and reasons in `docs/decisions.md`.

### 1. Fix the known mistakes

- Capitals and relative paths cause false alarms.
- `joana.pdf` counts as a mention of `ana.pdf`.
- Reports say a file "was not read" when the record only shows that the Read tool failed or wasn't used.

### 2. First real report

- Show the report with the Stop hook's `systemMessage`. Tested on 31 December 2026: visible at once in the terminal, collapsed in the desktop app.
- Put the most important finding on the first line.
- Report failed file reads that the message doesn't name.

**Done when:** the damaged `dan.pdf` example works in a real session.

### 3. Privacy, before recording edits and commands

**Rule:** save the fact, never the content.

| Action | Saved | Never saved |
| --- | --- | --- |
| Read | File path, result | File contents |
| Edit | File path, result, and facts such as "added a test skip" | Old or new text |
| Test run | Test tool, result, number of failures | Full command, output |
| Other command | Program name such as `curl`, and result | Arguments, output |

- If a command can't be read safely, save it as `unknown`.
- Error messages aren't saved, because they can contain secrets too.
- Reports follow the same rule.
- Logs stay on the user's computer and are deleted after 30 days. `cya clear` deletes them sooner.
- Trust counts are kept separately, with no file names or commands.
- Tests use made-up logs, never real ones.

File paths are saved because the checks need them, and a path can be private too.

**Done when:** tests put fake passwords in edits, commands, outputs and error messages, and none of them reach the log or the report.

### 4. Check "tests pass"

Record test runs and edits, then compare them with the message.

| The record shows | Report |
| --- | --- |
| The last run failed | Problem |
| Files were edited after the last run | Worth checking |
| No test run was recorded | Worth checking |
| A run whose result isn't clear | Not checked |

- Like any new check, it only says "Worth checking" until it's Trusted.
- Only clear claims count, such as "all tests pass". "Tests should pass" and "all but two pass" don't.
- If separate test runs disagree, such as frontend and backend, say "Not checked" unless the message says which it means.
- Take the result from the test tool's own summary, not from whether the whole command succeeded. Start with `unittest` and `pytest`.
- When a Trusted check finds a Problem, send the agent back once to correct its message. The notice still shows C.Y.A.'s own text.

**Done when:** a false "all tests pass" is caught in a real session.

### 5. Easy to install

- Make a pip package with `cya install`, `cya status` and `cya uninstall`.

**Done when:** someone else can install it with two commands, or by asking their agent.

### 6. What the agent didn't say

- Record other commands.
- Report unmentioned file changes, failed commands, and deleted or skipped tests.

**Done when:** each check is Trusted or still marked New.

### 7. Check "fixed"

- Check "fixed" for a test that failed before the change and passed after it.

### 8. Stronger evidence

- Take snapshots, to catch changes the recorder misses. Save file fingerprints (hashes), not copies.
- Look for signs that the log was changed.
- Add a report page that opens in the browser.

## Not doing

- Judging whether code is correct or well written.
- Checklists for approving results.
- Claiming that an agent lied. We can't know what it intended.

## Later, maybe

Other agents, an app window, and a sandbox.
