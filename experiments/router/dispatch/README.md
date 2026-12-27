# Should MiniLM answer, stop, or ask Qwen?

**Keep the prior reviewer as the research baseline.** On the Find N5, tuning helped the local model choose between similar tools in a large offline test. The new system did not show a reliable gain when we actually ran the tools and Qwen. Neither version is ready for unattended reads.

At 20 tools, the new system completed **21 of 24** supported requests and correctly skipped **3 of 8** unsuitable ones. The prior system completed **22 of 24** and skipped **2 of 8**. Each made two unnecessary reads. The new system asked Qwen 22 times instead of 23. On 21 shared successes its median paired saving was **32 ms**, with a 60.4 s all-attempt p95 versus 46.6 s previously.

## What changed

The proposer still ranks available tools. We fine-tuned all six MiniLM encoder blocks and a three-way head on the DGX Spark (NVIDIA GB10). Each training example paired a request with competing tool descriptions. The labels distinguish a suitable tool, a different tool and no valid single read. The two seeds each ran four epochs on 6,640 synthetic questions. We kept seed 827 as the prespecified primary model and used 937 to check variability. We calibrated the quantized models on 940 separate questions.

For the new path, the reviewer scores the top two candidates independently. It picks a tool only if its yes probability is at least 0.995 and its lead is at least 0.5. If both no-single-read probabilities reach 0.999, it stops. Otherwise the combined system sends the original question to Qwen with the full ID menu. Invalid inputs or replies cannot trigger a second attempt. These thresholds reflect the experiment's development costs. They do not guarantee a 99.5% success rate. The comparison bundles new weights, reranking and a new decision policy.

[Protocol](protocol.md) · [Training data design](corpus.md) · [Training runs](training.json) · [Calibration](calibration.json) · [Phone runtime](arms.mjs)

## End-to-end results on the Find N5

We froze 32 new, independently authored synthetic questions before evaluation. Each menu includes the questions eligible at smaller sizes. That gives 10, 20 and 32 questions, each tested once by 11 approaches in rotated order. The **682 trials** cover 62 question and menu pairs. Repeated questions are paired observations. We report the three sizes separately.

A completed read has the correct ID, typed argument, verified result and every requested field. Extra fields from a fixed schema are allowed in this column. A clean skip is an explicit abstention without an attempted read or error. Wrong reads count attempts, including reads on unsuitable requests. Errors include malformed replies, bad arguments and server failures. An error is never a clean skip. Qwen trials count questions sent to Connect. The time columns include every outcome, including fast abstentions and failures. Intervals are Wilson 95% intervals for positive completions. They illustrate the small denominators and do not estimate the population of phone users.

Both reviewers abstain when uncertain if they run alone. The prior hybrid refers all its abstentions to Qwen. The new hybrid distinguishes a stop from a referral. The original regex control uses its existing limited shortcuts. It did not match any of these fresh positive phrasings. No new routing patterns were added. With two tools, the category and shortlist prompts reduce to the full menu and the example variant adds no demonstrations.

### 2 tools

| Method | Reads completed | 95% interval | Clean skips | Wrong reads | Errors | Qwen trials | Median, s | P95, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| New reviewer + Qwen | 6/6 | 61.0%–100.0% | 2/4 | 1 | 1 | 7/10 | 14.700 | 27.305 |
| Prior reviewer + Qwen | 6/6 | 61.0%–100.0% | 2/4 | 1 | 1 | 7/10 | 13.734 | 26.178 |
| New reviewer alone | 3/6 | 18.8%–81.2% | 4/4 | 0 | 0 | 0/10 | 0.049 | 2.753 |
| Prior reviewer alone | 3/6 | 18.8%–81.2% | 4/4 | 0 | 0 | 0/10 | 0.012 | 2.222 |
| Prior reviewer + veto | 1/6 | 3.0%–56.4% | 4/4 | 0 | 0 | 0/10 | 0.017 | 2.112 |
| Original regex | 0/6 | 0.0%–39.0% | 4/4 | 0 | 0 | 0/10 | 0.008 | 0.015 |
| Native function calling | 2/6 | 9.7%–70.0% | 1/4 | 1 | 5 | 10/10 | 43.914 | 84.357 |
| Qwen, full ID menu | 5/6 | 43.6%–97.0% | 2/4 | 1 | 2 | 10/10 | 17.383 | 30.447 |
| Qwen, category first | 5/6 | 43.6%–97.0% | 2/4 | 1 | 2 | 10/10 | 14.819 | 27.344 |
| Qwen, shortlist | 5/6 | 43.6%–97.0% | 2/4 | 1 | 2 | 10/10 | 17.254 | 25.257 |
| Shortlist + examples | 5/6 | 43.6%–97.0% | 2/4 | 1 | 2 | 10/10 | 16.043 | 25.222 |

