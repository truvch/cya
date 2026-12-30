# C.Y.A - check your agent

can we really trust our agent with their results? according to the paper [Did Your Agent Tell You?](https://arxiv.org/pdf/2612.21511), agents failed to disclose 42% of deviations on easy tasks and 71% on challenging ones, on average. Also, telling agents to report deviations helped but didn't close the gap. 

basically, a coding agent can say "done!", while leaving out something important, like a file it couldn't open, tests that failed, or changes you didn't ask for.

c.y.a is my solution to that. it keeps its own record of what the agent did, compares it with the agent's last message, and tells you:

1. what the agent left out
2. what the agent said that the record doesn't back up

it checks evidence, not whether the code is correct. the evidence is a log of what the agent did, written automatically after each action instead of by the agent itself:

- files it tried to read, and whether that worked
- files it edited (planned)
- tests it ran, and whether they passed (planned)
- other commands it ran, and whether they worked (planned)

the log stays on your computer and never includes what's inside your files. when it can't settle something, c.y.a says so instead of guessing.

the idea comes from [Did Your Agent Tell You?](https://arxiv.org/pdf/2612.21511), which measures how often agents leave deviations out of their messages.

> early work in progress. not ready to use yet. right now it only records file reads. see the [plan](docs/plan.md) for what's next.
