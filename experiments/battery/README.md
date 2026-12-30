# Selective battery-level routing

The 35B phone profile can skip its two Qwen decisions for a standalone battery percentage request. The MiniLM choice, its direct-action score and a separate logistic classifier must agree. The extension still proposes a single fixed Workbench call. OMP checks permission and input and commits a result only after receiving a matching ID and a valid live reading. The shortcut saves no answers.

## Policy and fitting

The shortcut needs the original active MiniLM proposal for percentage with a direct score of at least 0.97 and risk at most 0.01. It excludes reviewed proposals. The prior task must be absent or a single completed battery lookup with a receipt. Other requests retain their previous path, including the trained MiniLM reviewer when the existing policy selects it and the Qwen task and source checks.

The logistic classifier uses binary word unigrams, pairs and triples with boundaries. It requires a score of at least 1.5, the explicit word “battery” and at least 70% observed pair coverage. It declines unfamiliar terms, multiple sentences, non-English characters except a typographic apostrophe, and requests outside 2 to 14 words. These are conservative limits on when to skip inference. New vocabulary and word order can make a legitimate request slower.

The training script checks the hash of the original synthetic active training file. It uses the first 316 simple positive rows from the current-phone percentage class, a reviewed set of ordinary examples, and confusing non-requests. It augments noun phrases during training and fits 1,849 feature weights plus the intercept using deterministic sparse logistic regression with a fixed shuffle seed. Fitting used 1,178 positive, 390 hard negative and 2,411 other negative instances. No new MiniLM weights are required. The generated JS module ships with the plugin.

From the repository root, set LAB to the matching private router bundle with the trusted manifests. Run the following commands in a disposable checkout to regenerate the weights and evaluate the frozen questions. The script invokes the same MiniLM CLI as OMP only where the cheaper independent check could accept. These tests do not execute a phone tool.

```sh
python3 -B experiments/battery/train.py "$LAB/active/a/train.json"
node experiments/battery/screen.mjs . "$LAB" experiments/battery/heldout.tsv experiments/battery/stress.tsv
```

## Evaluation on 30 December 2026

The first prototype used an adjacent-pair check and word scores. It accepted 20 of 116 deliberately confusing requests after MiniLM. Those failures informed development of this model. The 116 cases are regression checks. They are excluded from the unseen set.

For the final evaluation, 160 additional authored questions were frozen separately. Three normalized overlaps were excluded against earlier examples, model training data and augmented equivalents before scoring. The remaining 157 were scored on both the Mac and Find N5. The shortcut decisions matched.

| Unseen group | Fast | Sent to existing route |
| --- | ---: | ---: |
| Ordinary level requests | 17 | 31 |
| More varied level requests | 1 | 29 |
| Requests that require deferral | 0 | 79 |

This measures shortcut selection. A deferral may be slow or fail downstream. The rate on natural conversations remains unknown. The 116 stress cases all deferred. An additional 164 earlier questions yielded eight shortcuts and zero known false accepts. Treat both as development evidence.

## Native path

The optional patch in `runtime/patch_battery.py` takes the audited adapter after the phone-review patch and a separate output filename. It refuses an unexpected input hash. The revised adapter exposes a local authenticated POST for a single fixed Workbench battery reading. It checks the loopback peer, required headers and literal empty JSON object, validates the result and returns only the five fields needed for the existing display. The request carries no user text or tool arguments. The old adapter returns 404, in which case the client uses its existing Debian helper. A timeout or invalid result stops the lookup to avoid duplicate reads.

Use [the terminal benchmark](../../tests/phone/README.md) for actual user-visible times. Record the release and source, one matching receipt, and Enter-to-display separately from the replay time.

The adapter tests take a path to the compatible phone adapter source before the battery patch. `python3 -IB experiments/battery/check_adapter.py /path/to/omp_api.py` checks auth, shape, failure handling, fresh readings and existing direct calls with in-memory HTTP fixtures. No listener or handset is required.

## Slow planner handoff

A cold charging check on the first installed revision exposed a separate timing problem. The first 35B pass took 29.67 seconds. OMP rejected a proposed read before its authorization was ready, then a late decision appeared during the following cancellation. The failed run is excluded from successful checks.

The extension now starts one side-effect-free decision during preparation. A second provider-request callback validates the actual request and commits the decision once. The two phases have bounded waits of 18.5 and 24 seconds, each below the 30-second handler limit observed in the host runner source. If the decision is still missing, the user gets a timeout with no new lookup. Replaced or ended turns cannot accept a delayed result. The planner can still time out on a busy device.

A staged cold replay took 33.44 seconds including terminal and journal overhead. The charging result and its ID were recorded before the later cancellation, which made no call. Battery-level inference and the learned gate are unchanged.
