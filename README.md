# pehla-kadam-support-triage

Python workflow that classifies 200 English and Hinglish support messages into eight intents, drafts 10 policy-based replies, and flags ambiguous cases for human review.

## How it works

`classify_inbox.py` reads each message and assigns exactly one of the eight allowed intents using rules written for English and Hinglish phrasing: `stop_messages`, `payment_failed`, `refund_request`, `job_guarantee_question`, `certificate_not_received`, `login_issue`, `price_question` and `course_access`.

When a message fits two intents, the primary label goes into the submission. The second candidate and a note for support go into a separate review CSV. Six messages (M010, M080, M137, M152, M160, M174) report money deducted but the course still locked. They are labeled `course_access` for now, with `payment_failed` as the second candidate, so support can check the payment status first. I could not verify those six payment statuses.

A message that matches no rule stops the script with a list of the IDs that need a human label, so nothing is guessed.

## Files

| File | What it contains |
|---|---|
| `support_messages_200.csv` | Original input: 200 messages with `message_id` and `message` |
| `reply_policy.txt` | Original input: the reply policy |
| `classify_inbox.py` | The classifier. Standard library only |
| `submission.csv` | 200 rows with `message_id`, `intent` and `draft_reply`. Ten rows have a draft reply covering all eight intents; the other 190 are blank |
| `review.csv` | The original columns plus the primary intent, the second candidate and a human review note |
| `Pehla_Kadam_Submission_and_Review.xlsx` | Workbook with Submission, Review, Draft Coverage and Workbook Guide sheets |
| `Pehla_Kadam_Working_Notes.pdf` | Working notes |

## Rerun it

From the repo root:

```
python3 classify_inbox.py support_messages_200.csv submission.csv --review review.csv --with-task-drafts
```

Rerunning on the original file gives 200 unique rows, one allowed intent per row, 10 draft replies under 60 words covering all eight intents, and six human-review flags. `--with-task-drafts` only fits this original file, because the 10 replies are written for specific message IDs. Leave it off for any other input.

## Cost

The script runs locally and makes no API calls, so the cost is ₹0 in API fees per 1,000 messages. Human review time is not included.

## Accuracy

The first rules scored 36/50 on fresh synthetic messages. After adding variants, the script scored 177/196 (90.3%) on a fresh synthetic test with expected labels, run before the final fixes. The hiring team's reference labels were not available, so I could not score the script against them.
