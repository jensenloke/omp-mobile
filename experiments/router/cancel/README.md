# Cancellations and changes of mind

On the Find N5 the revised two-stage router cut unwanted proposals after cancellation from 75 to 30 out of 352. Its second seed cut them from 74 to 33. Both runs also answered more genuine changes correctly. A user who reaffirmed the original request was more likely to get passed to the full assistant. Keep this experimental.

[Training and test walkthrough](method.md) · [All results](summary.json) · [Stage-by-stage counts](diagnostics.json) · [Paired intervals](intervals.json) · [Frozen plan](protocol.md)

## Same test, different decisions

| Phone method | Unwanted after cancellation /352 | Correct switch or reinstatement /352 | Correct original /256 | Ordinary correct /256 | Wrong field or tool /864 |
|---|---:|---:|---:|---:|---:|
| Ranker alone | 115 | 98 | 124 | 109 | 112 |
| Previous two-stage | 75 | 35 | 59 | 109 | 38 |
| Change gate only | 66 | 32 | 49 | 109 | 35 |
| Fine-tune verifier only | 41 | 58 | 52 | 108 | 28 |
| Both changes | 30 | 56 | 40 | 109 | 26 |
| Previous two-stage, repeat | 74 | 31 | 55 | 108 | 34 |
| Both changes, repeat | 33 | 56 | 42 | 109 | 30 |
| Verify every approval with original model | 49 | 31 | 41 | 75 | 24 |
| Verify every approval with tuned model | 8 | 57 | 33 | 76 | 5 |

The 864 eligible questions cover changed, reaffirmed and ordinary requests. A wrong reading means proposing the wrong tool or field on one of these. A cancellation instead calls for no proposal. A separate 64 guard prompts cover multiple readings, unsupported targets, historical requests and explanations. Both selective versions deferred on all 64. No proposed reads were executed.

For the first seed the change in cancellation errors was −12.78 percentage points (paired exploratory 95% interval −22.73 to −4.26). Correct changes improved by 5.97 points (+1.99 to +10.51). Correct reaffirmations declined by 7.42 points (−14.84 to −1.17). Across all eligible requests the net gain was two correct proposals, from 203 to 205. These are new synthetic prompts with shared wording. They do not measure how frequently each situation occurs in daily use.

## What we learned

The training improvement survives a fixed gate. With the original gate, fine-tuning reduced unwanted proposals to 41 and improved correct changes to 58. The new gate reduced unwanted proposals by another 11 but lost 12 correct reaffirmations and two correct changes. Comparing the same verifier under different gates makes that cost visible.

Among the 30 remaining cancellation errors, 23 bypassed verification and seven survived it. Even a perfect verifier cannot fix a prompt it never sees. Conversely, 68 of 96 reinstated requests were already declined by the first stage. The new verifier could not reopen those requests. It answered eight reinstatements correctly and made one wrong proposal. In 256 switches it got 48 right and 22 wrong. Only four of 256 complete keep/switch/cancel triples were correct in the first updated run. Cancellation handling improved more than general instruction following.

## Speed

| Warm path | Median ms | p95 ms | Mean ms | Checks /1,280 |
|---|---:|---:|---:|---:|
| Ranker | 5.22 | 6.96 | 5.32 | 0 |
| Previous two-stage | 5.10 | 42.66 | 13.25 | 367 |
| Both changes | 5.10 | 42.92 | 14.04 | 393 |
| Verify every approval with tuned model | 5.72 | 43.70 | 18.29 | 560 |

All 1,920 timing replays matched. The phone was unplugged and connected over the network. Battery state and temperature were checked independently of the proposed tools. The six timed paths used a 320-prompt rotating sample. Counts use all 1,280 prompts. The median describes the fast path, while the mean and p95 capture the added work on checked requests. The small median difference from the ranker alone is not evidence of a speedup.

For the next experiment, separate the question “has the user revised this request?” from “what did they ultimately want?”. Test the first stage on matched cancellations and reinstatements, keeping permission checks fixed. The current holdout is now development evidence and should not be reused to claim a fresh gain.
