# C.Y.A - check your agent

can we really trust our agent with their results? according to the paper [Did Your Agent Tell You?](https://arxiv.org/pdf/2612.21511), agents failed to disclose 42% of deviations on easy tasks and 71% on challenging ones, on average. Also, telling agents to report deviations helped but didn't close the gap. 

basically, a coding agent can say "done!", while leaving out something important, like skipped files and tests, temporary fixes, etc. 

c.y.a is my solution to that, and it answers two questions at the end of a task: 

1. is the result accurate to what the user approved?
2. does the agent's last message match what really happened?

the idea comes from [Did Your Agent Tell You?](https://arxiv.org/pdf/2612.21511), which measures how often agents leave deviations out of their messages.

> early work in progress. not ready to use yet.
