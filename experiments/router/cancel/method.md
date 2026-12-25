# How the cancellation experiment works

## Training

An intent can change inside a single message. We trained the verifier on three variations of the same pair of fields. A user can keep the original request, switch to the other reading, or cancel both. A second group pairs withdrawal of a single request with reinstatement. Roles reflect the instruction in force at the end. The named readings in these new training examples are either requested or rejected. The prior pool still supplies neutral mentions and absent candidates.

The two starting checkpoints were the previous candidate-conditioned models with seeds 125 and 218. The DGX Spark mounted them read-only. It continued training each for three epochs on 6,832 prior questions and 3,136 new ones. The total was 9,968 distinct questions. Each example sampled three candidates including all named fields. The six transformer layers and classification head changed, while the input embeddings stayed fixed. The classifier started from the matching trained head. The earlier ranker stayed fixed.

The Spark used PyTorch, BF16 mixed precision, AdamW, batch size 32, an encoder learning rate starting on a schedule peaking near 0.00001 and a classifier rate near 0.00075. Training took about 16 seconds per run on the GB10. The Mac exported both models as INT8 ONNX graphs and checked the Spark hashes for the parents, heads and updated weights.

## Separating the gate and verifier

The first stage is the unchanged ranker with its existing confidence and permission checks. When it passes to the assistant the verifier cannot overturn that decision. If it proposes a reading, the logistic gate sees the ranker embedding. The earlier gate learned to distinguish competing readings from ordinary ones. For the revised gate we added the new training examples as cases that merit verification. The threshold uses the same earlier calibration set and rule. Both gates flagged 11 of 113 accepted ordinary calibration cases.

The verifier evaluates all eight candidate readings together in a batch. It must find one requested reading at probability at least 0.80 and all others below 0.20. It may change the selected field only inside the authorized tool. No matching patterns were added. The experiment interprets one complete message at a time. It does not cancel an operation that has already started or resolve a new turn against earlier chat history.

The comparison changes one component at a time. The original cascade and fine-tune-only variants use the old gate. The gate-only and combined variants use the new gate. The repeat uses the second verifier seed with the same ranker and gate. Checking every approved proposal isolates the cost of skipping verification. The veto control passes flagged proposals straight to the assistant. Raw verifier rows omit first-stage policy and serve as diagnostics.

## Evaluation and replay

The [protocol](protocol.md) and weights were frozen before authoring a new synthetic test. The holdout includes 256 matched triples, 96 withdrawal/reinstatement pairs, 128 clean ordinary requests with paired typos and 64 other prompts that should defer. The phrases are new but the domain and author are shared. The closest screened character-trigram similarity was 0.730, below the 0.85 exclusion threshold. Only question strings were sent as test inputs.

To avoid repeating the same transformer passes, the phone scored each verifier once per question and applied the different routing policies to those outputs. It then executed six real routing paths in rotating order over the first 320 shuffled questions, checking each answer against the full sweep. Timings measure warm routing with the models resident, excluding transport, device calls and text generation. All proposed reads were simulated. Separate battery probes monitored temperature.

The paired intervals are exploratory. We resampled whole wording frames within each kind 10,000 times, retaining both field orders and all field pairs. Sixteen two-field frames and twelve one-field frames limit how widely these results can be generalized. In particular, the examples are not independent samples of users. No operating point was selected using this holdout.

Run the offline checks in the private restored lab with `bash cancel/finish.sh`. The public source checkpoint excludes test text, raw model predictions, phone logs, binary weights and generated reports. The test scripts assume existing lab paths. Use new output directories for new experiments so that cached training jobs cannot be mistaken for fresh results.
