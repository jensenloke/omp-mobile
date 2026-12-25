# When should the first MiniLM ask for a review?

## Findings on the Find N5

Both new runs stopped all 38 direct partial answers on the 288 two-reading requests. Total partial proposals fell from 63 to 42 and 41. The primary reduction was 7.3 percentage points (exploratory paired 95% interval 1.7 to 13.2). The improvement came with more reviews and a regression on cancellations. Keep this experimental.

| Route | Partial /288 | Valid singles /576 | Perfect groups /288 | Ordinary correct /128 | Unwanted after cancellation /192 | Reviews /1,696 |
|---|---:|---:|---:|---:|---:|---:|
| Previous selective | 63 | 169 | 12 | 52 | 5 | 344 |
| Previous, always review | 47 | 140 | 8 | 17 | 5 | 601 |
| Head only | 47 | 140 | 8 | 22 | 5 | 596 |
| New selective | 42 | 252 | 51 | 58 | 17 | 766 |
| New repeat | 41 | 253 | 52 | 63 | 16 | 743 |
| New, always review | 42 | 252 | 51 | 18 | 17 | 820 |

Of the 288 two-reading requests, the old first stage blocked 173, sent 77 to review and allowed 38 through directly. The reviewer approved 25. The new first stage blocked 212 through the existing execution policy, sent 76 for review and allowed none directly. The reviewer approved 42. The explicit new defer branch handled none of these 288 and only five messages overall. The result reflects joint changes to the first model and the decision layer. With the first model frozen, changing just the decision layer left only five direct proposals across the entire test.

The new model requested review on 766 of 820 eligible proposals. Only 49 went through directly, including two wrong fields. Across 1,088 eligible questions, correct proposals rose from 354 to 451 and wrong fields fell from 29 to 12. For 64 requests requiring an additional task, incomplete proposals fell from seven to zero. Regex selected no tools on the 128 ordinary phrasings, TF-IDF selected 63 correct tools and the new model selected 60 correct tools with 58 exact fields.

All 17 [cancellation errors](cancellations.json) passed review. Thirteen came from one wording frame about clearing a list, and four from a late withdrawal. The repeat had 13 and three. These counts are concentrated in two frames and the paired interval for the change includes zero. The first stage proposed a field on 46 cancelled requests, up from 19. Test final-instruction handling in both stages and use a separate calibration set to reduce unnecessary checks before considering deployment.

Median warm routing increased from 6.94 to 8.94 ms. The 95th percentile rose from 16.92 to 17.73 ms. Reviewing every new proposal took 9.10 ms median. Selective review preserved 40 more correct ordinary readings than mandatory review with the new model.

## Training on the DGX Spark

We started from the same revision/intent weights in both runs. The training set combined previous first-stage examples, the completeness reviewer's matched questions and new combinations. After removing duplicates, 20,620 messages remained. Labels comprised 3,766 simple eligible requests, 7,292 eligible requests with competing fields or corrections and 9,562 requests requiring fallback. These are proxies for the need to review, derived from the generated tasks. We did not use a reviewer verdict as ground truth.

Seeds 125 and 218 each updated all six transformer layers and the task outputs for three epochs. A control trained the three-class decision layer alone on identical data. The original task outputs in that control matched the parent byte for byte. The full runs also trained the existing single vs multi-step and eligibility outputs. No regex was added.

## Four possible routes

The old execution policy still checks the first model's proposal. If that fails, the question goes to fallback (blocked). Otherwise, the new decision layer permits a direct read at a simple-request score of 0.90 or higher. A fallback score of at least 0.80 sends the message to the assistant (defer). Everything else goes to the unchanged whole/full reviewer for a yes or no at 0.80. These cutoffs were fixed before testing. They are model scores and do not guarantee matching precision.

The primary comparison holds the reviewer fixed while changing the first stage. Stage and proposer skip review on the old and new models respectively. PriorAll and checkAll review every eligible proposal. ReviewOnly omits the explicit defer decision. Frozen changes only the decision layer. The older binary reviewer, eight-field agreement, regex and TF-IDF provide additional baselines. The last two select tools without resolving specific fields.

## Phone benchmark

The protocol checkpoint is fdfc86d. We locked the assets before writing 1,696 fresh synthetic questions. No normalized duplicate or character trigram similarity of 0.85 or higher was found against the screened training and previous evaluation sets. The closest match scored 0.790. One author generated both prompts and labels. These are new phrasings of familiar tasks in single messages.

Each of 288 matched groups uses one of 12 frames and 12 field pairs in both orders. Both readings are required, the second is rejected or the second is only mentioned. All three must be correct for a perfect group. Another 64 pairs test a reading plus extra work vs a reading alone. The remaining cases test corrections, cancellations, reinstatements, typos, ordinary questions and deferrals. A fallback is correct for multi-part requests. No proposed reads were executed and the eventual assistant answer was not assessed.

Only the shuffled questions went to the phone. We reconstructed routes from logged outputs and checked six live paths on 320 prompts in rotating order. Times measure warm routing under Termux with Debian proot, excluding tool execution, startup and fallback. The matched subset requires both selective routes to request review. Paired exploratory 95% intervals resample wording frames 10,000 times. Repeat runs share the same questions.

## Evidence

See the [protocol](protocol.md), [methods](methods.json), [counts and paths](summary.json), [timings in milliseconds](timing.json), [paired differences in percentage points](intervals.json) and [tool-only comparison](tools.json). Run `bash suffice/finish.sh` from the restored private lab to reproduce the analysis and local interactive report. The original training used `bash suffice/spark.sh` with the existing lab dependencies.
