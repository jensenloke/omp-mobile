# Candidate-conditioned MiniLM on the OPPO Find N5

Inspect all predictions (private run) · Role labels (private run) · Per-question routes (private run) · [Frozen plan](protocol.md) · [Matched changes](overlap.json)

## Decision

Keep the candidate model experimental. It identified absent readings more reliably than the single-pass control, but it did not consistently improve the three named roles. It also missed cancellations and lost many correct proposals when combined with the prior ranker.

| Model | Named macro F1 | Requested F1 | Rejected F1 | Mentioned F1 | Both named roles correct | All eight correct |
|---|---:|---:|---:|---:|---:|---:|
| Cross | 74.8% | 66.9% | 80.5% | 77.0% | 633 | 621 |
| Single pass | 72.5% | 66.0% | 78.2% | 73.3% | 599 | 368 |
| Cross, repeat | 72.8% | 64.2% | 79.3% | 74.9% | 592 | 572 |
| Single pass, repeat | 73.4% | 66.0% | 79.7% | 74.5% | 615 | 358 |

The two exact counts are out of 1,152. For the first seed, the difference in macro F1 was +2.28 percentage points (paired 95% interval −2.25 to +6.84). On repeat it was −0.60 points (−5.89 to +4.20). The six absent fields per prompt are excluded from this primary score. The cross-encoders correctly recognized 6,877 and 6,870 of 6,912 absent fields, compared with 6,419 and 6,390 for the controls. That is why the all-eight metric improves much more than the named-role score.

## How it works

We trained two variants at seeds 125 and 218. The cross-encoder reads the question with a candidate description, with a separator between them. The phone batches all eight descriptions, including readings unrelated to the question. The single-pass control shares one embedding across eight linear classification heads. The models predict requested (R), explicitly rejected or cancelled (X), merely mentioned or left unselected (M), and absent (A). For example, choosing the first of two items leaves the second as mentioned unless it is explicitly excluded. Both fields can be requested in a multi-tool training example.

The Spark fine-tuned all six transformer layers plus a new classification layer for five epochs. There were 6,832 distinct training texts. Each epoch supervised three candidates per question including all named fields and sampled absent ones. Both arms used matching shuffles and candidate samples. Training reused earlier template and vocabulary material plus new examples of cancellations, context and positional references. It did not use the held-out labels. No new routing regex or heuristic candidate extraction was introduced.

For the routing comparison we used a fixed, conservative integration. Require exactly one candidate with request probability at least 0.80 and every other request probability below 0.20. Also require the earlier ranker to authorize the same tool. A role model can change the field within that tool, or decline the proposal. It cannot open a previously blocked tool. The extra model pass and its timing are included in routing results. The inspector's raw view applies just the role thresholds for new models, and uses the top field for older ones. Direct comparisons of those two raw definitions need care. The raw scores for role models are independent of the earlier ranker.

## What the extra check did

On 768 two-field requests the previous ranker made 374 correct proposals, 13 wrong ones and 381 passes. The first candidate model fixed two of those 13 mistakes and declined the other 11. It also declined 121 previously correct proposals. On repeat, it fixed one error, declined 12, changed one correct proposal to a mistake and declined 162 correct ones. The reductions in errors came primarily from passing more questions to the assistant.

| Model | Correct /768 | Wrong /768 | Unwanted /384 | Complete trials /384 |
|---|---:|---:|---:|---:|
| Prior ranker | 374 | 13 | 58 | 98 |
| Cross with ranker | 255 | 0 | 27 | 63 |
| Cross with ranker, repeat | 212 | 1 | 30 | 45 |
| Single pass with ranker | 83 | 0 | 17 | 21 |
| Single pass with ranker, repeat | 82 | 0 | 14 | 12 |
| Cross alone, diagnostic | 335 | 7 | 70 | 87 |
| Cross alone, repeat diagnostic | 306 | 9 | 65 | 80 |

The role-only rows come from replaying the fixed thresholds on phone scores. They do not authorize execution. A complete trial needs the right reading on each of two requests and a pass on the third. The first candidate model matched both named labels on 221 of 288 exclusion prompts but only 82 of 288 positional prompts. Neither seed completed any of the 96 positional trials.

The following are actual held-out questions. Both cross-encoders agreed on these cases.

- “I want absolutely nothing about battery percentage. I'd like a live reading of battery health status.” Both correctly rejected percentage and requested health.
- “Look up battery charging state please. Hang on, I won't need that or battery percentage after all.” Both treated charging state as requested even after cancellation.
- “Here's the order I have them in, storage already used then total disk size. Run the check on entry two.” Both called the two readings merely mentioned.

## Evidence and limits

The 1,696 new synthetic prompts were written after freezing the model files, policy and inference code. An overlap screen against training, calibration and previous test corpora excluded normalized matches and groups with character-trigram TF-IDF cosine similarity of 0.85 or more. The maximum retained value was 0.7691. Only text was sent as test input. The primary set covers 24 wording frames, eight field pairs, two orders and three instructions, giving 1,152 prompts and 2,304 named labels. Separate checks cover 128 simple requests, 128 matching typos, 256 matched deferrals and 32 freeform questions. These extra checks have routing labels only.

Uncertainty intervals use 10,000 paired resamples of whole wording frames. The three routing measures have 98.33% intervals within each comparison. The test is synthetic with shared templates, one author and uneven representation across fields. It does not measure live-user accuracy. No proposed tool ran. The benchmark read battery temperature for monitoring.

## Reproduce the analysis

Run from the lab root. Keep current model directories intact as the training and phone scripts resume existing work. USB transport used a temporary forwarding port for the session. The older method named fields shared its output name with the field vocabulary file. Its separate runner changes only the output stem to fieldsResult. The original inference and policy remain frozen.

```sh
shasum -a256 -c candidate/evidence.sha256
bash candidate/finish.sh
.venv/bin/python candidate/replay.py
```

The [confusion matrices](roleSummary.json) use actual rows and predicted columns in R, X, M, A order. The [routing summary](summary.json) by-kind arrays contain correct, unwanted, wrong and total proposals. Null entries indicate methods without field predictions.

## Phone timing and verification

On the OPPO Find N5 CPH2671, rotating the order over 320 prompts gave the following warm routing times. All 1,280 decisions agreed with the full sweep. The temperature check recorded 38.6°C throughout the rotating run. The fixed-order full sweep began cooler, so use the rotating run for comparisons. These times exclude startup, actual device reads, transport and generation.

| Method | Median | p95 |
|---|---:|---:|
| Candidate-conditioned plus ranker | 44.56 ms | 57.29 ms |
| Single-pass control plus ranker | 12.51 ms | 16.33 ms |
| Ranker | 6.47 ms | 8.49 ms |
| Earlier word tagging | 7.14 ms | 9.30 ms |

The phone checked 111 model and runtime assets. We independently reconstructed the learned classification heads from phone embeddings on every 17th prompt. All 3,200 role decisions across the four models matched. The original regex router deferred on all 1,696 prompts. Unfamiliar wording was deliberate, so the result is specific to this challenge set.
