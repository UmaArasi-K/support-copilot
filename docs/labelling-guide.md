# Labelling guide

Label every row in `to_label.csv` by hand **before** running any model on it.

## Columns
- `topic`: one of `billing`, `account_access`, `bug`, `order_delivery`, `other`,
  or `not_support` for tweets that are not a support request (jokes, thanks, spam).
- `urgency`: `high`, `medium`, `low` (rules below). Always `low` for `not_support`.
- `multi_issue`: `yes` if the message has more than one distinct issue, else `no`.
- `notes`: anything unclear. Ambiguous rows are useful to look at later.

## Topic definitions
- `billing`: payments, charges, refunds, invoices, subscriptions, prices.
- `account_access`: login, passwords, locked or hacked accounts, verification codes.
- `bug`: app, website or service not working, errors, crashes, outages.
- `order_delivery`: placing, changing, tracking or cancelling an order; late, missing or wrong deliveries.
- `other`: complaints, feedback, questions, feature ideas, anything that fits none of the above.
- `not_support`: not a request for help (jokes, thanks, spam). A ticket in another language is
  still a support request: label it by its problem.

If one message fits two topics, see the multi-issue rule below.

## Urgency rules (same as the triage prompt)
Judge only the customer's impact and time pressure.
- **high**: money already lost or wrongly taken (double charge, refused refund, unauthorised
  charge); the product, service or account is completely unusable; a deadline today; or a
  safety risk (for example a device overheating); or the customer has already contacted
  support several times without a fix (many calls or visits, multiple earlier messages).
- **medium**: something is broken or wrong, but the impact is partial or there is a workaround;
  or a claim or request that needs action but is not time-critical. A single crash or one
  broken feature is medium.
- **low**: a question (how, why, status), a cosmetic issue, or a vague complaint with no clear ask.
  A question about payments or refunds is low.
- **Billing**: a confirmed money loss is high; a suspected but unconfirmed billing error is medium;
  a question about money is low.
- Not urgency: billing as a topic, a recurring issue (unless support already failed several times), an angry tone, or whether company policy
  allows a refund. Whether the docs can answer it is routing (RAG or escalate), not triage.

## Multi-issue tickets
Rate urgency by the most severe issue (high > medium > low), and choose the topic of that
same issue.

## Process tips
1. Label in one sitting without looking at model output.
2. Wait a day, re-label 20 random rows without looking at your first answers, and count
   how many changed. That is your own consistency; report it in the README. If you
   disagree with yourself often, the rules need tightening.
3. Expect many rows to be vague. Do not force a label: put the reason in `notes`.
4. Some brand-specific topics (flights, phones, games) will not fit the five topics.
   Use `other` and say so in your write-up. That is a real limitation of the schema.

## What to publish
The tweets belong to their authors and the dataset has its own terms (CC BY-NC-SA 4.0).
Keep every file with tweet text local. The repo holds tweet IDs and labels only:
`scripts/build_golden.py` writes `data/golden_tickets.jsonl` from the labelled CSV, and
`scripts/attach_text.py` adds the text back from your own `twcs.csv` into a git-ignored file.
Remove tweet text from any examples in the README, or paraphrase them.
