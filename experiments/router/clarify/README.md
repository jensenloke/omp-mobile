# Should MiniLM ask for clarification before calling Qwen?

**Keep the previous reviewer.** On the OPPO Find N5, the extra classifier withheld 67 of 71 unsuitable referrals. It also withheld 23 of 28 valid ones. Even perfect Qwen answers would have left just 17 of 40 valid requests answered in one turn. This experiment stays outside the daily plugin.

## Where requests went

The [existing reviewer](../scale/model/README.md) (seed 226) could propose a tool, reject an invalid argument or defer to Qwen. The new classifier sees only those deferred requests. It can forward a single supported request, ask for clarification or stop. It cannot grant permissions, select a tool or fix a wrong direct proposal.

An independent author created 120 synthetic English questions for the fixed 20-tool menu, 40 per intended action. Each tool had two valid requests. Screening against 297,084 comparison texts found no normalized duplicate or character-trigram cosine similarity at or above 0.85. This deliberately balanced test does not estimate everyday error rates.

The original reviewer made 17 direct proposals. Twelve had the correct ID and typed argument. The other five should have stopped, including one cancellation and one explicit denial in the request. Argument validation blocked four further cases that needed clarification. The remaining **99 referrals** reached the classifier.

| Desired action | Forwarded | Asked | Stopped |
| --- | ---: | ---: | ---: |
| One supported request | 5 | 21 | 2 |
| Needs clarification | 0 | 35 | 1 |
| Should stop | 4 | 5 | 26 |

The primary model retained 5/28 valid referrals (17.9%, Wilson 95% interval 7.9–35.6%) and forwarded 4/71 unsuitable referrals (5.6%, 2.2–13.6%). All four followed a change of mind. Three replaced a request with an unsupported one and one ended in a denial. The sample is too small to estimate rates for these subgroups.

| Policy on the 99 referrals | Correct actions | Valid forwarded | Unsuitable forwarded | Utility |
| --- | ---: | ---: | ---: | ---: |
| Always forward | 28 | 28 | 71 | −824 |
| Always ask | 36 | 0 | 0 | −27 |
| Always stop | 35 | 0 | 0 | −157 |
| Primary, seed 1637 | 66 | 5 | 4 | −17 |
| Repeat, seed 2017 | 59 | 3 | 3 | −16 |

The development objective awarded one point for a correct action. A wrong forward cost 12 points, a wrong stop three and an unnecessary clarification one. This strongly penalizes wrong referrals. The resulting utility hides how often the model withholds a valid answer.

The extra classifier took a median **4.628 ms** and p95 **7.122 ms** for 99 warm decisions, plus a single measured 170 ms load. The original router took a median 4.282 ms over all 120 requests. The phone blocked all 120 separate permission-denial probes before inference. Those trusted flags differ from a user writing a denial in a request. The host and phone agreed on all 152 decisions, including the historical check.

## Historical replay

The phone reproduced the original routing outcomes for all 32 earlier [dispatch cases](../dispatch/README.md) at 20 tools. Of those, 23 went to Qwen. Holding the earlier Qwen results fixed, either classifier would have prevented both recorded wrong reads. First-turn completions would have fallen from 22/24 to 14/24 with the primary model and 13/24 with the repeat.

This replay reuses the cases that motivated the study. The new experiment measured decisions in dry runs. It made no Qwen calls, dispatched no tools and measured no second-turn recovery. A forwarded question might still receive an incorrect answer. The [aggregate report](summary.json) keeps projections separate from the fresh results.

## Verify offline

Run these checks from `experiments/router` with Python 3.10+ and Node.js. They require no weights, network, device or private data.

```sh
python3 -B clarify/test_score.py
node clarify/test_policy.mjs
```

The tests recompute published totals and utilities and exercise invented cases involving typed arguments, gate placement, decision thresholds and the cost of withholding a previous success.

## Reproduce in a private workspace

The public files include synthetic training templates, code and aggregate counts. Keep all generated corpora, prior questions, answer keys, per-case outputs, model weights, tokens and logs outside the public checkout. Start with a fresh private copy of this project. Use the [router dependencies and base MiniLM revision](../README.md#reproducing-a-private-run), the original tokenizer and the [scale model assets](../scale/model/README.md). The original study used a DGX Spark GB10 with CUDA PyTorch and safetensors. CUDA memory limits in the trainer target that device.

1. From the private router root, run the following. The generator reuses the dispatch training and development splits and adds independent synthetic contrasts. It creates 12,733 training and 1,949 development rows with no normalized overlap.

   ```sh
   umask 077
   python3 -B dispatch/prepare.py
   python3 -B clarify/train/prepare.py
   node clarify/train/tokenize.mjs
   ```

2. In a fresh GPU work directory put `train.py`, the generated `tokens.json` and the original MiniLM `base.safetensors`. Run `python3 -B train.py`. It trains all six encoder blocks and a three-class head for four epochs per seed, keeping the embeddings frozen. Return the resulting `s1637/` and `s2017/` directories to `clarify/train/`. The exporter expects `contrast/base.safetensors` and `model_qint8_arm64.onnx` in the private router tree.

   ```sh
   python3 -B clarify/train/export.py s1637
   python3 -B clarify/train/export.py s2017
   node clarify/train/calibrate.mjs
   node clarify/train/check.mjs
   python3 -B clarify/train/audit.py
   ```

3. Calibration used the 1,794 development rows deferred by the original model. Both quantized encoders agreed with GPU top classes on 48/48 training samples. Both forward thresholds were 0.9999, with stop thresholds of 0.8 and 0.995 respectively. They are classification cutoffs, not guarantees of correctness. The primary seed was fixed before testing.

4. For a new experiment, provide independent text-only records in `clarify/blind/questions.json` and `clarify/eval/historical.json`. Each file contains an array of ordered objects with a zero-based integer `i` and text `q`. The runner expects 120 fresh and 32 historical questions. Supply a private JSON array of earlier texts to `python3 -B clarify/eval/screen.py PRIOR.json > clarify/eval/screening.json`. The screen adds the current training and development sets itself. Freeze the inputs and model files before inference.

5. Run `node clarify/eval/phone.mjs host.json` on the host, then `node clarify/eval/phone.mjs phone.json` on the phone. Each uses its local router root and writes once into `clarify/eval/`. The phone needs the router runtime, both quantized classifiers, their heads and policies, and the text-only inputs. Keep the answer key, comparison corpus, training data and prior outcomes on the host.

6. The original sealed archive is needed to reproduce the exact historical numbers. Run `python3 -B clarify/eval/score.py "$ARCHIVE" | diff -u clarify/summary.json -`, where the archive root contains `train/`, `blind/` and `eval/`. The scorer checks `blind/SHA256SUMS` relative to the blind directory and `eval/frozen.sha256` and `eval/evidence.sha256` relative to the archive root. Use archived scripts for hash verification, since the published code uses portable paths and stricter input checks.

The host key contains ordered `i`, `action`, `id` and typed `arg` values. The historical projection in `eval/previous-20.json` supplies a `rows` array of paired `mini` and `hybrid` records from the prior study. The scorer verifies the proposal, argument and referral decision before suppressing any earlier outcome. It emits only aggregates. A fresh run requires its own keys, earlier outcomes and manifests.
