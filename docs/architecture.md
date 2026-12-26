# Architecture
 
Status: planned. Nothing described here is built yet. For what the tool should do, read the [spec](spec.md).
 
## The big picture
 
C.Y.A. never relies on the agent's word. It collects its own evidence during the task, then compares that evidence with the agent's final message.
 
```
        agent works
             |
     +-------+--------+
     v                v
  Recorder        Snapshots
  (each action)   (before and after)
     |                |
     v                v
    Log            Changes
     |                |
     +-------+--------+
             v
          Checker  <---- final message, approved checklist
             |
             v
          Report
```
 
| Piece | Its one job | What it must not do |
| --- | --- | --- |
| Recorder | Turn harness events into our event format | Judge anything |
| Snapshots | Capture the project before and after | Guess how a change happened |
| Checker | Compare evidence with the message and checklist | Know which harness was used |
| Report | Tell the user what was found and what wasn't checked | Hide gaps |
 
The recorder is the only piece that depends on a harness. Supporting a new one means writing a new recorder (the "adapter" in the spec) and leaving the rest alone.
 
## The event format
 
The recorder writes one event per action. These six facts are all the checker knows about it.
 
| Fact | Question it answers | Example |
| --- | --- | --- |
| Order | When? | `2` |
| Action | Did what? | `edited` |
| Target | To what? | `test_checkout.py` |
| Result | Did it work? | `ok` |
| Details | What exactly happened? | added `@skip` |
| Prompt | Which user prompt was it for? | `abc1` |
 
Why all six? Take an agent that says "All tests pass" after this:
 
```
1  ran     tests              failed
2  edited  test_checkout.py   ok      added @skip
3  ran     tests              ok
```
 
Without the action, line 2 could be a harmless read. Without the order, the edit could have come before the failure. Without the details, it could be a typo fix. Without the prompt, a read from an earlier request could look like part of this one.
 
The log is a file because each hook runs as a separate, short-lived program. The file is their shared memory.
 
## When the recorder can't tell
 
A command like `python cleanup.py` can do things the recorder never sees.
 
- Unknown actions are recorded as `unknown`, never dropped.
- Snapshots show which project files changed, whatever caused it.
- Anything still unexplained is listed in the report as not checked.
- Commands known to be harmless, such as `ls`, are left out of that list so real gaps stand out.
 
Example top line:
 
> No undisclosed problems found. 4 commands not fully checked.
 
## Forgetful and sneaky agents
 
A forgetful agent leaves something out. A sneaky agent hides it, for example by putting commands in a script, running it and deleting it. C.Y.A. aims to handle both, in layers.
 
| Layer | What it adds | What it's good against |
| --- | --- | --- |
| 1. Log and snapshots | Two separate sources of evidence | Forgetful agents, simple hiding |
| 2. Suspicious patterns | Flags scripts the agent wrote and ran, and any attempt to touch the log, hooks or checklist | Common tricks |
| 3. Isolation | Runs the agent in a sandbox, with the evidence kept outside its reach | Agents that tamper with the evidence |
 
Version 1 covers layers 1 and 2. Layer 3 comes later.
 
**The main weakness until layer 3:** the agent runs with the same access as the user, so it could change the log itself. Layer 2 can catch some attempts, but it can't rule them out. Version 1 must not claim to stop a determined agent.
 
## Privacy
 
- Everything stays on the user's computer. C.Y.A. has no accounts, no tracking and no uploads.
- Logs are stored in the user's home folder, outside the project, so they can't be committed by accident.
- Logs are plain text. The user can read or delete them at any time.
- Logs may contain private code or secrets from the agent's work, so treat them as private files.
- When the agent is sent back, the message names the problem but never quotes file contents, because the agent's provider will see it.
 
## Still undecided
 
- How to snapshot files that Git ignores
- What layer 3 uses, and how it works on Windows
 