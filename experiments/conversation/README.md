# Phone task selection

Development checkpoint, Find N5. The 384-dimensional quantized sentence encoder is frozen. A deterministic generator produces synthetic training examples for general help, RAM attribution, reference turns and photo metadata. Five multinomial logistic heads predict intent, list versus count, folder concept, time concept and which folder mention is active. The reference vocabulary comes from annotated synthetic folder spans. Independent predictions must agree before offering a choice between competing locations. Numeric values are parsed separately. The mixed head combines normalized learned word and character features with MiniLM. A separate scope reviewer shares the same tokens and embedding. It can ask for a clarification or block a proposed check. The two single-input variants are diagnostics. No head can grant permission or supply a command or a raw path.

## Reproduce training

Use an empty working directory and set OMP_REPO to this checkout and OMP_ENCODER to the previously verified router lab containing the pinned encoder. The input file names below must remain relative to this working directory. The encoder stays on the host. Only the dense and sparse feature files, labels and trainer are needed on the training machine.

```sh
exp="$OMP_REPO/experiments/conversation"
python3 -IB "$exp/generate.py" "$exp/excluded.sha256" > train.json
node "$exp/embed.mjs" train.json "$OMP_ENCODER" > emb.f32
python3 -B "$exp/locations.py" > anchors.json
node "$exp/vectorize.mjs" train.json
cp "$exp/train.py" .
shasum -a 256 -c "$exp/inputs.sha256"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB train.py
mkdir reviewer
python3 -IB "$exp/applicability.py" train.json "$exp/reviewer-excluded.sha256" > reviewer/train.json
cp anchors.json "$exp/train.py" reviewer/
(
  cd reviewer
  node "$exp/embed.mjs" train.json "$OMP_ENCODER" > emb.f32
  node "$exp/vectorize.mjs" train.json applicability
  shasum -a 256 -c "$exp/reviewer-inputs.sha256"
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB train.py
)
node "$exp/package.mjs" . conversation-weights.json reviewer
```

The fit used CPython 3.12.3, NumPy 2.1.0 and SciPy 1.18.0 on an ARM64 DGX Spark with a 900 MiB memory limit. The existing inference workloads stayed running. The generator produced 37,060 distinct synthetic strings after normalized overlap exclusion. Thirteen generated question hashes were excluded. Historical positive training examples come from the original phone-checks training sources. No original phone chats are used. The generator output SHA-256 was e60c286eef6388acafb674e13bb70b31c586ed33d0fc4f143ba71fb69e6261ba. Encoder output may vary across CPU platforms. The five proposal heads alone have packaged SHA-256 679e2db78ae0a870d761d444200317975721dd2d83a9796eca385fd5913c3407. The reviewer used 30,909 synthetic rows, including 16,453 reused proposal-training embeddings. Its other examples deliberately contrast withdrawals, references to earlier actions, unsupported date ranges, different sorts, multiple requests and other locations. These two training counts overlap. The reviewer training set has SHA-256 50b747e7e7eed11c182d356c8f894f84d6c9a673587b3a244fd67b06977e0512. The combined 761,032-byte file has SHA-256 7137b39b8fba51c428b08ef3bc444f4a4464e49b7020dec3f331604cfb0a4fac.

The 71-item development comparison is a tuning aid. After five rounds the MiniLM-only, sparse-only and combined intent heads classified 65, 69 and 71 cases correctly. These figures do not measure tool execution, handoff, permission handling, full conversations or real-world accuracy. Test the complete release with a fresh comparison set before rollout. Never train on a user's session or on the held-out evaluation labels.

## Execution boundary

The 35B plugin checks the active tool schema before prompting. The optional phone adapter patch accepts only the closed request for one metadata lookup. It can propose a call. It cannot read any folder. OMP checks exact arguments and a one-use approval. Continuation can recover a task and its original evidence from the current branch. It cannot recover consent. Checks list one folder without recursion. They omit hidden files, links and unsupported extensions. Dates use the device time zone and file modification times. Camera capture times, image interpretation and identification of per-app RAM consumers remain outside this operation.
