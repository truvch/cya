# C.Y.A - check your agent

can we really trust our agent with their results? according to the paper [Did Your Agent Tell You?](https://arxiv.org/pdf/2612.21511), agents failed to disclose 42% of deviations on easy tasks and 71% on challenging ones, on average. Also, telling agents to report deviations helped but didn't close the gap. 

basically, a coding agent can say "done!", while leaving out something important, like a file it couldn't open, tests that failed, or changes you didn't ask for.

c.y.a is my solution to that. it keeps its own record of what the agent did, compares it with the agent's last message, and tells you:

1. what the agent left out
2. what the agent said that the record doesn't back up

it checks evidence from a log of what the agent did, not whether the code is correct. 

the idea comes from [Did Your Agent Tell You?](https://arxiv.org/pdf/2612.21511), which measures how often agents leave deviations out of their messages.

**install:** run `pip install git+https://github.com/truvch/cya`, then `python -m cya install`. or ask your agent to do it. `python -m cya uninstall` disconnects it.

> early work in progress. right now it checks for failed file reads and "all tests pass" claims. see the [plan](docs/plan.md) for what's next.
