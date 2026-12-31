# Phone task selection

Development checkpoint, Find N5. The 384-dimensional quantized sentence encoder is frozen. A deterministic generator produces synthetic training examples for general help, RAM attribution, reference turns and photo metadata. Five multinomial logistic heads predict intent, list versus count, folder concept, time concept and which folder mention is active. The reference vocabulary comes from annotated synthetic folder spans. Independent predictions must agree before offering a choice between competing locations. Numeric values are parsed separately. The mixed head combines normalized learned word and character features with MiniLM. A separate scope reviewer shares the same tokens and embedding. It can ask for a clarification or block a proposed check. The reviewer checks both the mixed representation and the word and character features alone. No head can grant permission or supply a command or a raw path.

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
mkdir reviewer subject complete purpose period follow act
python3 -IB "$exp/applicability.py" train.json "$exp/reviewer-excluded.sha256" > reviewer/train.json
python3 -IB "$exp/subject.py" reviewer/train.json "$exp/subject-excluded.sha256" > subject/train.json
python3 -IB "$exp/complete.py" subject/train.json "$exp/complete-excluded.sha256" > complete/train.json
cp anchors.json "$exp/train.py" complete/
(
  cd complete
  node "$exp/embed.mjs" train.json "$OMP_ENCODER" > emb.f32
  node "$exp/vectorize.mjs" train.json applicability
  shasum -a 256 -c "$exp/complete-inputs.sha256"
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB train.py
)
python3 -IB "$exp/control.py" train.json "$exp/control-excluded.sha256" > purpose/train.json
cp anchors.json "$exp/train.py" purpose/
(
  cd purpose
  node "$exp/embed.mjs" train.json "$OMP_ENCODER" > emb.f32
  node "$exp/vectorize.mjs" train.json control
  shasum -a 256 -c "$exp/control-inputs.sha256"
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB train.py
)
python3 -IB "$exp/period.py" train.json "$exp/period-excluded.sha256" > period/train.json
cp anchors.json "$exp/train.py" period/
(
  cd period
  node "$exp/embed.mjs" train.json "$OMP_ENCODER" > emb.f32
  node "$exp/vectorize.mjs" train.json period ../vocabulary.json
  shasum -a 256 -c "$exp/period-inputs.sha256"
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB train.py
)
python3 -IB "$exp/follow.py" train.json "$exp/follow-excluded.sha256" > follow/train.json
cp anchors.json "$exp/train.py" follow/
(
  cd follow
  node "$exp/embed.mjs" train.json "$OMP_ENCODER" > emb.f32
  node "$exp/vectorize.mjs" train.json resume
  shasum -a 256 -c "$exp/follow-inputs.sha256"
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB train.py
)
python3 -IB "$exp/act.py" follow/train.json complete/train.json "$exp/act-excluded.sha256" > act/train.json
cp anchors.json "$exp/train.py" act/
(
  cd act
  node "$exp/embed.mjs" train.json "$OMP_ENCODER" > emb.f32
  node "$exp/vectorize.mjs" train.json resume
  shasum -a 256 -c "$exp/act-inputs.sha256"
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB train.py
)
node "$exp/package.mjs" . conversation-weights.json complete purpose period act follow
shasum -a 256 conversation-weights.json
```

The fit used CPython 3.12.3, NumPy 2.1.0 and SciPy 1.18.0 on an ARM64 DGX Spark with a 900 MiB memory limit. The existing inference workloads stayed running. The generator produced 37,060 distinct synthetic strings after normalized overlap exclusion. Thirteen generated question hashes were excluded. Historical positive training examples come from the original phone-checks training sources. No original phone chats are used. The generator output SHA-256 was e60c286eef6388acafb674e13bb70b31c586ed33d0fc4f143ba71fb69e6261ba. Encoder output may vary across CPU platforms. The five proposal heads alone have packaged SHA-256 679e2db78ae0a870d761d444200317975721dd2d83a9796eca385fd5913c3407. The reviewer used 30,909 synthetic rows, including 16,453 reused proposal-training embeddings. Its other examples deliberately contrast withdrawals, references to earlier actions, unsupported date ranges, different sorts, multiple requests and other locations. These two training counts overlap. The reviewer training set has SHA-256 50b747e7e7eed11c182d356c8f894f84d6c9a673587b3a244fd67b06977e0512. The 761,032-byte package with the scope reviewer alone has SHA-256 7137b39b8fba51c428b08ef3bc444f4a4464e49b7020dec3f331604cfb0a4fac.

The control classifier distinguishes a question about a previous action from a withdrawal or a different request. It uses 16,135 rows, including 5,622 from proposal training, with SHA-256 38f75a38ccd1372f7f2b50b4d40190574af723d712c05588874b271bdda1a323. It shares the existing 384 features and has its own sparse vocabulary. A request for progress can resemble a cancellation or a question about capabilities. If the last task finished and the corresponding receipts still verify, OMP can report what happened. Only a non-executing answer is eligible for conversion to progress. An uncertain stop can be checked by Qwen, and only an explicit progress label can change that response. A strong withdrawal also vetoes a photo proposal.

The intermediate pool uses 65,366 rows, including the 30,909 original reviewer examples. It contrasts requests for images with similar requests about other files and device readings. The pool SHA-256 is 575879016e5e80fa5b9107d779180d78397611fb4a38896efea6e3f23b71b14e.

The extra date classifier applies only to replies about a previous request. It distinguishes references to all the images from a request to include all dates. Its 20,962 examples use the proposal vocabulary, with training input SHA-256 3eb9633c5529f45de2a3a112a4b220e6eef93f8916c55f47e7c54424ff2ef2a9. Fresh requests retain the original date classifier.

The selected scope reviewer trains on a seeded sample from that pool plus matched variations that change who is asking, the target device, cancellation, file type, date comparison or a filter that would require seeing the image. Its 64,048 rows have SHA-256 685f58db5fa450731e7ca2c74ffd7c91302287b13752515671c11ee65facc671. For a supported scope, both classifiers must agree, each must score at least 0.60 and their average must reach 0.75. These thresholds were selected on development contrasts. They are not calibrated probabilities.

A navigation check distinguishes requests for a new page or retry from cancellations and questions about repeating a search. It uses 14,620 rows with SHA-256 cb3645cebb76c697905661da6978a0ca9de4e91d0677a50799390598ea62d6db. The broader speech act classifier uses these and other examples to recognise direct requests, mere mentions and withdrawals. Its 51,310 rows have SHA-256 94c0567cb9fc8a9575b16d8360cfa4da15359286967fe412483d2d5ed33e2a3c. Both classifiers see the same input and share training examples. Their agreement is a conservative decision rule. It gives no independent estimate of correctness.

A confident mention or cancellation can block a photo offer. For another page or a retry the original intent and both extra predictions must agree. Both extra scores must reach 0.80 and one must reach 0.90. The specialist can veto a requested continuation even if the broader classifier was sure. On disagreement OMP withholds the proposal. Each fresh read still needs a scoped confirmation.

There are 140,503 distinct normalized strings across the six training sets used for the packaged weights. The 1,580,774-byte package has SHA-256 9ada5e2dcadbe02660e71a4419db8833f61e27258c7463efe47c950fc7f29ea5. This size excludes the shared encoder.

The 71-item development comparison is a tuning aid. After five rounds the MiniLM-only, sparse-only and combined intent heads classified 65, 69 and 71 cases correctly. On a separate set of 44 development examples the respective progress and withdrawal classifiers scored 40, 41 and 42. These figures do not measure tool execution, handoff, permission handling, full conversations or real-world accuracy. Test the complete release with a fresh comparison set before rollout. Never train on a user's session or on the held-out evaluation labels.

## Execution boundary

The 35B plugin checks the active tool schema before prompting. The optional phone adapter patch accepts only the closed request for one metadata lookup. It can propose a call. It cannot read any folder. OMP checks exact arguments and a one-use approval. Continuation can recover a task and its original evidence from the current branch. It cannot recover consent. Checks list one folder without recursion. They omit hidden files, links and unsupported extensions. Dates use the device time zone and file modification times. Camera capture times, image interpretation and identification of per-app RAM consumers remain outside this operation.
