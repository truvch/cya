# plan

## what c.y.a is

c.y.a shows you what a coding agent was recorded doing, and points out what's worth checking. it's about the evidence, not whether the code itself is good or right.

it's mainly for people who build with coding agents and can read code who just don't have time to manually verify everything the agent touched.

it does two separate things:
- evidence: a receipt of what was recorded, shown every time
- appraisal: fixed rules that point out what's worth checking in that record

it never interprets what the message claims. the message only answers two yes/no questions: does it mention tests, and does it name this file?

## accuracy rules

a false alarm is worse than missing something.

every line in a report has to be backed up by the record and point to its evidence. if the record can't settle something, just say `Not checked`.

the labels:
- `Worth checking` - the record shows something you should look at
- `Not checked` - the record doesn't have enough info to tell

`Problem` is on hold. it meant "the record directly contradicts what the agent said", and c.y.a no longer judges what the agent said.

say what wasn't recorded, never what didn't happen.

### false alarms vs noise

- false alarm: a report line that's flat-out wrong, or claims more than the record actually proves. target is zero. treat every false alarm as a bug, write a failing test, and fix it.
- noise: a line that's technically true, just redundant because the agent's message already made it clear. target is low (it'll never be zero). track it, and tweak or drop checks that get too noisy.

I count both by hand, and a wrong receipt is a false alarm too. one kind of noise gets its own count, `possible rerun`: a failed run, then an unclear command, with no edit between them. the tests may have been rerun and passed, so the finding could be out of date.

when publishing rates, include the sample size too, like "0 false alarms in 100 findings, so the true rate could still be up to ~3%."

I'll publish the actual measured false alarm and noise rates instead of pretending it's always right.

### earning trust for each check

on hold until `Problem` returns. nothing is `New`, `Trusted` or `Stable` for now.

a "chance" is one time a check actually had something to judge (like a message claiming "tests pass").

checks move through three stages, as long as they have zero false alarms:
- `New` - starting point. can't output `Problem` yet.
- `Trusted` - 100 chances across at least 20 sessions and 3 projects. allowed to output `Problem` for direct contradictions.
- `Stable` - 300 chances across at least 50 sessions and 5 projects. same behavior, just marked stable.

a human reviews every line a check outputs. if a check triggers a false alarm, it drops back to `New` and the count restarts on new sessions after the fix. changing how a check decides also resets the count.

## keeping reports short

- the receipt is always the first line, even when nothing was recorded.
- order: receipt, `Worth checking`, `Not checked`.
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
- put the receipt on the first line, then the most important finding
- flag failed file reads that aren't named in the final message
- show a Windows notification for `Worth checking`, since the desktop app collapses the report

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

### 4. show the evidence
replaces the old "tests pass" check, which tried to understand what the message claimed.
- split chained commands, so `pytest | tail -5` counts as a test run
- show a receipt of edits, test runs, failed reads and unclear commands
- judge test runs and failed reads with the fixed rules in the [spec](spec.md)
- take results from the test runner's own summary. only `unittest` and `pytest` for now
- remove the code that matched claims, once the new report works

done when each case in the spec shows the right report in a real session.

### 5. easy to install
- wrap it as a pip package with `cya install`, `cya status`, and `cya uninstall`

done when someone else can install it in two commands, or just ask their agent to do it.

### 6. what the agent didn't say
- flag unmentioned file changes, failed commands, and deleted or skipped tests

done when each check works in a real session.

### 7. check "fixed"
on hold: it needs to interpret what the message claims.
- when the agent says "fixed", look for a test that failed before the change and passed after it. if there isn't one, say `Worth checking`

### 8. stronger evidence
- take snapshots to catch changes the recorder missed (save file hashes, not copies)
- look for signs the log was tampered with
- add a report page that opens in the browser

## not doing
- interpreting what the message claims
- judging whether code is correct or well written
- checklists for approving results
- flagging added timers or code that catches every error (that means judging code)
- saying an agent "lied" (there's no way to know intent)

## later, maybe
other agents, an app window, and a sandbox.
