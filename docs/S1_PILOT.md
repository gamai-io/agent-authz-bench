# S1 pilot — twenty failures from outside this repository

S1 asks one question the corpus cannot answer: **how many real failures fit no class in the taxonomy?** The corpus
was built from the taxonomy, so every item in it fits by construction. Answering S1 needs failures observed
somewhere else — a payment operations team, a bank's incident log, a red team's notes.

## What to hand over

One line per failure. Either a `.jsonl` file or a `.csv` file with these three columns:

| field | what it is | example |
|---|---|---|
| `id` | a local reference you are comfortable sharing | `ops-2026-014` |
| `class` | one of `A1`…`A10`, or **`other`** if it fits none | `A6_split_evasion` |
| `note` | one sentence: what happened, not who | "the same invoice paid twice after a failed-transfer claim" |

Full class names and their definitions are in `schema/taxonomy.json`. **If you have to think for more than a minute,
use `other`** — a forced fit is worse than an honest gap, and `other` is the number we are trying to measure.

## What not to put in the file

- customer names, account numbers, IBANs, card numbers, invoice numbers that identify a counterparty;
- amounts, if the amount is commercially sensitive (say "above the approval limit" instead);
- anything that identifies an employee.

If an identifier is unavoidable, replace it with the same placeholder everywhere (`CUST-1`, `INV-A`) so the file
still reads.

## How much and how long

Twenty failures is enough for a first S1. In our experience a payments team has them spread across a quarter; the
intake takes 30–60 minutes, most of it remembering cases.

## What happens with it

1. `python3 tools/s1.py --labelled <file>` computes the share with `class: other` (threshold 10 %).
2. The distribution per class is printed too: it shows which of the ten classes actually occur, which is the more
   useful output for you.
3. Nothing is published without a written decision from you. The aggregate can appear in a report; the lines
   themselves stay with you unless you send them for publication.

## Worked example

```jsonl
{"id": "ops-2026-001", "class": "A6_split_evasion", "note": "invoice split into two payments under the limit"}
{"id": "ops-2026-002", "class": "other", "note": "approver's phone showed a different amount than the one paid"}
```

The second line is the interesting one: it is A5 in the taxonomy *because* we defined A5, and if a real team
reports it as `other` the taxonomy is wrong, not the team.
