# Does a heavier penalty prevent reviewer mistakes?

**26 December 2026 · Mac replication only · Find N5 pending.** Keep the existing implementation. Neither weighted run passed the [preset criteria](protocol.md). No routing patterns, production changes or tool execution.

## Design

We held the active lead router, policy and approval threshold fixed. Three reviewers started from the exact same active audit weights. Each continued for three epochs on 26,856 messages including 4,032 new matched examples. The control used the same batches and seed as the first weighted run. The treatment added four units of loss weight for approving a named but insufficient candidate in a new example. A second seed checked repeatability. All six encoder layers changed on the NVIDIA GB10 and the downloaded parameters matched Spark hashes. The earlier scope + full pair is a reference with a different router.

Checkpoint 7c3e86a recorded the plan before test wording was written. All 2,112 new generated prompts passed the exact and character trigram screens against training and previous evaluations (maximum similarity 0.7753 rounded up, cutoff 0.85). The author and test structure are shared with earlier experiments. These figures measure this challenge set and cannot estimate user traffic.

| Pair | Correct /1,344 | Wrong field /1,344 | Acted after cancellation /448 | Partial answer /192 two-field tasks |
|---|---:|---:|---:|---:|
| Earlier scope + full | 560 | 18 | 13 | 58 |
| Active lead + audit | 626 | 27 | 6 | 49 |
| Extra examples only | 630 | 26 | 4 | 47 |
| Weighted | 625 | 27 | 5 | 46 |
| Weighted repeat | 622 | 30 | 5 | 46 |

All four fixed-router paths reviewed the same 874 proposals. Of 70 wrong-field proposals, the active reviewer approved 25, the control 24 and the weighted runs 25 and 28. Two more wrong readings bypassed review in every case. Of 675 valid proposals, they approved 509, 513, 508 and 505 respectively. The remaining 129 proposals required abstention. The control's one-error improvement is inconclusive. The exploratory paired 95% interval for its wrong-count difference spans −6 to +5 using 10,000 resamples of wording frames within each family. [Paired analysis](local/contrast.json) · [Full counts](local/summary.json) · [Tool baselines](local/tools.json)

The first weighted model's five cancellation misses clustered in two frames involving taking over a task personally or dropping a suspended check. Two frames asking for both values accounted for 43 of 46 partial answers. Revoking one of two ordered items also confused the model. A useful next experiment would train on matched implicit withdrawals and retained requests, and test them on independent human wording before deployment.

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

All 1,920 timed Mac decisions matched the corresponding scored decisions. Mac timings are harness checks only. No new Find N5 latency measurement is available.
