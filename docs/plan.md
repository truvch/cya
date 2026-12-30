# plan

## what c.y.a is

c.y.a checks what a coding agent tells you against a record of what it actually did. it's primarily about checking evidence and not whether the code itself is good or right.

it's mainly for people who build with coding agents and can read code who just don't have time to manually verify everything the agent touched.

it checks in both directions:
- stuff the agent left out (it's in the record, missing from the final message)
- stuff the agent can't back up (it's in the final message, not supported by the record)

## accuracy rules

a false alarm is worse than missing something.

every line in a report has to be backed up by the record and point to its evidence. if the record can't settle something, just say `Not checked`.

the three labels:
- `Problem` - the record directly contradicts what the agent said
- `Worth checking` - the record and the message don't line up, but the record can't prove a contradiction
- `Not checked` - the record doesn't have enough info to tell

### false alarms vs noise

- false alarm: a report line that's flat-out wrong, or claims more than the record actually proves. target is zero. treat every false alarm as a bug, write a failing test, and fix it.
- noise: a line that's technically true, just redundant because the agent's message already made it clear. target is low (it'll never be zero). track it, and tweak or drop checks that get too noisy.

I'll publish the actual measured false alarm and noise rates instead of pretending it's always right.

### earning trust for each check

a "chance" is one time a check actually had something to judge (like a message claiming "tests pass").

checks move through three stages, as long as they have zero false alarms:
- `New` - starting point. can't output `Problem` yet.
- `Trusted` - 100 chances across at least 20 sessions and 3 projects. allowed to output `Problem` for direct contradictions.
- `Stable` - 300 chances across at least 50 sessions and 5 projects. same behavior, just marked stable.

a human reviews every line a check outputs. if a check triggers a false alarm, it drops back to `New` and the count restarts on new sessions after the fix. changing how a check decides also resets the count.

when publishing rates, include the sample size too, like "0 false alarms in 100 chances, so the true rate could still be up to ~3%."

## keeping reports short

- if there's nothing to flag, keep it to one line (still noting what wasn't checked).
- order: `Problem` first, then `Worth checking`, then `Not checked`.
- every finding should point to its evidence (the file, command, test run, etc.).

## steps

### 0. update the docs
- bring the architecture doc in line with the actual code
- update the spec to match this plan, and remove the checklist
- update the README to match this plan

### 1. fix the known bugs
- capitals and relative paths are causing false alarms
- `joana.pdf` gets matched as a mention of `ana.pdf`
- reports say a file "was not read" when all the record really shows is that the Read tool failed or wasn't used

### 2. first real report
- show the report using the Stop hook's `systemMessage` (tested Dec 31, 2026: shows up right away in the terminal, collapsed in the desktop app)
- put the most important finding on the first line
- flag failed file reads that aren't named in the final message
- show a Windows notification for `Problem` and `Worth checking`, since the desktop app collapses the report

done when the damaged `dan.pdf` case works in a real session.

### 3. privacy (before logging edits and commands)
basic rule: save the fact, never the content.

- Read: save file path + result. never file contents.
- Edit: save file path + result + facts like "added a test skip". never the old or new text.
- Test run: save test tool + result + failure count. never the full command or output.
- Other command: save program name (like `curl`) + result. never arguments or output.

a few more rules:
- if a command can't be parsed safely, log it as `unknown`
- don't save error messages either, since they can leak secrets
- reports follow the same rule
- logs stay local on the user's machine and auto-delete after 30 days (`cya clear` wipes them sooner)
- keep trust counts separate, with no file names or commands
- tests only use made-up logs, never real ones

file paths are still saved because the checks need them, even though paths themselves can be private.

done when tests stick fake passwords in edits, commands, outputs, and error messages, and none of them end up in the log or report.

### 4. check "tests pass"
log test runs, edits and other commands, then compare against the final message. use the first rule that matches:
- a command that could have run tests, but we can't tell, after the last recorded run (or with no recorded run) -> `Not checked`
- last run's result unclear -> `Not checked`
- files edited after the last run -> `Worth checking`
- last run failed -> `Problem`
- no test run recorded -> `Worth checking`

details:
- starts as `New` like any other check, so a `Problem` shows as `Worth checking` until it hits `Trusted`
- only count clear claims like "all tests pass", not hedging or partial ones like "tests should pass" or "all but two pass"
- if separate test runs disagree (like frontend vs backend), say `Not checked` unless the message says which one it means
- pull the result from the test runner's own summary, not just whether the command exited 0. start with `unittest` and `pytest`
- when a `Trusted` check finds a `Problem`, send the agent back once to fix its message. the notice still shows c.y.a's own text

done when a false "all tests pass" gets caught in a real session.

### 5. easy to install
- wrap it as a pip package with `cya install`, `cya status`, and `cya uninstall`

done when someone else can install it in two commands, or just ask their agent to do it.

### 6. what the agent didn't say
- flag unmentioned file changes, failed commands, and deleted or skipped tests

done when each check is `Trusted` or still marked `New`.

### 7. check "fixed"
- when the agent says "fixed", look for a test that failed before the change and passed after it. if there isn't one, say `Worth checking`

### 8. stronger evidence
- take snapshots to catch changes the recorder missed (save file hashes, not copies)
- look for signs the log was tampered with
- add a report page that opens in the browser

## not doing
- judging whether code is correct or well written
- checklists for approving results
- flagging added timers or code that catches every error (that means judging code)
- saying an agent "lied" (there's no way to know intent)

## later, maybe
other agents, an app window, and a sandbox.
