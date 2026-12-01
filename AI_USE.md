# AI use log

The course allows AI coding tools. Every member records what they used here, and we must be able to explain all code ourselves.

| Date | Member | Tool | What we used it for | What we checked or changed |
| --- | --- | --- | --- | --- |
| 2026-11-24 | Dev | Claude | Project plan, proposal draft, starter repo (FastAPI slice, React board, tests, CI, README) | Ran the tests and the app locally; reviewed every file before committing |
| 2026-12-01 | Amal | Claude Code | Data cleaning, features, training / evaluation / scoring scripts in `ml/`, ML tests, README Data / Evaluation / Explainability sections | Checked cleaning counts and every README number against the data; changed the threshold rule after seeing F2 flag 66% of appointments; ran pytest and ruff |
| 2026-11-30 | Jatin | Cursor | Backend tables (waitlist, reminders, action_log, policy_chunks), RAG over `data/policies/`, Slack dry-run + scheduler, new API routes and tests | Kept frontend / ml / prompts untouched; ran pytest; dry-run Slack when webhook is placeholder |

## One case where the AI was wrong and how we caught it

**Amal, no-show model threshold (2026-12-01).** Claude first picked the flag threshold by maximising F2 on the validation set, on the idea that missing a no-show costs more than an extra reminder. The metric looked fine (recall 0.94), but when we printed how many appointments that flags, it was 66% of the whole day. No front desk can call two thirds of its patients, so the "best" threshold was useless. We caught it by checking the flag rate next to precision and recall, not just the score being optimised. We changed the rule to "flag at most about 25% of appointments, then catch as many no-shows as possible", which gave a threshold of 0.35 (catches 41% of no-shows on test). The same session also put wrong cleaning counts in the README draft (10 "booked after" rows instead of 5 + five age-115 rows). We caught that by re-counting from the raw CSV before finishing.