### 10 tools

| Method | Reads completed | 95% interval | Clean skips | Wrong reads | Errors | Qwen trials | Median, s | P95, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| New reviewer + Qwen | 12/14 | 60.1%–96.0% | 3/6 | 1 | 3 | 14/20 | 21.822 | 35.564 |
| Prior reviewer + Qwen | 13/14 | 68.5%–98.7% | 3/6 | 1 | 3 | 15/20 | 21.340 | 36.255 |
| New reviewer alone | 5/14 | 16.3%–61.2% | 6/6 | 0 | 0 | 0/20 | 0.061 | 1.508 |
| Prior reviewer alone | 5/14 | 16.3%–61.2% | 6/6 | 0 | 0 | 0/20 | 0.018 | 1.705 |
| Prior reviewer + veto | 2/14 | 4.0%–39.9% | 6/6 | 0 | 0 | 0/20 | 0.020 | 0.113 |
| Original regex | 0/14 | 0.0%–21.5% | 6/6 | 0 | 0 | 0/20 | 0.008 | 0.013 |
| Native function calling | 11/14 | 52.4%–92.4% | 0/6 | 0 | 9 | 20/20 | 64.407 | 90.699 |
| Qwen, full ID menu | 12/14 | 60.1%–96.0% | 3/6 | 1 | 4 | 20/20 | 23.486 | 35.096 |
| Qwen, category first | 0/14 | 0.0%–21.5% | 0/6 | 0 | 20 | 20/20 | 12.309 | 31.177 |
| Qwen, shortlist | 9/14 | 38.8%–83.7% | 2/6 | 1 | 8 | 20/20 | 16.147 | 20.821 |
| Shortlist + examples | 7/14 | 26.8%–73.2% | 2/6 | 1 | 10 | 20/20 | 20.175 | 37.060 |

### 20 tools

| Method | Reads completed | 95% interval | Clean skips | Wrong reads | Errors | Qwen trials | Median, s | P95, s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| New reviewer + Qwen | 21/24 | 69.0%–95.7% | 3/8 | 2 | 5 | 22/32 | 29.955 | 60.408 |
| Prior reviewer + Qwen | 22/24 | 74.2%–97.7% | 2/8 | 2 | 6 | 23/32 | 30.853 | 46.599 |
| New reviewer alone | 8/24 | 18.0%–53.3% | 8/8 | 0 | 0 | 0/32 | 0.049 | 2.140 |
| Prior reviewer alone | 9/24 | 21.2%–57.3% | 8/8 | 0 | 0 | 0/32 | 0.017 | 2.438 |
| Prior reviewer + veto | 5/24 | 9.2%–40.5% | 8/8 | 0 | 0 | 0/32 | 0.021 | 0.095 |
| Original regex | 0/24 | 0.0%–13.8% | 8/8 | 0 | 0 | 0/32 | 0.010 | 0.016 |
| Native function calling | 14/24 | 38.8%–75.5% | 0/8 | 1 | 17 | 32/32 | 112.363 | 151.906 |
| Qwen, full ID menu | 22/24 | 74.2%–97.7% | 2/8 | 2 | 6 | 32/32 | 30.633 | 43.588 |
| Qwen, category first | 0/24 | 0.0%–13.8% | 0/8 | 0 | 32 | 32/32 | 12.354 | 24.128 |
| Qwen, shortlist | 9/24 | 21.2%–57.3% | 3/8 | 1 | 19 | 32/32 | 15.316 | 39.118 |
| Shortlist + examples | 11/24 | 27.9%–64.9% | 2/8 | 1 | 18 | 32/32 | 24.886 | 49.922 |

