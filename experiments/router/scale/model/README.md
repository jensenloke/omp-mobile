# MiniLM tool ranking and selective review

This experiment trains two small neural heads on **frozen MiniLM embeddings**. The 20 tool IDs are shared across the 2, 10 and 20 tool conditions. The caller controls catalog availability, trusted permissions, argument validation, fallback and execution. A tool ID by itself grants no permission to act.

## What ran where

- A Mac computed normalized 384-dimensional embeddings for the training and development prompts with the same quantized MiniLM file and existing WordPiece tokenizer as the device. The encoder and tokenizer were left unchanged. No routing patterns were added.
- A DGX Spark fitted the proposer and reviewer heads and selected thresholds on its CPU. The Spark was under memory pressure, so the container used two CPUs with a 1,600 MiB memory limit and networking disabled. Neither the Spark GPU nor transformer weight fine-tuning was used.
- Seed 226 is the primary model. Seed 473 checks sensitivity to initialization and batch order on the same data. Both use the same embedded question at runtime. A run that times the exported inference function includes the second seed's head computations. The seeds are correlated and provide no additional independent test questions.

## Data and training

`prepare.py` creates 4,583 synthetic training and 662 synthetic calibration rows from separate phrase columns in `phrases.txt`. They use separate sentence frames and slot values. After lowercasing and retaining only alphanumeric characters, there are no duplicate prompts across the two splits. Variants still share templates, vocabulary and related concepts. Some phrasings are artificial. The 'typo' group attempts a random adjacent transposition in the tool phrase and can affect the slot itself.

The training and calibration rows contain direct requests, typos, changes of mind, cancellations, multi-tool requests and unsupported actions. A target of `skip` means a single requested reading cannot be supplied by this tool catalog. Eligibility by trusted permission and correctness of extracted arguments are separate checks outside the model. Neither head learns an argument extractor.

Each head scales the input by eight and projects 384 inputs into 96 tanh units with 10% dropout during training. The proposer predicts a softmax over 20 tools and `skip`. The reviewer learns 20 independent sigmoid outputs, one per candidate tool, with its own projection. It scores whether the requested tool alone should be approved. Positive labels get weight 13. Negatives get weight one plus five times the detached sigmoid score to emphasize hard negatives. A `skip` example has no positive candidate. The reviewer sees neither the generated answer text nor the execution result. This design cannot recognize unseen tool IDs without retraining.

Training uses AdamW for 32 epochs, batch size 128, weight decay 0.02, initial learning rate 0.004 and learning rate 0.001 for the final eight epochs. The two saved heads take 311,588 bytes per seed in float32.

## Decision and calibration

For each seed, a grid search on the calibration rows awards one point for a correct tool, deducts eight for a wrong tool and assigns zero to abstention. The eight-point penalty is a modeling choice for a conservative prototype. Ties favor fewer errors, then lower thresholds. Only a non-skip top class clearing the proposal cut reaches the reviewer. Both seeds selected 0.99 for the proposal and 0.99 for approval. These are raw score thresholds, **not** estimated probabilities of success. The development objective chose zero calls for the proposer without a reviewer. The 1.01 cut in that diagnostic policy makes this explicit.

`infer.mjs` exports `load()` returning an async function of the question text. It returns the full tool ranking excluding `skip`, the accepted primary and repeat choices (`choice` and `repeat`), and diagnostic scores. `score` is the top softmax value including the skip class. A ranking can be available even after abstention. Input that the existing encoder cannot tokenize or that exceeds its 64-token cap including special tokens returns an empty ranking and two abstentions.

## Calibration diagnostics only

These figures were used to select policy thresholds. They are unsuitable as benchmark results or estimates of live accuracy. All 662 rows used the full 20-tool catalog. Of these, 415 have a single target and 247 expect abstention.

| Seed | Target ranked first / 415 | Target in top three / 415 | Entered reviewer | Right calls | Wrong calls | Skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 226 | 350 | 407 | 169 | 99 | 5 | 558 |
| 473 | 353 | 410 | 171 | 91 | 5 | 566 |

Ranking ignores the skip class. Of 100 changes of mind, the primary model called only twice and got one wrong. Four additional mistakes were partial responses on multi-tool requests. The second seed made two wrong calls on corrections and three on multi-tool requests. In `dev-summary.json`, `denied` counts calls where the label was `skip`, independent of any permission context. Agreement on the final decision was 622/662 including shared abstentions.

## Reproducing the run

Use a fresh lab directory with these sources under `scale/model/`, the existing `selective/encoder.mjs`, `model_qint8_arm64.onnx` and `vocab.txt`. The run used Python 3.15.0 and Node v26.12.1 with onnxruntime-node 1.20.1 on the host and PyTorch 2.14.0+cu132 on aarch64 Linux on the Spark. The script assumes a macOS host with key-based SSH access to the Spark, Docker and a local `vllm/vllm-openai:qwen4` image containing PyTorch and NumPy on the Spark. Adjust those environment-specific settings as needed. The image tag can change over time.

Run these commands from `experiments/router/` in an isolated copy. Install the package-lock dependencies with `npm ci` and set `SPARK_HOST` to your configured SSH host alias. Only the Spark transport script was parameterized for publication. The training and runtime sources match their original hashes. The scripts write datasets, feature files, model weights and logs into the model directory.

```sh
python3 scale/model/prepare.py
node scale/model/embed.mjs
bash scale/model/spark.sh
node scale/model/verify.mjs
python3 scale/model/audit.py > scale/model/dev-summary.json
```

The Spark script creates a private remote directory and verifies input and output SHA-256 manifests during transfer. Its remote path is kept in the local `spark-path.log`. The saved policy files include training time, so their hashes can differ on reruns. `verify.mjs` compared all 41 probabilities on every development row against each seed's PyTorch output with maximum absolute difference below 0.000002. It also compared decisions for every 32nd row after re-embedding on the host. This check covers host inference arithmetic and saved heads. It does not establish phone parity or end-to-end correctness.

The included `reference.json` records the original SHA-256 values for inputs, exported heads, policies, development parity arrays and runtime dependencies, along with the host verification results and both policy files. You can verify the synthetic prompt hashes and published aggregates offline with `python3 scale/model/check.py` without weights, network access or a Spark.

The original `runtime.sha256` lists the frozen runtime files relative to the lab root. Check an original deployment with `shasum -a256 -c scale/model/runtime.sha256`. The training input and output manifests use paths relative to `scale/model/`. Keep raw weights, vector dumps, machine paths and logs out of public source commits.
