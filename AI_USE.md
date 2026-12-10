# AI use log

The course allows AI coding tools. Every member records what they used here, and we must be able to explain all code ourselves.

| Date | Member | Tool | What we used it for | What we checked or changed |
| --- | --- | --- | --- | --- |
| 2026-11-24 | Dev | Claude | Project plan, proposal draft, starter repo (FastAPI slice, React board, tests, CI, README) | Ran the tests and the app locally; reviewed every file before committing |
| 2026-12-02 | Pratik | Claude Code | Agent with 4 real API tools (agent/tools.py, agent/agent.py), prompts v1/v2 with JSON output, agent tests, eval tool names | Ran 4 live questions against the backend and checked tool choice and "no match"; ran pytest and ruff | 
| 2026-12-03 | Pratik | Claude Code | Eval script (agent/evaluate.py), answer checks for the 18 questions, null-argument tool fix, waitlist filter | Ran v1 vs v2 on all 18 questions twice; read the failures and wrote them up in prompts/CHANGELOG.md; ran pytest and ruff |
docs/mahir-ai-use-log
| 2026-12-09 | Mahir Vahora | ChatGPT | Help with React frontend pages, navigation, API integration, and debugging | Reviewed the code, tested frontend pages locally, and checked API responses; investigated the database schema error |
| 2026-12-09 | Pratik | Claude Code | Prompt v3, retry/recovery for Groq tool_use_failed, README agent sections | Ran the v1/v2/v3 eval twice against the live backend; read the q13 and q16 failures myself; ran pytest and ruff |
main

## One case where the AI was wrong and how we caught it

**Amal, no-show model threshold (2026-12-01).** Claude first picked the flag threshold by maximising F2 on the validation set, on the idea that missing a no-show costs more than an extra reminder. The metric looked fine (recall 0.94), but when we printed how many appointments that flags, it was 66% of the whole day. No front desk can call two thirds of its patients, so the "best" threshold was useless. We caught it by checking the flag rate next to precision and recall, not just the score being optimised. We changed the rule to "flag at most about 25% of appointments, then catch as many no-shows as possible", which gave a threshold of 0.35 (catches 41% of no-shows on test). The same session also put wrong cleaning counts in the README draft (10 "booked after" rows instead of 5 + five age-115 rows). We caught that by re-counting from the raw CSV before finishing.
