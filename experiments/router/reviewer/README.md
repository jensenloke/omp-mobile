# A reviewer for one proposed phone reading

## Results on the Find N5

Both trained runs kept 97 correct switches out of 256 versus 49 with the previous agreement rule. The gain was 18.75 percentage points (exploratory paired 95% interval 7.0 to 33.2 for the first run). Nine of 16 phrasing groups improved. None of the four groups referring to a reading by its position improved. Across 352 cancellations and withdrawals, the agreement rule and both trained reviewers made zero unwanted proposals on this set.

| Route | Correct switches | Wrong switches | Right field /992 | Wrong field /992 | Unwanted on other guard cases /64 |
|---|---:|---:|---:|---:|---:|
| First stage | 131 | 47 | 438 | 92 | 8 |
| Eight with substitution | 52 | 17 | 288 | 31 | 1 |
| Eight requiring agreement | 49 | 14 | 273 | 21 | 1 |
| One using the previous model | 99 | 27 | 378 | 37 | 7 |
| One after training | 97 | 13 | 362 | 21 | 5 |
| One after training, repeat | 97 | 16 | 365 | 26 | 7 |
| One at 0.95 | 94 | 9 | 352 | 16 | 5 |
| One at 0.95, repeat | 92 | 13 | 353 | 22 | 6 |

Of 256 switches, the first stage passed over 78. Four correct proposals bypassed the reviewer. Of the 127 correct ones it saw, the reviewer approved 93 and declined 34. It blocked 34 of 47 wrong proposals. Comparing the same one-field design before and after training, wrong switches fell from 27 to 13 while correct switches fell from 99 to 97. The interval for the wrong-switch difference includes zero. The single-field design explains much of the coverage gain.

Of 320 timed questions, 80 reached selective review. For those 80, median full routing time fell from 36.91 ms with eight-way agreement to 12.19 ms with the trained reviewer. The unchanged one-field parent took 12.60 ms. Across all 320 the medians were 4.86 and 4.89 ms for agreement and trained review. The corresponding 95th percentiles were 50.15 and 15.94 ms. Timings apply to this synthetic mix only.

On ordinary rephrasings, the unchanged regex route selected no tools, TF-IDF selected 64 correct tools and both agreement and trained review selected 142 correct tools (140 exact fields) out of 256.

Keep the prototype experimental. Four of the eight explicit requests for two readings passed with just one field approved. Raising the threshold to 0.95 did not fix those four. A hypothetical screenshot question bypassed review. A next experiment should explicitly train and test whether the proposed field fully answers the entire request, including paired examples where a second named field is required, rejected or merely mentioned.

## What the reviewer sees

The first MiniLM proposes one of eight phone readings or sends the question to fallback. The existing flag determines when a second opinion is needed. The new reviewer sees the message and the name of the one proposed field, for example “battery health”. It decides whether to approve that field. It cannot select another field. It never sees a live sensor value and cannot check whether a measurement is accurate. Declines go to fallback. No proposed reads were executed during this experiment.

## Training

We ran the frozen first model on 15,160 existing training questions. It proposed a reading 7,700 times, with 6,521 valid and 1,179 invalid proposals. These are training examples, so these counts cannot estimate deployment accuracy. We kept up to two named fields and prioritized the real proposal in three candidate examples per question per epoch. Random absent fields fill unused slots. Each example is one question paired with a single field. Only the unique requested field is positive. Requests for multiple readings, rejected or merely mentioned fields and absent fields receive a negative label.

We initialized the two-class output from the requested and rejected columns of the previous eight-reading model (rethink/resolve). Each actual valid proposal has twice the usual training weight and each actual invalid proposal has four times the weight. Two runs with random seeds 125 and 218 updated all six transformer layers and the binary output for three epochs on the DGX Spark GB10. Training took 23.3 and 24.2 seconds. This is a reviewer with a shared family of models, so correlated errors are possible. It has no separate source of evidence. No regex was added.

## Comparison on the OPPO Find N5

The code and design were checkpointed at 7f4961a. We froze the assets before writing a new synthetic holdout. All 1,408 questions passed the normalized duplicate and character trigram similarity screen against the training and previous evaluation sets. Peak similarity was 0.763 with a cutoff of 0.85. Each of 16 wording frames has eight pairs of readings, both orders and three endings. Another 96 pairs test withdrawals and reinstatements. Controls cover ordinary requests, typos, mentions of another reading and required deferrals. These questions were generated and labeled by the same author. They test familiar tasks in new wording within a single message.

The primary comparison is the trained reviewer (updated) against the previous eight-reading agreement rule (agree) on the same flagged inputs. Previous allows substitutions. Single runs the unchanged four-class parent on just one field, isolating the benefit of retraining. Updated2 repeats training. Strict uses a preselected 0.95 instead of 0.80. CheckAll reviews every first-stage approval. These scores are model outputs, with no guarantee that 0.95 implies 95% precision.

Only shuffled questions went to the phone. We independently reconstructed the decisions from saved model outputs and replayed six routes in rotating order on 320 prompts, requiring agreement on all 1,920 timed decisions. Timing covers warm routing in Debian proot under Termux. It excludes model startup, tool execution and fallback. The checked subset uses the same prompts for all six timing comparisons. The unchanged regex and TF-IDF baselines only pick tools. Both fields in a switch use the same tool. The paired exploratory intervals use 10,000 draws resampling complete wording frames within each ending.

## Evidence

See the [protocol](protocol.md), [methods](methods.json), [counts](summary.json), [review decisions](diagnostics.json), [latency in milliseconds](timing.json), [paired differences in percentage points](intervals.json) and [tool-level comparison](tools.json). The private archive contains the questions, outputs, weights and interactive report. Run `bash reviewer/finish.sh` in the restored lab to regenerate the analysis. The original training sequence was `node reviewer/propose.mjs` followed by `bash reviewer/spark.sh` with the existing lab and Spark dependencies.
