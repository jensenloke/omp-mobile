# Ranking competing phone readings

Interactive comparison (private run) · Per-question decisions (private run) · [Frozen plan](protocol.md) · [Counts and intervals](summary.json) · [Wording breakdown](detailed.json)

## Decision

Keep this in the lab. There is evidence that explicitly teaching the field classifier to select neither changes its behavior. The extra pairwise ranking penalty gave a small, inconsistent gain over the matched control. Both seeds missed clear cancellations.

| Method | Complete trials /384 | Correct /768 | Wrong /768 | Unwanted /384 |
|---|---:|---:|---:|---:|
| Ranking, seed 125 | 77 | 297 | 98 | 33 |
| Matched control, seed 125 | 64 | 287 | 104 | 41 |
| Ranking, seed 218 | 65 | 289 | 110 | 34 |
| Matched control, seed 218 | 64 | 297 | 99 | 37 |
| Previous word tagging | 57 | 263 | 101 | 27 |
| Previous word tagging, repeat | 60 | 275 | 109 | 32 |
| Previous reversal penalty | 67 | 267 | 104 | 35 |
| Previous reversal penalty, repeat | 60 | 258 | 104 | 35 |

A complete trial requires two correct proposals and a pass on the third question. An unwanted proposal means the user wanted neither reading, or the request was outside the single-reading fast path. Wrong means a request for one reading was routed to the wrong reading or tool. The remaining positive questions were passed to the assistant. Tool-only routers lack field scores. The benchmark executed no proposed user tools. It used Termux battery reads to check temperature.

## What the comparison isolates

All four runs fine-tuned the six transformer layers of MiniLM on the GB10 in a DGX Spark, starting from the same base and matching seeds, example order, six epochs, learning rates, old reversal loss, policy and export. The pool is byte-identical to the previous span study, with 19,478 rows. The earlier 8,870 rows are supplemented by 2,652 groups of four. Each group contains two opposing requests and two deferrals containing the same two readings. Each epoch samples 745 groups. These counts describe the available pool, not unique exposures.

The existing nine field logits cover battery percentage, charging status, power source, battery health, battery temperature, free storage, used storage, total capacity and none. Historically a deferred example could have a named field label or no field supervision. In both new arms every deferral explicitly targets none. The matched control (nonece) uses cross-entropy plus the shared pre-existing training objectives. The ranker also compares the winning logit against each alternative inside the training triple. Its additional loss is 1.25 times the mean of softplus(2 − winner + alternative). The two readings come from the training labels of the paired requests. Neither must beat both on the negative versions.

The phone gets plain text only. One pass scores all nine possibilities. No candidate extraction rules or new regex were added. The unchanged policy requires at least 60% field probability on a legal field and separate context, permission and confidence checks. A win for none always blocks a read. Other checks can also block it. The raw view shows the top field before all checks. Scores in the inspector are uncalibrated softmax values.

## Held-out design

Model files, inference code and policy were hashed before authoring test questions. Each of 24 synthetic wording frames combines eight pairs of readings in two orders with three instructions. This gives 384 trials and 1,152 prompts. There are also 128 ordinary single requests with matched typo versions, 128 separate deferrals with matched typo versions and 32 freeform prompts. All 1,696 texts are unique. The normalized identity and character trigram TF-IDF screen included training, calibration and earlier test corpora. No group reached the 0.85 exclusion threshold. The maximum retained similarity was 0.75761 rounded upward. These are new synthetic questions from one author. They share vocabulary and structures, so the results cannot estimate everyday usage rates.

The paired difference in complete trials was +3.39 percentage points for seed 125 (98.33% interval +1.04 to +6.25) and +0.26 for seed 218 (−1.82 to +2.34). The first result did not replicate. Intervals use 10,000 paired bootstrap resamples of whole frames, adjusting for the three planned measures within each comparison. They do not cover all model comparisons or quantify seed variation. The error intervals are in the report.

## Where it breaks

Before policy checks, ranking picked none on 205 and 202 of 384 intended deferrals. Matched controls picked none 211 and 205 times, and the previous tagged models only 16 times each. On the positive requests the rankers also chose none 37 and 38 times. The policy adds substantial further abstention. A higher raw count for none does not guarantee fewer unwanted proposals.

Each ranker made 29 unwanted proposals across two cancellation frames. One previously unseen example was “Can you get battery temperature? On second thought I don't need that or battery percentage.” Both proposed a temperature reading. Both failed every variant of that wording. These are repeated examples of the same structure. They do not establish a general failure rate for all cancellations.

When only a position cue changed, the rankers retained the same top choice on 86 and 87 of 96 pairs. The raw guesses got both readings right on three and one pairs respectively. With policy enabled, neither got both readings right on any of those 96 pairs. A blanket reduction of the threshold would leave this underlying error in place.

## Reproduction

Run from the lab root. Training and phone scripts resume cached outputs. Use separate directories for fresh runs. The USB transport helper is specific to this session's temporary port mapping. It was used for transfer after an interrupted network copy. The source and score files are sufficient to rerun analysis offline.

```sh
shasum -a256 -c rank/evidence.sha256
bash rank/finish.sh
.venv/bin/python rank/replay.py
```

Each summary by-kind array contains correct, unwanted, wrong and total proposals. Nulls denote missing field outputs. Comparisons contain the estimate and lower and upper bounds in percentage points. Results are from the phone. No policy was adjusted after seeing this set.

## Phone checks and speed

All 41 approaches ran on the OPPO Find N5 CPH2671. Each of 99 phone asset checks passed. Independent NumPy reconstruction of 620 sampled phone predictions from the four new models reproduced all field winners, with maximum absolute logit discrepancy below 2e-14. Repeating 320 questions in rotating model order reproduced all 1,280 decisions. Warm median and p95 were 4.97 and 6.38 ms for ranking, 4.95 and 6.37 for its control, 5.36 and 7.06 for tagging and 5.00 and 6.27 for the previous reversal model. This excludes startup, tool execution, transport and answer generation. The original regex baseline passed every question on this unfamiliar wording set.

The two rankers each proposed 10 unwanted reads on the separate 256 guard prompts. The earlier tagging and reversal models proposed 18 and 22 respectively. On 128 clean single requests the first ranker answered 51 correctly versus 63 for the earlier reversal model. On their typo versions it answered 48 correctly versus 50. The per-reading table (private run) includes varying denominators. Correction examples (private run) show why the cancellations need separate attention.
