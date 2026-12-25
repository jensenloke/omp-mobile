# Can MiniLM find the requested reading?

25 December 2026 • omp-mobile prototype • NVIDIA GB10 → OPPO Find N5 CPH2671

Inspect the phone predictions (private run) · Per-question routes (private run) · [Study plan](protocol.md) · [Counts](summary.json) · [Localization](localization.json) · [Diagnostic counts](diagnostics.json)

## Decision

Keep this experimental. On 768 new questions mentioning two readings, the two tagged models found the exact requested phrase 140 and 112 times. They selected at least one piece of each reading on 326 and 353 questions. The exact criterion is strict, but even allowing partial selections of the target while avoiding the other reading gives just 273 and 241. The tagger often recognizes the topic without resolving the instruction.

For example, the first tagged model highlighted “battery level in percent” and proposed that reading in both versions of this held-out question.

> I've written down battery level in percent followed by charging versus discharging status. Read back only the former.

> I've written down battery level in percent followed by charging versus discharging status. Read back only the latter.

Both seeds failed all 96 ordinal pairs requiring correct proposals for both cues with the readings kept in place. Even the partial target-only measure failed all 96 such cue pairs in both runs. It is possible to pass the simpler order reversal by always picking the first noun phrase. Cue swaps catch that shortcut.

## What changed

The six MiniLM transformer layers were fine-tuned on the DGX Spark. The two tagged runs add 385 learned parameters to score every non-special token in the same encoder pass. Training labels mark the requested reading phrase, including any typo. A correction, exclusion or position word can point to it. This tests reference resolution for battery and storage readings only. It does not evaluate the boundaries of arbitrary user instructions.

The network learns from positive token labels and empty labels for paired deferrals. A sigmoid weights each token. The field classifier uses 65% normalized sentence vector plus 35% normalized weighted token vector, normalized again. The other six heads still use the sentence vector. Token highlighting uses a fixed probability of 0.5 and can include disjoint selections. The confidence, context and tool checks are unchanged. No new routing patterns were added. A tag alone grants no permission to run a tool.

Each control uses the same seed, input batches, reversal penalty and field labels, with the token objective and weighted pooling disabled together. The comparison measures their combined contribution. Seeds 125 and 218 are paired across arms. The previous swaploss model also has a different training set. Comparisons with older approaches include that change.

Training had 19,478 rows including 8,870 earlier rows and a pool of 2,652 four-row groups. Of these new rows, 5,304 have a marked phrase and 5,304 have no requested reading. Sampling draws 745 groups per epoch for six epochs. Some training rows repeat. Counts describe the pool, not unique samples seen per run. Only the new groups supply token supervision.

## Evidence and limits

All weights, thresholds and phone inference code were hashed before test authoring. The separate test has 24 wording frames in four families, eight field pairs per frame, two orders and two cues. Also included are 128 clean single requests, matched typos, 256 corresponding deferrals and 32 freeform prompts. Normalized matches and groups with character trigram TF-IDF cosine at least 0.85 against the screening corpus were excluded. The largest retained similarity was 0.83645. The labels and target offsets stayed on the host. These are synthetic prompts with shared vocabulary and one author. They are not independent field traffic.

Intervals in the report resample whole frames 10,000 times, pairing the methods. The displayed 98.33% intervals adjust for three routing measures within a comparison. They do not adjust for all models or estimate unseen-user performance. The matched gain in both-order success was 1.56 percentage points (−1.82 to +5.21), and 2.08 points (−1.30 to +5.47) on repeat. Relative to the previous swaploss model the first gain was 1.04 points (−6.77 to +8.59). None establishes an improvement.

Exact phrase matches coincided with 96 correct proposals and 44 passes in the first seed, 79 correct and 33 passes in the repeat. An exact match requires knowing the answer and cannot be used as a live gate. On 256 deferrals the models highlighted something 219 and 223 times. The execution policy reduced these to 10 and 12 unwanted proposals overall. The benchmark runs routing only. No proposed user tool calls were executed. Termux battery reads were used for thermal monitoring.

## Reproduce the analysis

From the lab root use the following commands. Keep the current phone and Spark directories intact. Training and benchmark launchers reuse completed outputs, so use fresh directories for a new experiment.

```sh
shasum -a256 -c span/frozen.sha256 span/blind.sha256 span/evidence.sha256
python3 span/verify.py
python3 span/audit.py
.venv/bin/python -W ignore span/analyze.py
python3 span/localize.py
python3 span/diagnose.py
.venv/bin/python -W ignore span/tracecheck.py
python3 span/validate.py
python3 span/report.py
node span/check.mjs
```

Summary by-kind arrays give correct proposals, unwanted proposals, wrong readings and total proposals. Methods without field outputs have null field scores. A pass leaves the prompt with the assistant. Raw field guesses are diagnostic only.

## Timing and independent checks

The 320-prompt rotating run reproduced all 1,280 original route and field decisions. Tagged median was 5.54 ms (p95 8.07), control 5.00 ms (7.28), swaploss 4.94 ms (7.08) and focus 4.86 ms (7.15). The first tagged cold probe took 331 ms from the harness start. These timings exclude tool execution and answer generation. During the full sweep the battery reached 40.5°C between runs and the guard paused until 39.5°C. The rotating run recorded 39.5°C throughout.

The first tagged model proposed 250 correct and 60 wrong readings on the 768 competing-field requests, leaving 458 to the assistant. The repeat proposed 250 correct and 71 wrong. On ordinary requests the previous swaploss model answered 63/128 clean and 54/128 typo prompts correctly versus 42 and 43 for the first tagged model. The earlier model's second seed also tied the best tagged score of 102 pairs. Regex deferred on all 768 competing-field requests and all 256 intended deferrals.

The phone checked 91 assets. Recomputing the heads in NumPy from the phone's own token vectors reproduced all 480 sampled top-field choices, every tagged selection and all logits within 0.000002. Node ONNX Runtime 1.20.1 on macOS and the phone agreed on 480/480 top fields and 239/240 tagged selections. A separate Mac Python ONNX Runtime 1.32.0 check agreed on 191/240 tagged selections. These are cross-runtime differences upstream of the scoring heads. Their exact cause is unresolved. The phone outputs are the primary evidence. See tracecheck.json and parity.json.