### Matched comparisons

Both columns use the same successful reads. Warm pairs exclude a positive Qwen model-load time in either observation. A negative saving means the new path was slower. Reported p-values use a two-sided exact sign test on discordant positive completions only.

| Tools | New only | Prior only | p | Both | New median, s | Prior median, s | Paired saving, s | Warm pairs | Warm new / prior, s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 0 | 0 | 1.0 | 6 | 8.550 | 7.291 | -1.016 | 4 | 3.391 / 2.375 |
| 10 | 0 | 1 | 1.0 | 12 | 21.291 | 21.201 | -0.014 | 12 | 21.291 / 21.201 |
| 20 | 0 | 1 | 1.0 | 21 | 29.710 | 29.972 | 0.032 | 16 | 16.051 / 15.500 |

### Where the new reviewer sent each question

| Tools | Local reads correct / attempted | Local success median, s | Correct stops / stops | Qwen reads completed / positive referrals | Qwen success median, s | Clean skips / negative referrals | Wrong reads after referral |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 3/3 | 2.543 | 0/0 | 3/3 | 19.158 | 2/4 | 1 |
| 10 | 5/5 | 0.438 | 0/1 | 7/8 | 22.029 | 3/6 | 1 |
| 20 | 8/8 | 0.071 | 1/2 | 13/15 | 31.933 | 2/7 | 2 |

## Why the result is mixed

* **The shortcuts really are fast.** At 20 tools all eight direct reads were correct and faster than the full ID chooser on those same requests. The respective medians were 71 ms and 36.00 s. Five of those eight were fixture reads. The two battery readings took 1.93 s and 2.46 s. The 71 ms figure should never be used as a battery benchmark.
* **The handoff is still expensive.** All 43 referrals across the three menu sizes matched the full ID chooser's request bodies exactly. At 20 tools 13 of 15 positive referrals succeeded. On those 13 shared successes the two-stage path took a median 33 ms longer per paired difference. Eight local shortcuts plus these 13 referrals yielded a 1.25 s median paired saving versus going straight to the full ID chooser. Excluding pairs with a model load changes that result substantially because it drops five shared fallback successes and keeps all eight shortcuts.
* **One additional stop was useful and one was costly.** At 20 tools a multi-read request was correctly declined where the prior system returned a format error. A valid request to read a file as data was rejected at both 10 and 20 tools. This was the same question twice. The new path also handled a photo-metadata lookup locally but sent a previously local file-content lookup to Qwen. Both succeeded. In total the new reviewer avoided two old calls and added one at 20 tools.
* **The error boundary matters.** At 20 tools the new system got 10/11 device requests and 11/13 fixture requests right. It completed 8/10 requests with arguments and matched the exact field set on 16/24 positives. Both hybrid systems read the battery on an ambiguous request and read Android information on a request needing multiple tools. Both mistakes came after referral. The new reviewer passed both live cancellation questions to Qwen, which skipped them. Two examples cannot establish cancellation safety.
* **The older Qwen comparison still matters.** With 20 tools the native path completed 14/24 and the full ID chooser 22/24. On the 13 common successful requests, median times were 119.35 s and 30.50 s. The ID chooser was faster on all 13. It still made two wrong reads. Median prompt processing was 98.72 s for 732 tokens versus 29.33 s for 260 tokens. All 398 Connect calls reported zero reused tokens. These are measurements of two prompt and output contracts. No caching benefit was measured.
* **Menu growth is partly a change in questions.** On the same six original positive requests the old and new hybrids each completed 6, 6 and 5 as the menu expanded. Both handled all ten positives added at 20 tools. The category-first path produced unusable first decisions in every 10- and 20-tool trial. Its low latency reflects early failure.

