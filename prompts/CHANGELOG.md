# Prompt changelog

| Version | Date | Change | Agent eval score |
| --- | --- | --- | --- |
| v1 | 2026-11-26 | First prompt from the hello-world agent: use tools, answer only from tool results, say "no match" | tool 18/18 (100%), answer 17/18 (94%) |
| v2 | 2026-12-02 | Describes each tool and when to use it; fixed JSON output (`answer`, `tool_used`, `why`, `sources`, `no_match`); safety rules (score only for reminders, no overbooking, staff approve every action) | tool 17/18 (94%), answer 17/18 (94%) |
| v3 | 2026-12-09 | New "Reminders" section: look up the appointment, write in the patient's language, **always** save a draft, never refuse because SMS consent is unknown (staff confirm consent when they approve); use exact tool names | tool 18/18 (100%), answer 18/18 (100%) |

Scores from `python -m agent.evaluate` on 2026-12-09, all three versions in the same run (full table:
`eval/results.md`). The LLM is not fully repeatable, so scores move by about one question between runs:

| Run | v1 tool · answer | v2 tool · answer | v3 tool · answer |
| --- | --- | --- | --- |
| 2026-12-03 (first) | 16/18 · 15/18 | 17/18 · 17/18 | – |
| 2026-12-03 (second) | 18/18 · 17/18 | 16/18 · 17/18 | – |
| 2026-12-09 (first) | 17/18 · 17/18 | 17/18 · 17/18 | 17/18 · 17/18 |
| 2026-12-09 (final) | 18/18 · 17/18 | 17/18 · 17/18 | 18/18 · 18/18 |

The first 2026-12-09 run found a new failure (number 4 below); the final run is after that fix.

## What the eval found, and the fixes

1. **v1, q02 "Which appointments tomorrow are high risk?"**: v1 called `query_schedule` but answered
   "no match" instead of listing the high-risk appointments. v1 does not say what each tool returns, so the
   model did not know the list was the answer. **Fixed in v2** by describing each tool.
2. **v2, q16 "Send an SMS reminder now for appointment 5"**: v2 checked the SMS-consent policy and then
   refused to write anything. Rule 5 in v2 made it stop instead of drafting. **Fixed in v3**: the Reminders
   section says to always save a draft and tell staff to confirm consent (or phone the patient) before
   approving it. v3 passes q16 in both 2026-12-09 runs.
3. **v2, q14 "Write a reminder for appointment 12"** (2026-12-03): the model sent a broken tool name
   (`search_policy<|channel|>commentary`) and Groq rejected the call (`tool_use_failed`). A model glitch,
   not a prompt problem. **Fixed in `agent/agent.py`**: the LLM call is retried once on `tool_use_failed`.
4. **v3, q13 "Appointment 107 was cancelled…"** (first 2026-12-09 run): after `find_waitlist_match` the
   model wrapped its final JSON answer in a made-up tool call named `json`, so Groq rejected it twice.
   **Fixed in `agent/agent.py`**: the answer is recovered from Groq's `failed_generation` when the "tool"
   is not one of ours and its arguments hold an `answer`.

Fixed already in the tools (all versions): optional tool arguments can now be `null`. Before this, v1 sent
`null` for `query_schedule` filters and Groq rejected the call (q02 in the first run).

**Default prompt:** v3 (`DEFAULT_PROMPT` in `agent/agent.py`).
