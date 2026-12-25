# Can the first MiniLM spot a change of mind?

## Results on the OPPO Find N5

The first stage improved. The current verifier still loses almost every correct switch. Keep this experimental.

| Route | Correct switches /256 | Wrong switches /256 | Unwanted after cancellation /352 | Correct reinstatements /96 | Ordinary correct /256 | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Original first stage | 19 | 114 | 176 | 15 | 122 | 4.32 / 7.15 |
| Tuned first stage | 103 | 53 | 56 | 22 | 141 | 4.35 / 7.48 |
| Tuned repeat | 96 | 54 | 63 | 21 | 141 | — |
| Previous two-stage | 2 | 17 | 50 | 8 | 122 | 5.31 / 39.30 |
| Tuned two-stage | 1 | 13 | 19 | 17 | 141 | 4.79 / 40.56 |
| Tuned two-stage repeat | 0 | 12 | 24 | 16 | 141 | — |

The revision head identified 754 of 960 revisions. It mislabeled 0 of 256 ordinary and 6 of 128 unchanged two-reading requests. The broader flag covered 937 revisions before checking whether the first stage approved a tool. Training just the head caught 714 revisions but left 84 unwanted proposals in the two-stage system.

Of 103 correct switches, verification sent 98 to fallback, changed four to a wrong reading and retained one. It also blocked 44 of 53 wrong switches. Bypassing verification would expose too many wrong readings. The cancellation error rate fell by 8.8 percentage points versus the previous two-stage system (paired 95% interval for the reduction 3.4 to 14.8). Unchanged two-reading requests fell from 84 correct to 77 of 128. Excluding the corrected scenario, the first stage still improved from 18 to 87 correct switches out of 240 and verification still left just one. Unwanted cancellation proposals fell from 48 to 17 of 336.

The unchanged regex baseline routed none of the 256 ordinary rephrasings. TF-IDF chose the right tool on 74 and proposed a tool after 60 cancellations. The updated two-stage system chose the right tool on 143 and the right field on 141. These deliberately varied phrasings do not estimate everyday coverage.

## How the two stages work

The first model proposes one of eight battery or storage readings or passes the question back to the regular assistant. It now also classifies the question as ordinary, competing or multi-step, or revised. We combine the last two probabilities to decide whether an approved proposal needs a second opinion. The second model independently evaluates each possible reading. It can change the field within an approved tool or reject the proposal. It cannot rescue a request the first stage passed over. All proposals in this experiment were simulated.

## Training and test design

On the DGX Spark GB10 we continued from the same earlier ranker for three epochs on 15,070 distinct generated prompts, including 3,650 explicitly marked revisions. Seeds 125 and 218 updated all six MiniLM layers plus the task and revision heads. A seed 125 control trained just the new head with the original encoder and task weights fixed. This tests joint training as a package. Older competing examples can contain implicit corrections, so the revision class has imperfect labels.

We kept the existing execution policy and cancellation verifier fixed. We calibrated the extra check on 113 previously accepted ordinary questions, with 11 above each new cutoff. We froze the models, protocol and thresholds before writing this test. No routing regex was added.

The Find N5 received 1,408 shuffled questions without labels. Each of 16 new two-reading scenarios has eight field pairs in both orders and three endings. Twelve more scenarios pair reinstatements with withdrawals for all eight fields. Controls cover ordinary requests with and without typos, requests that mention a second reading without revising the first, and questions that require fallback. Normalized matches and character trigram similarity at or above 0.85 were excluded against the screened corpus. All groups passed. One author generated the examples and labels. The wording is new but scenarios share structure and field names. These are single messages, not corrections across chat turns.

We reconstructed all eleven policies from recorded phone outputs, including the original gate decisions. Six paths also ran separately on the same 320 prompts in rotating order, checking agreement for every timed decision. This measures warm routing in Termux with Debian proot, excluding model startup, device tool calls and LLM fallback. The test overrepresents changes of mind. Paired 95% intervals resample complete wording frames within each ending type using 10,000 draws. They describe sensitivity to wording in this set.

## Reproduction

From the private lab root, bash revision/finish.sh checks hashes, audits the parent dataset, reconstructs decisions and rebuilds the local report. The public checkpoint contains source and aggregates. The private checkpoint also contains test text, inputs, weights, logs and per-question outputs. The protocol and model checkpoint is 6c66538. See [summary](summary.json), [stage diagnostics](diagnostics.json) and [paired differences in percentage points](intervals.json).

## Test correction and extra comparison

Inspection of the first run revealed a substitution error. A capital Y in a word was expanded to a field name on 16 switch questions. We preserved that run privately, lowercased the initial letter, added a check for placeholders inside words and reran all 1,408 prompts on the phone. Only those 16 strings changed. We made no changes to labels, models, policy or thresholds. The rerun is a correction of the same test after inspection. The [sensitivity analysis](sensitivity.json) also removes the entire affected scenario, including its other two endings. The corrected run supplies the timing measurements.

The [supplemental tool comparison](tools.json) uses the earlier unchanged regex and TF-IDF implementations on the same phone. Those routes can choose a tool without selecting a specific reading. Their times are from a separate pass. A correct tool alone cannot establish that a switch was understood because both requested fields in each pair belong to the same tool.
