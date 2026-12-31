# Phone task selection

Development checkpoint, Find N5. The 384-dimensional quantized sentence encoder is frozen. A deterministic generator produces synthetic training examples for general help, RAM attribution, reference turns and photo metadata. Four multinomial logistic heads predict intent, list versus count, folder concept and time concept. Numeric values are parsed separately. The mixed head combines normalized learned word and character features with MiniLM. The other two variants are diagnostics. No head can grant permission or supply a command or a raw path.

## Reproduce training

Use an empty working directory and set OMP_REPO to this checkout and OMP_ENCODER to the previously verified router lab containing the pinned encoder. The input file names below must remain relative to this working directory. The encoder stays on the host. Only the dense and sparse feature files, labels and trainer are needed on the training machine.

```sh
exp="$OMP_REPO/experiments/conversation"
python3 -IB "$exp/generate.py" "$exp/excluded.sha256" > train.json
node "$exp/embed.mjs" train.json "$OMP_ENCODER" > emb.f32
node "$exp/vectorize.mjs" train.json
cp "$exp/train.py" .
shasum -a 256 -c "$exp/inputs.sha256"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB train.py
node "$exp/package.mjs" . conversation-weights.json
```

The fit used CPython 3.12.3, NumPy 2.1.0 and SciPy 1.18.0 on an ARM64 DGX Spark with a 900 MiB memory limit. The existing inference workloads stayed running. The generator produced 21,941 distinct synthetic strings after normalized overlap exclusion. Four training hashes were removed. The generator output SHA-256 was 7b834170e99ecd0b8065b2ae8e58798555ad3fde7b8afcdd62b884c87ad3aa9c. Encoder output may vary across CPU platforms. The packaged candidate model has SHA-256 ef7698a3948f2cf26de5368f6a2652feae27ec4b53d7caf1b90493c146e37b71.

The 71-item development comparison is a tuning aid. After three rounds the MiniLM-only, sparse-only and combined intent heads classified 64, 65 and 68 cases correctly. These figures do not measure tool execution, handoff, permission handling, full conversations or real-world accuracy. Test the complete release with a fresh comparison set before rollout. Never train on a user's session or on the held-out evaluation labels.

## Execution boundary

The 35B plugin checks the active tool schema before prompting. The optional phone adapter patch accepts only the closed request for one metadata lookup. It can propose a call. It cannot read any folder. OMP checks exact arguments and a one-use approval. Continuation can recover a task and its original evidence from the current branch. It cannot recover consent. Checks list one folder without recursion. They omit hidden files, links and unsupported extensions. Dates use the device time zone and file modification times. Camera capture times, image interpretation and identification of per-app RAM consumers remain outside this operation.
