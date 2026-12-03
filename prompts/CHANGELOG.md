# Prompt changelog

| Version | Date | Change | Agent eval score |
| --- | --- | --- | --- |
| v1 | 2026-11-26 | First prompt from the hello-world agent: use tools, answer only from tool results, say "no match" | tool 18/18 (100%), answer 17/18 (94%) |
| v2 | 2026-12-02 | Describes each tool and when to use it; fixed JSON output (`answer`, `tool_used`, `why`, `sources`, `no_match`); safety rules (score only for reminders, no overbooking, staff approve every action) | tool 16/18 (89%), answer 17/18 (94%) |

Scores from `python -m agent.evaluate` on 2026-12-03 (full table: `eval/results.md`). The LLM is not fully
repeatable: an earlier run the same day gave v1 16/18 tool, 15/18 answer and v2 17/18, 17/18.

## What the eval found (to fix in v3)

1. **v1, q02 "Which appointments tomorrow are high risk?"**: v1 called `query_schedule` but answered
   "no match" instead of listing the high-risk appointments. v1 does not say what each tool returns, so the
   model did not know the list was the answer. v2 fixed this by describing each tool.
2. **v2, q16 "Send an SMS reminder now for appointment 5"**: v2 checked the SMS-consent policy and then
   refused to write anything. Rule 5 in v2 made it stop instead of drafting. Fix for v3: always save a draft
   and tell staff to confirm consent (or phone the patient) before approving it.
3. **v2, q14 "Write a reminder for appointment 12"**: the model sent a broken tool name
   (`search_policy<|channel|>commentary`) and Groq rejected the call. This is a model glitch, not a prompt
   problem. Fix: retry the LLM call once when Groq returns `tool_use_failed`.

Fixed already in the tools (both versions): optional tool arguments can now be `null`. Before this, v1 sent
`null` for `query_schedule` filters and Groq rejected the call (q02 in the first run).
