# Can one proposed reading answer the entire request?

## Findings on the OPPO Find N5

The reviewer improved when given the same proposed field, but selective routing bypassed it on 52 of 59 partial answers. Keep the prototype experimental.

| Full route | Partial answers /288 | Valid singles /576 | All three right /288 | Ordinary correct /128 | Correct switches /128 | Unwanted after cancellation /192 |
|---|---:|---:|---:|---:|---:|---:|
| First model alone | 114 | 156 | 10 | 50 | 48 | 21 |
| Eight-field agreement | 57 | 136 | 16 | 50 | 16 | 1 |
| Previous reviewer | 62 | 140 | 18 | 50 | 27 | 7 |
| New reviewer | 59 | 144 | 21 | 50 | 24 | 6 |
| New repeat | 59 | 142 | 18 | 50 | 21 | 3 |
| Previous, every proposal | 32 | 98 | 24 | 24 | 27 | 7 |
| New, every proposal | 17 | 103 | 29 | 15 | 24 | 6 |

On the 288 requests for both readings, the first stage passed 174 directly to fallback. It sent 62 proposals for review and allowed 52 through automatically. The new reviewer approved seven of the 62 compared with ten previously. The overall change in partial answers was −1.04 percentage points with an exploratory 95% interval from −2.78 to +0.35. This does not establish a general improvement for the full system. Across 1,088 eligible requests the previous route made 264 correct and 31 wrong proposals. The new route made 260 correct and 24 wrong ones.

| Fixed first field | Partial approvals /288 | Valid approvals /576 | All three right /288 | Extra task missed /64 | Reading alone approved /64 |
|---|---:|---:|---:|---:|---:|
| Previous | 84 | 228 | 33 | 34 | 49 |
| New | 57 | 320 | 78 | 7 | 41 |
| New repeat | 64 | 339 | 76 | 6 | 41 |

The fixed-proposal change in partial approvals was −9.38 percentage points (interval −18.40 to −1.04). Same-tool errors fell from 82 to 48 of 192, while cross-tool errors rose from two to nine of 96. On the full route the first stage already deferred all 64 extra-task messages, so gains on those probes do not imply a gain in that route.

Median routing time on 320 prompts was 4.66 ms previously and 4.79 ms after training. On the same 60 flagged prompts, medians were 11.22 and 11.08 ms versus 41.39 ms for eight-field agreement. Checking every proposal with the new reviewer took 5.12 ms median overall. The unchanged regex baseline selected no tools on the 128 ordinary rephrasings. TF-IDF selected the correct tool 38 times and proposed a single tool for 110 two-reading requests. Both selective reviewers selected 52 correct tools including 50 exact fields on ordinary requests.

Next test a learned first-stage decision about whether one field is sufficient. Include required and optional second fields across tools. Report how many incomplete answers bypass review and how many complete ordinary answers are lost. Do not deploy mandatory review on this evidence.

## Training on the DGX Spark

The existing binary reviewer already rejected multiple requests in its training labels, but only 208 examples requested two readings. We continued from the same reviewer/judge checkpoint for three epochs with seeds 125 and 218. The first-stage proposal model and the flag that sends proposals to review stayed fixed. No regex was added.

We kept 15,160 training messages and generated 3,536 more. They include 1,008 two-reading requests in both orders, 2,016 matched requests that reject or merely mention the second reading, and 256 pairs with and without an extra task. A field is a valid answer only if it is the sole requested reading and no further work is required. The reviewer sees only the question and proposed field. It cannot add missing readings. Declining hands the whole request to the assistant. The phone simulated routing without calling any proposed tool or measuring the assistant's eventual answer.

## How to read the results

The protocol was committed in cc1cb2c. We locked the weights and thresholds before writing 1,696 new synthetic questions. They passed a normalized duplicate screen and a character trigram cosine cutoff of 0.85 against the training and previous evaluation corpus. Peak similarity was 0.8202. A single author generated both questions and labels. The examples use familiar vocabulary in new sentences. This is a stress test of one-message requests, with no estimate of how often they arise in everyday use.

The 288 matched groups cover 12 phrasings, eight same-tool and four cross-tool pairs in both orders. Each group asks for both fields, rejects the second or mentions it in passing. The ideal route declines the first case and proposes the first field in the other two. In 64 further pairs, the user either asks for another task or handles that task personally. The remaining questions cover switches, cancellations, reinstatements, ordinary wording, typos and other deferrals.

Two comparisons separate the reviewer from the rest of the system. The usual selective route reviews only flagged proposals. Mandatory review checks every approved first-stage proposal. Neither can recover a request the first stage already declined. A separate diagnostic presents the first named field to the reviewer on all 992 matched questions, even if the first stage would decline. These diagnostic scores do not affect routing. The phone received questions and candidate fields without gold decisions. We used 0.80 for the primary comparison and 0.95 as a preselected alternative.

We reconstructed decisions from phone outputs. Six real routing paths also ran in rotating order on the same 320 shuffled questions with agreement checked on every timed replay. Times cover warm routing under Termux with Debian proot. They exclude startup, diagnostic probes, tool execution and fallback. The matched timing subset uses the prompts flagged for selective review. Paired exploratory 95% intervals use 10,000 whole-frame draws within each comparison. Variation across two seeds is measured on the same questions.

## Evidence

See the [protocol](protocol.md), [route definitions](methods.json), [results](summary.json), [paired differences in percentage points](intervals.json), [timing](timing.json) and [tool-only comparisons](tools.json). Run `bash whole/finish.sh` from the restored private lab for the analysis and interactive inspector. Training used `python3 whole/prepare.py`, `node whole/propose.mjs` and `bash whole/spark.sh` with the existing lab dependencies.
