# Does a heavier penalty prevent reviewer mistakes?

**26 December 2026 · OPPO Find N5 · CPH2671.** Keep the existing implementation. Neither weighted run passed the [preset criteria](protocol.md). No routing patterns, production changes or tool execution.

## Design

We held the active lead router, policy and approval threshold fixed. Three reviewers started from the exact same active audit weights. Each continued for three epochs on 26,856 messages including 4,032 new matched examples. The control used the same batches and seed as the first weighted run. The treatment added four units of loss weight for approving a named but insufficient candidate in a new example. A second seed checked repeatability. All six encoder layers changed on the NVIDIA GB10 and the downloaded parameters matched Spark hashes. The earlier scope + full pair is a reference with a different router.

Checkpoint 7c3e86a recorded the plan before test wording was written. All 2,112 new generated prompts passed the exact and character trigram screens against training and previous evaluations (maximum similarity 0.7753 rounded up, cutoff 0.85). The author and test structure are shared with earlier experiments. These figures measure this challenge set and cannot estimate user traffic.

## Find N5 results

| Pair | Correct /1,344 | Wrong field /1,344 | Acted after cancellation /448 | Partial answer /192 two-field tasks | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Earlier scope + full | 560 | 17 | 13 | 58 | 7.01 | 14.65 |
| Active lead + audit | 626 | 27 | 6 | 49 | 6.81 | 14.47 |
| Extra examples only | 630 | 27 | 4 | 47 | 6.90 | 14.72 |
| Weighted | 624 | 27 | 4 | 46 | 6.83 | 15.20 |
| Weighted repeat | 622 | 30 | 5 | 46 | 6.83 | 14.71 |
| Active proposer alone | 793 | 74 | 65 | 63 | 5.50 | 7.71 |

All four fixed-router paths reviewed the same 876 proposals. Of 72 wrong-field proposals, the active reviewer and control each approved 25, and the weighted runs approved 25 and 28. Two wrong readings bypassed review in each path. Of 675 valid proposals, they approved 509, 513, 507 and 505 respectively. The remaining 129 proposals required abstention. Neither weighted run reduced errors. The exploratory paired 95% intervals for changes in wrong counts were −7 to +8 and −3 to +11 using 10,000 resamples of wording frames within each family. [Paired analysis](contrast.json) · [Full counts](summary.json)

The original regex abstained on all 2,112 messages. TF-IDF picked the correct tool on 453 of 1,344 eligible messages and proposed a lookup on 100 of 448 cancellations. These classifiers identify tools only. Their separate full-list median times were 0.0047 and 0.0171 ms. [Tool baselines](tools.json)

The six MiniLM paths ran in rotating order on the same 320 warmed prompts. All 1,920 decisions matched the scoring pass. Battery temperature ranged from 29.1 to 31.5 °C. [Timings](timing.json) exclude model loading, tool execution and fallback. The [Mac dry run](local/summary.json) differed on one control decision and two first weighted decisions. Active and repeat outputs matched exactly. [Device comparison](device.json)

The first weighted model's four cancellation misses clustered in two frames involving taking over a task personally or dropping a suspended check. Two frames asking for both values accounted for 43 of 46 partial answers. Revoking one of two ordered items also confused the model. A useful next experiment would train on matched implicit withdrawals and retained requests, and test them on independent human wording before deployment.

## Known failures, separate from the fresh test

We fed only the previous Find N5 run's approved, reviewed proposals to the Mac reviewers. Of 26 known mistakes, the weighted models rejected six and ten. They also rejected 33 and 26 of 515 correct approvals. This [replay](local/replay.json) cannot reveal new errors on previously declined proposals. The full test above can.

## Reproduction

From a private lab copy at the active checkpoint, run these commands in order. The build step derives this harness from the active scripts, keeping inference identical except for the added models and comparisons. The phone needs the prior active assets installed. The private archive includes the sealed prompts and exported models. For a replay skip training and sealing, run the build step and use `bash pairguard/finish.sh --local` followed by `node pairguard/replay.mjs`. Public aggregate checks work with `python3 pairguard/build.py` and `python3 pairguard/verify.py --local` in a disposable copy of experiments/router.

```bash
python3 pairguard/build.py
python3 pairguard/prepare.py
bash pairguard/b/spark.sh
bash pairguard/freeze.sh
bash pairguard/seal.sh
bash pairguard/local.sh
node pairguard/replay.mjs
bash pairguard/phone.sh
```

For phone analysis from archived outputs, run `bash pairguard/finish.sh` and `python3 pairguard/device.py`. Public phone aggregates can be checked with `python3 pairguard/verify.py` after the build step.
