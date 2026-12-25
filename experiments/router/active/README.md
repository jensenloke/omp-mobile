# Which instruction is still active?

**OPPO Find N5, 25 December 2026.** Keep the previous pair. Both new runs handled more corrections but approved more wrong readings. No routing patterns or production code changed.

## Training on DGX Spark

We continued training all six MiniLM layers in both models twice (seeds 125 and 218) on an NVIDIA GB10. The first model proposes a reading and decides whether to ask for review. It started from suffice/scope and gained a cancellation class. The reviewer started from whole/full and learned to reject every candidate when the request was withdrawn. It also saw plausible competing fields. The 4,128 added messages vary the ending while preserving the opening. Training totaled 24,748 router examples and 22,824 reviewer examples including prior data.

The [protocol](protocol.md), inference code and model digests were locked before writing the evaluation questions. Source checkpoint 4e19cfe records the design. The policy retained 0.90 for direct acceptance, 0.80 for combined fallback and cancellation, and 0.80 for reviewer approval. A rejection prevents the fast lookup. The benchmark never executes a tool.

## Fresh evaluation on the Find N5

The 2,112 generated single messages passed duplicate and character trigram screening against earlier training and test material (cutoff 0.85). The same author designed training and evaluation. Repeated wording frames limit generalization to real conversations. A correct answer requires the right field. Wrong readings count incorrect fields on 1,344 eligible requests, separately from acting after cancellation or answering only part of a task.

| Pair | Acted after cancellation /448 | Correct switch or reinstatement /448 | Correct eligible /1,344 | Wrong field /1,344 |
|---|---:|---:|---:|---:|
| Previous | 1 | 85 | 544 | 5 |
| Replace router only | 0 | 106 | 576 | 17 |
| Replace reviewer only | 1 | 117 | 575 | 11 |
| Replace both | 0 | 145 | 613 | 26 |
| Replace both, repeat | 0 | 145 | 604 | 16 |

The first run gained 13.4 percentage points on changes (exploratory paired 95% interval +8.0 to +19.6 points, 10,000 wording-frame resamples). All three endings were correct for 60 and 67 of 320 groups versus 30 previously. The cancellation difference of one case is inconclusive. The updated first stage stopped all withdrawals before review, so these outcomes cannot isolate a reviewer benefit on withdrawals.

The reviewer approved all 26 wrong readings in the first run, including 19 on switches and seven involving a rejected or mentioned field. The repeat had 11 and five respectively. Ordinary requests scored 93 and 94 of 128 versus 93 previously. Partial answers on two-reading tasks fell from 11 to eight of 192, while incomplete answers on extra-work tasks rose from zero to two and three of 64.

Separately, a [retrospective replay](local/regression.json) of 576 earlier revision messages reproduced 17 unwanted proposals across 192 cancellations with the previous models. Both new pairs stopped all 17. This is a regression check on known failures and is excluded from fresh results.

See [field outcomes](summary.json), [paired intervals](intervals.json) and [tool baselines](tools.json). Regex and TF-IDF predict tools and cannot establish field accuracy. The original regex abstained on all 2,112 messages. TF-IDF chose the right tool for 448 of 1,344 eligible requests but proposed lookups after 94 cancellations. Their separate full-list median timings were 0.004 and 0.015 ms. This challenge set emphasizes unusual wording. It cannot estimate everyday coverage.

## Phone latency and replication

Warm routing in milliseconds on 320 shuffled messages per method, with rotating order. The second seed was evaluated for accuracy only.

| Method | Median | p95 |
|---|---:|---:|
| Previous pair | 6.81 | 14.02 |
| Replace router only | 6.85 | 14.12 |
| Replace reviewer only | 6.56 | 13.89 |
| New router alone | 5.90 | 7.24 |
| Both updated | 6.84 | 13.88 |
| Always review eligible new proposals | 7.52 | 14.07 |

The router-only replacement and mandatory review paths each had a single long stall (916 and 1,248 ms respectively). Both are included. Neither primary pair exceeded 19 ms. Battery temperature ranged from 35.4 to 37.6 °C. These [timings](timing.json) exclude model loading, actual lookups and fallback.  All 1,920 timed decisions matched shared-score decisions.

The phone and [Mac dry run](local/summary.json) agreed on all previous-pair and repeat decisions. One first-run decision changed from abstaining on Mac to giving total storage instead of used space on the phone. See [replication counts](replication.json). Of the 26 wrong readings, 22 occurred where the previous models abstained. All 448 cancellations were blocked by the first-stage eligibility policy before reaching the dedicated cancellation head or reviewer.

## Reproduction in the private lab

Use the archived weights and sealed questions for replay. Run from the lab root. Training commands are for a separate working copy. New weights require a new evaluation.

```bash
python3 active/prepare.py
node active/propose.mjs
bash active/a/spark.sh
bash active/b/spark.sh
bash active/freeze.sh
```

To regenerate the Mac analysis from archived outputs, run `bash active/finish.sh --local` and `node active/regression.mjs`. Replay phone analysis with `bash active/finish.sh` and compare devices with `python3 active/replication.py`. The public aggregate checks are `python3 active/verify.py` and `python3 active/verify.py --local`.

With Termux SSH available, run `bash active/phone.sh`. It checks the device model and hashes, transfers unlabeled prompts, runs comparisons and generates a separate report. Warm timings exclude loading, tool execution and fallback. The phone receives the same locked set for device replication. No changes to weights or thresholds follow the Mac evaluation.
