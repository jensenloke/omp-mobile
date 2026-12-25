# Reversed request study

Open report.html (private run) for the interactive comparison. This experiment runs in the router lab, separate from the production app. No new regular expressions, threshold tuning, deployment, cleanup or Git changes. The phone ran inference in Termux Debian, with no user tools invoked by the test questions. Dedicated battery probes monitored temperature.

## Decision

Keep SwapLoss experimental. Training on reversed examples improved both raw and accepted reversals over historical Focus, but changed the frequency of automatic proposals substantially. The matched control isolates the combined penalty more directly. Its comparison did not pass the rule frozen in [protocol.md](protocol.md).

- With seed 125 the penalty raised fully correct reversal pairs from 85 to 104 out of 384. The difference was +4.95 percentage points, with a paired 98.33% interval of +1.04 to +9.64. Wrong readings fell from 80 to 67 of 768, a difference of −1.69 points [−4.30, +0.39]. Unwanted proposals fell from 25 to 22 of 256, a difference of −1.17 points [−5.86, +1.17]. Both error intervals allow increases.
- With seed 218 fully correct pairs rose from 96 to 97, a change of +0.26 points [−4.43, +4.69]. Wrong readings went from 77 to 62 and unwanted reads from 29 to 22. Two seeds show sensitivity to training randomness. They are not independent test sets.
- Focus handled 5/384 reversal pairs with 30 hits, 8 wrong and 730 deferred on the 768 component questions. SwapLoss handled 104 pairs, with 304 hits, 67 wrong and 397 deferred. The gain over Focus includes increased willingness to act. The historical run also differed in training duration and batch size.
- The first seed's raw, ungated best guesses solved 225 pairs under SwapLoss versus 210 under SwapCE and 130 for Focus. Same-field guesses on both orientations fell from 140 to 126 with the penalty. On 317 questions answered by both new models, each answered 260 correctly. Which examples passed the policy explains the net change on individual questions. The repeat had different overlap counts.
- Position words remain a failure mode. For cues such as first versus second, SwapLoss got 0/96 cue-change pairs right after the policy checks and 5/96 before them. Inspect set 0 in the viewer for a failure and set 48 for a success. Set numbers start at zero.

## Training

All four runs were executed on the DGX Spark GB10. Each starts from the same MiniLM encoder and initial head. The six transformer blocks and seven prediction heads are trained for six epochs, with the input embedding table held fixed. Each update retains the earlier supervised rows, contrastive triples, balanced spelling groups, field loss and spelling consistency loss. Five additional groups per update each contain two valid requests with opposite field targets and two matching deferrals. The 1,404 new groups cross 36 sentence frames, 13 within-tool field combinations and three spelling conditions. These 5,616 rows include repeated deferrals. The sampler shuffles the 1,404 groups and uses 745 per epoch. Training source and checkpoints are retained in this directory. No test output was used for training or calibration.

SwapCE uses ordinary supervised field loss on both requests in each pair. SwapLoss also penalizes the dot product of the two field distributions after dividing logits by two. This is a differentiable estimate of agreement. A second term penalizes the weaker signed difference between the requested and rival field logits. This discourages avoiding agreement by picking an unrelated field. The objective is 0.7 times agreement plus 0.35 times softplus of 1.5 minus the weaker margin, averaged over the five pairs and added to the shared loss. The study evaluates the two terms together. Training data, sampling schedule and seed match within each comparison. Loss2 and CE2 use seed 218. All four retain the previous Div4 execution checks and fixed score threshold. Device inference uses the exported INT8 ARM ONNX encoder, CPU and a separate head.

## Held-out test

Models and evaluation rules were hashed before writing test frames. Each of 24 new English frame families uses eight field combinations. Four versions per combination cross the order of the two named fields with the cue indicating which one to retrieve. Each quartet has two reversal pairs and two cue-change pairs. For example, if the first version asks for X and the other names X but asks for Y, a successful switch requires both exact fields. The stricter all-four measure defeats a fixed-position shortcut. Choosing the right tool alone cannot distinguish fields of the same tool.

An additional 16 families cover 128 clean requests, the same 128 with a spelling error, and paired deferrals with and without the same edit. There are also 32 separately written synthetic prompts split evenly between requests and deferrals. Normalized duplicate checks and a maximum character-trigram similarity below 0.85 against historical data were enforced. Before inference, structural validation flagged a placeholder collision affecting words beginning with capital Y. It was fixed in the two affected test patterns, then the data were rebuilt, verified and hashed. There was no scoring of the malformed input.

All text is generated by the same assistant. The 1,312 prompts are correlated and do not measure real-user prevalence. Bootstrap intervals resample entire frame families, with separate sampling for the 24 reversal frames and 16 deferral frames. The three primary intervals use Bonferroni correction to approximate 95% simultaneous coverage. The repeat, other baselines, subgroups, overlap counts and raw field analysis are descriptive.

## Verification and artifacts

The phone uses a common shuffled order. Core models use one warmup and separate processes. The older methods run in batches. The speed check rotates four models across the first 320 prompts after five warmups and verifies every decision and field against the original pass. No network, startup, live tool call or assistant response time is included.

From the parent omp-router-demo directory, use the existing Python environment and Node installation to check the retained results.

```sh
shasum -a256 -c reversal/frozen.sha256 reversal/blind.sha256 reversal/evidence.sha256
python3 reversal/verify.py
.venv/bin/python -W ignore reversal/analyze.py
python3 reversal/inspect_pairs.py
python3 reversal/overlap.py
python3 reversal/validate.py
python3 reversal/report.py
node reversal/check.mjs
```

The summary arrays under by contain hits, false proposals, wrong readings and all proposals. Missing field metrics for tool-only methods are null. Paired change arrays give estimate, lower bound and upper bound in percentage points. The decisions CSV stores all proposals. Forced guesses are retained separately and never treated as authorization. Original artifacts, previous projects and remote training files remain in place. Use new directories for future runs because the launchers resume cached work.