## The larger held-out diagnostic

A separate scoring pass tested local proposals only. There were 272 distinct questions including the 32 live questions, so the two panels must never be added together. The table excludes trusted permission denials. Each projected referral is a policy decision. The diagnostic made no Qwen calls and performed no reads.

| Tools | Correct typed proposals, prior → new | Wrong tool or argument, prior → new | False approvals on unsuitable requests, prior → new | Would refer to Qwen, prior → new |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 5 → 10 / 20 | 0 → 0 | 2 → 2 / 26 | 39 → 31 / 46 |
| 10 | 13 → 37 / 84 | 0 → 0 | 3 → 3 / 53 | 121 → 82 / 137 |
| 20 | 25 → 71 / 164 | 0 → 1 | 5 → 3 / 88 | 222 → 150 / 252 |

At 20 tools the new model gained 55 correct typed proposals and lost nine on the same positives (two-sided sign p = 3.54 × 10⁻⁹). Correct proposals on confusable requests went from 4/42 to 13/42 and on corrections from 1/22 to 12/22. The proposer ranked the right tool in the top two on 154/164. The new reviewer recovered only four of the 14 cases where the right tool ranked second. Its one wrong positive confused chipset with phone model. Three unsuitable requests received false approvals and three further invalid arguments were blocked. The apparent drop from five to three false approvals has weak paired evidence (p = 0.727). The repeat seed got 67/164 right with one wrong tool and two false approvals.

Of 18 cancellations, the primary model stopped nine and referred nine. It approved none locally. All 352 permission checks across 20 distinct denied questions blocked the attempt. Semantic ambiguity and explicit access denial are different tests. No conclusions about real-world safety follow from the denial checks alone.

## Reproducibility and limits

* The private panels were screened against 289,684 comparison records for normalized duplicates and close character-trigram matches. This does not exclude semantic overlap. A 26-question reserve was kept sealed. No weights, prompts, raw traces, credentials or live readings are part of this checkpoint.
* The phone ran real Qwen4-35B-A3B Fast in the merged Connect test harness with simulated grants. Seven read-only tools used live Android data. Thirteen used controlled file, app and photo fixtures. The argument contract covers double-quoted literals and quantities 1–3. The timer includes routing, model calls, execution and validation. It excludes SSH, environment sampling, initial harness setup and cooling. Device readings are validated against the same payload, without sampling the phone again.
* The run started 27 December 2026 at 07:25 SGT and finished 28 December at 01:48 SGT. It resumed after a requested pause following the first 70 trials, preserving both ledger prefixes. The thermal guard paused the run 60 times. It reached 41.0 °C on a post-trial check. There were 157 plugged-in trials and 525 unplugged trials. One cold 20-tool shortlist trial may overlap ordinary phone use. We retained it. Excluding it for sensitivity alone moves that method's median from 15.316 s to 15.269 s and leaves the primary comparison unchanged.
* We verified that the phone and host logs matched byte for byte. All 682 trial records and 398 Connect requests joined across 74 server blocks, including 12 HTTP 500 replies. Independent scoring agreed on all comparisons. The restored archive reproduced the aggregates and HTML report. The full-menu referral analysis is exploratory. No repetitions were performed to estimate per-question timing variability. Differences of milliseconds on long calls should be treated cautiously.

[Live aggregates](summary.json) · [Referral audit](handoff.json) · [Engine telemetry](telemetry.json) · [Dry diagnostic](diagnostic.json)

**Next experiment.** Keep the two reviewers fixed. Measure whether uncertain or multi-part requests should ask the user for clarification before a read. Evaluate the change on new held-out questions with wrong reads as the primary outcome. Keep the existing approval and permission checks in place.
