# Can we afford a second opinion?

**Yes for selected requests, with a cost in coverage.** On this synthetic holdout the gate preserved all 120 correct ordinary proposals. For two-reading requests it corrected eight wrong proposals and deferred 44 other mistakes. It also deferred 64 previously correct readings. Four wrong readings remained. All 40 unwanted proposals in the two-reading deferral group involved corrections or cancellations. Keep this experimental.

## What ran on the Find N5

| Method | Verifier calls | Simple correct /256 | Two-field correct /768 | Wrong /768 | Unwanted /384 | Complete trials /384 | Warm median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ranker only | 0 | 120 | 290 | 56 | 52 | 59 | 5.83 / 7.87 |
| Always verify | 1,696 | 88 | 218 | 0 | 40 | 43 | 43.19 / 54.40 |
| Verify approved | 540 | 88 | 218 | 0 | 40 | 43 | 6.94 / 49.92 |
| Verify flagged | 306 | 120 | 234 | 4 | 40 | 53 | 6.25 / 50.10 |
| Defer flagged | 0 | 120 | 80 | 4 | 8 | 13 | 5.95 / 7.96 |

Always verifying and verifying approved proposals made exactly the same decisions on all 1,696 prompts. This follows from the permission check. The verifier cannot turn a pass into a tool call. Skipping those checks saved 1,156 calls. Reserve the word “approved” for the ranker's existing policy decision, not user consent.

The selective model called the verifier on 18.0% of prompts, including 262 two-field requests and 44 two-field deferrals. It never triggered on the 256 ordinary requests. Their warm median was 5.40 ms versus 5.15 ms for ranking alone. The gate also missed all 21 unwanted proposals in the separate 256 guard prompts. Across the entire set there were 61 unwanted proposals and four incorrect readings. This rules out treating it as a safety guarantee.

Simply deferring all flagged proposals left the same four wrong readings, but retained only 80 correct two-field proposals. Verification restored 154 correct proposals and also let through 32 unwanted ones compared with that conservative control.

## How to follow one decision

1. [run.mjs](run.mjs) runs the first-seed Spark ranker. Its existing context, confidence and tool checks can immediately return a pass.
2. For the selective method a small logistic classifier scores the existing 384-number question embedding. This adds a dot product and a comparison. It estimates whether two readings are involved. It does not read words through hand-written rules.
3. An unflagged proposal keeps the ranker's field. A flagged one runs the eight-candidate [verifier](verifier.mjs) with the existing ranker output. The verifier may choose another field from the same approved tool, or defer.
4. The phone records a proposal. No proposed tools execute. Termux reads temperature for the benchmark itself.

No new transformer training was needed. [embed.mjs](embed.mjs) ran the existing exported ranker on the Mac. [fit.py](fit.py) fit the classifier on the earlier rank study, using two-field examples versus ordinary clean and typo examples. The threshold was fixed on the earlier candidate study to flag about 10% of accepted ordinary requests. It flagged 11 of 113 there and 293 of 445 accepted two-field examples. Both sets became development data. The fresh test came after the [frozen plan](protocol.md) and weights.

## Evidence and limits

All methods ran in rotating order on each prompt on an unplugged OPPO Find N5, through Termux Debian, with both models resident. The 17 runtime file hashes matched. Temperature probes reported 36.2°C. Times exclude startup, network transport, tool calls and response generation. Eight selective measurements exceeded 100 ms, with a maximum near 1.31 seconds. All samples remain in the results. The cause of those stalls was not established. The 6.25 ms median hides the cost when verification actually runs.

The holdout contains 24 wording frames × eight pairs × both orders × three instructions, plus 256 single readings, 256 ordinary guard examples and 32 freeform prompts. A complete trial requires two correct proposals and a pass. The overlap screen checked training and prior tests, rejecting normalized matches and character-trigram cosine similarity at or above 0.85. Maximum similarity was 0.797. These are synthetic examples sharing wording and vocabulary. Absolute rates may differ on live questions.

The paired change against ranking alone was −6.77 percentage points in wrong readings (exploratory 95% interval −12.76 to −1.95) and −7.29 points in correct two-field proposals (−12.11 to −3.39). The change in complete trials was −1.56 points (−3.91 to +0.78). Intervals use 10,000 paired resamples of whole wording frames. They do not account for multiple comparisons or other training seeds.

See [aggregate results](summary.json) and [paired intervals](intervals.json). For the private archive, run the following commands from the restored lab root to regenerate the analysis and inspector without a phone. Use fresh directories and new prompts for a new experiment.

```sh
shasum -a 256 -c cascade/frozen.sha256 cascade/blind.sha256 cascade/evidence.sha256
.venv/bin/python cascade/analyze.py
python3 cascade/report.py
node cascade/check.mjs
```
