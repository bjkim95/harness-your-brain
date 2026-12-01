If the topic is empty, show the list of built-in tutorials above and say the user can read one by typing `hyb tutorial <name>` in the chat or a terminal, or ask again with a research topic. Stop there.

If there is a topic, write a short walkthrough of one small task in that area, in the user's language:
- Pick a small, realistic task next to the topic, not the user's actual next task. The point is to show the shape of the lines, not to write the user's real prediction for them.
- Go in this order. (1) Before handing over: a `p:` line and an optional `o:` line. Show one weak example and one better example, and say in one sentence why the better one can be compared with the result. (2) When the agent makes a proposal: an `m:` line, and what the agent should answer (only what is wrong or missing). (3) When the result arrives: a short sample report in hyb's order (verdict; evidence with where to open it and its source; decisions made for the user; unchecked), then a `u:` line: the one limit of this result the user accepts, in their own words, which need not come from the agent's list. (4) In a hurry: an `s:` line with a reason.
- Mark every sample line as an example. Say plainly that real lines are written by the user, and that nothing in this answer is recorded.
- End with how to try it for real: put `p:` on the first line of the next real task, or practise in a throwaway folder made by `hyb tutorial --sandbox`.
- Keep it under 40 lines. Do not run any other command.
