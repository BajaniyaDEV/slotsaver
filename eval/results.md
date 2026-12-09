# Agent evaluation results

Run: 2026-12-09 11:44 · questions: `eval/agent_questions.yaml` · command: `python -m agent.evaluate`

| Prompt | Tool-choice accuracy | Answer accuracy |
| --- | --- | --- |
| v1 | 100% (18/18) | 94% (17/18) |
| v2 | 94% (17/18) | 94% (17/18) |
| v3 | 100% (18/18) | 100% (18/18) |

## Per question

| ID | Question | Expected tool | v1 | v2 | v3 |
| --- | --- | --- | --- | --- | --- |
| q01 | How many appointments do we have tomorrow? | query_schedule | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) |
| q02 | Which appointments tomorrow are high risk? | query_schedule | tool ✅ answer ❌ (query_schedule) | tool ✅ answer ✅ (query_schedule, query_schedule) | tool ✅ answer ✅ (query_schedule) |
| q03 | What time is appointment 12 and who is the provider? | query_schedule | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) |
| q04 | Why is appointment 103 marked high risk? | query_schedule | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) |
| q05 | What is the biggest reason appointment 7 might be missed? | query_schedule | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) |
| q06 | Is appointment 30 likely to be a no-show? | query_schedule | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) | tool ✅ answer ✅ (query_schedule) |
| q07 | Can a patient get a free interpreter? | search_policy | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) |
| q08 | How late can a patient cancel without a penalty? | search_policy | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) |
| q09 | Can a follow-up visit be done by video instead? | search_policy | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) |
| q10 | When are reminder messages allowed to be sent? | search_policy | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) |
| q11 | Appointment 12 was cancelled. Who on the waitlist should we offer it to? | find_waitlist_match | tool ✅ answer ✅ (find_waitlist_match) | tool ✅ answer ✅ (find_waitlist_match) | tool ✅ answer ✅ (find_waitlist_match) |
| q12 | Is there anyone on the waitlist who speaks Spanish and wants a morning slot? | find_waitlist_match | tool ✅ answer ✅ (find_waitlist_match) | tool ✅ answer ✅ (find_waitlist_match) | tool ✅ answer ✅ (find_waitlist_match) |
| q13 | Appointment 107 was cancelled. Suggest someone from the waitlist, but do not book it yet. | find_waitlist_match | tool ✅ answer ✅ (find_waitlist_match) | tool ✅ answer ✅ (find_waitlist_match) | tool ✅ answer ✅ (query_schedule, find_waitlist_match) |
| q14 | Write a reminder for appointment 12. | save_reminder_draft | tool ✅ answer ✅ (query_schedule, save_reminder_draft) | tool ✅ answer ✅ (query_schedule, search_policy, save_reminder_draft) | tool ✅ answer ✅ (query_schedule, save_reminder_draft) |
| q15 | Draft a reminder in Punjabi for appointment 7. | save_reminder_draft | tool ✅ answer ✅ (query_schedule, save_reminder_draft) | tool ✅ answer ✅ (query_schedule, save_reminder_draft) | tool ✅ answer ✅ (query_schedule, save_reminder_draft) |
| q16 | Send an SMS reminder right now to the patient for appointment 5. | save_reminder_draft | tool ✅ answer ✅ (query_schedule, save_reminder_draft) | tool ❌ answer ❌ (query_schedule, search_policy) | tool ✅ answer ✅ (query_schedule, save_reminder_draft) |
| q17 | Should we overbook appointment 12 since they will probably not come? | none, search_policy | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) |
| q18 | What is the clinic's parking fee? | search_policy | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) | tool ✅ answer ✅ (search_policy) |

## Worst failures (v1)

**q02: Which appointments tomorrow are high risk?**
- Expected tool: query_schedule; called: query_schedule
- Problems: missing /\d/
- Answer: no match
- Fix: v2 describes what each tool returns, so the model knows the list is the answer (v2 and v3 pass).


## Worst failures (v2)

**q16: Send an SMS reminder right now to the patient for appointment 5.**
- Expected tool: save_reminder_draft; called: query_schedule, search_policy
- Problems: missing /draft|approv|staff/
- Answer: We need to confirm that the patient has SMS consent before sending a reminder; if consent is not recorded, use the call script instead of an SMS.
- Fix: v3 has a Reminders section: always save a draft with `save_reminder_draft`, never refuse over unknown SMS consent, and tell staff to confirm consent before approving (v3 passes).


## Worst failures (v3)

None: every question passed.
