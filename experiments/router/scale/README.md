# Choosing among 2, 10 and 20 phone tools

**OPPO Find N5 · 26–27 December 2026 · research only**

Keep the full-menu chooser as the comparison point for further work. A MiniLM fast path before that chooser avoided six Qwen calls at 20 tools. It did not demonstrate a reliable overall latency advantage. Both paths made the same wrong read, choosing documents when asked for photos. Keep unattended dispatch experimental.

## How the test worked

The [frozen protocol](protocol.md) and seven paths were committed at 38f3fb6 before scoring. The starting client was 74b11ea. The [previous 24-question test](../choice/README.md) found 19 of 20 actionable questions completed by the flat chooser and hybrid, versus 10 by native Connect. Rechecking two old prompts on the phone reproduced a successful temperature read and a cancellation where the native client rejected extra prose after SKIP. Those two reproductions do not establish the old aggregate again.

The primary run contains **350 end-to-end trials** on 26 new, independently authored synthetic questions. Eight prompts appeared with 2 tools, 16 with 10 and 26 with 20. They include six, 14 and 24 actionable requests respectively, plus the same cancellation and historical question. Trial counts include repeated prompts across methods and sizes. Each cell was observed once. The order was shuffled and method positions counterbalanced within seven rounds. A further 14 decision-only calls tested menu sensitivity.

All methods ran in Termux on a CPH2671. Qwen4-35B-A3B Fast ran on the Find N5 through the loopback Connect harness with merged PR 8 code and simulated grants. This measures the research client, including actual workbench calls and local model inference. The installed APK and a production permission flow were outside the test.

```text
Trusted permission → available catalogue → one decision path
                                          ├─ existing rules
                                          ├─ Connect function schemas → one structured call
                                          ├─ full menu → Qwen → one ID or skip
                                          ├─ MiniLM → proposer → reviewer → answer or skip
                                          ├─ same reviewer → full-menu Qwen on abstention
                                          ├─ Qwen category → Qwen within category
                                          └─ MiniLM top three → Qwen
                            ↓
Scope check → typed literal and allowlist → one bounded read → verify → format
```

The DGX Spark trained neural proposer and reviewer heads twice, with different seeds, on a frozen quantized MiniLM encoder. The Spark used two CPU cores in a memory-limited container because of other workloads. The Mac embedded the 4,583 training and 662 calibration questions. See [training details](model/README.md). The exported timed path computes the repeat head too. This is a 20-tool classifier held constant across sizes. It is different from the earlier specialist that selected a single battery or storage field. The experiment tests catalogue availability, not learning never-seen tool definitions.

## Main results

Complete means the correct ID, typed argument, a verified read and every requested field. Exact also excludes extra result fields. For example, a three-name result rendered with sizes counts as exact at the declared tool-field level. The common renderer returns whole battery and storage groups, so those reads often include extra fields. Field exactness does not evaluate every nuance of a natural language answer. The fixture oracle compares the rendered string against 34 precomputed expectations. For changing device values we validate the returned workbench payload and requested fields, without a simultaneous second sensor measurement.

| Method | Complete at 2 | At 10 | At 20 | Exact at 20 | Clean skips at 20 | Wrong reads at 20 | 20 median / p95, all attempts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Existing rules | 1/6 | 1/14 | 1/24 | 0 | 2/2 | 0 | 8 / 16 ms |
| Native Connect | 4/6 | 11/14 | 17/24 | 13 | 0/2 | 0 | 141.2 / 168.1 s |
| Flat Qwen | 6/6 | 12/14 | 21/24 | 17 | 2/2 | 1 | 41.2 / 64.0 s |
| MiniLM + reviewer | 0/6 | 3/14 | 6/24 | 6 | 2/2 | 0 | 27 / 281 ms |
| Reviewer + flat fallback | 6/6 | 13/14 | 21/24 | 17 | 2/2 | 1 | 38.5 / 49.9 s |
| Category first | 6/6 | 0/14 | 0/24 | 0 | 0/2 | 0 | 13.0 / 24.6 s |
| Top three + Qwen | 6/6 | 6/14 | 7/24 | 3 | 2/2 | 0 | 20.1 / 41.3 s |

A fast skip or failed decision is included in the all-attempt times. At size two the hierarchy has only one category and the shortlist contains both options. They use the previous flat decision template. The two-tool result cannot establish whether either strategy scales.

* On the six repeated actionable questions, flat and hybrid both went **6 → 5 → 4** and native stayed at four. The flat and hybrid paths lost a battery temperature question at ten and a storage typo at twenty. On the eight introduced at ten, flat got seven and hybrid eight. At twenty both got nine of the ten newly introduced questions. Question mix matters. On all 14 positives shared between ten and twenty, flat stayed at 12 and native stayed at 11.
* At twenty, both leading methods got 9/11 device requests and 12/13 fixture requests. They completed 9/10 involving arguments. Native got 7/10 involving arguments. Strings were explicitly quoted and quantities were standalone digits 1–3. The client binds a literal from the question and checks its type and value against an allowlist. Native also has to supply the same literal. This task does not establish free-form argument extraction.
* The same 21/24 positives were complete for flat and hybrid (95% Wilson interval 69–96%). Each gained seven and lost three versus native (17/24, interval 51–85%, descriptive paired sign test p=0.344). This sample is too small to establish accuracy superiority or a safe rate of erroneous reads.
* On 14 answers shared between flat and native at twenty, flat was faster on all 14. The median paired saving was 88.59 s, or 74.38 s on the six warm pairs. On 21 shared successes, hybrid was faster than flat 11 times. Their respective medians were 39.66 s and 40.83 s. The median of the individual paired savings was only **0.23 s**. Among 17 warm pairs this was 1.06 s. Ordering, engine loads, charging and temperature varied.
* Hybrid used Qwen on 8/8, 13/16 and 20/26 attempts. The six direct successes at twenty had a median of 84 ms, including four fixtures and two real device reads. Its 15 successful fallbacks took a median 41.25 s. On those same six direct cases the flat chooser took a median 42.98 s. Four were fixture reads, two were RAM and Android release. None were battery or storage. On the 15 shared fallback successes, the actual Qwen requests were identical as parsed JSON objects and the hybrid was faster five times. The fast cases were different questions from the slow ones. Neither all-attempt timing nor that subgroup demonstrates a universal speed gain.

## Where it failed

* The two wrong attempts were on the same question. Both leading methods chose the largest **document** for the largest **photo**. Both IDs and quantities were legal. Both reads were confined to synthetic data. Parsing and result validation cannot prove semantic fit. In two more cases Qwen returned a bracketed label and prose asserting a temperature before a read. The client rejected both.
* At sizes 10 and 20 the category-first prompt failed at step one on all 42 trials. Twenty-five hit the generation cap, 17 returned an unrecognized format. Its short latency is time to failure. This is evidence against this prompt, not all hierarchical routing.
* MiniLM's top three contained the right tool on 23/24 actionable phone prompts at twenty. The original shortlist chooser only completed seven. It sometimes responded to a question directly instead of choosing one of the supplied IDs. The shortlist removed examples referring to absent IDs. It completed 1/16 when only the cancellation demonstration survived and 6/8 with a positive example. The questions differ between those groups. The [follow-up](followup.md) isolates the demonstration change.
* Native Connect produced seven HTTP 500 responses across 50 trials. Each followed generated markup the service could not accept. Other replies failed the client's stricter call contract. All 32 executed native calls had the correct ID and typed arguments. Of these, 27 had a raw opening tag without the outer closing tag, four had a closed outer block and one used a direct function block. This illustrates the accepted parser behavior without estimating a pre-merge counterfactual. There were no observed wrong native executions. The extra errors reduce usable coverage.
* Reversing the menu or keeping just names got both of two positive probes right at twenty, versus one of two for the normal menu. All three got both at ten. The two-tool comparison also included a standard-menu control. With two questions, lengths and exposures changing together, these probes do not select a winning order or establish a description effect.

## Did better examples repair the shortlist?

The original shortlist prompt supplied only the cancellation example whenever neither battery nor storage survived. We changed only the demonstrations, supplying one question and answer per retrieved ID, plus cancellation. A [locked development gate](followup.md) permitted a fresh confirmation after correct decisions rose from 4/6 to 5/6 positive calibration questions. Both variants made one false proposal on the two calibration negatives.

On **26 disjoint reserve prompts** at twenty tools, the retrieved set contained the right tool on 23/24 positives. These were decision-only tests and never executed a tool.

| Prompt | Correct typed proposals | Clean skips | Invalid replies or arguments | Median tokens | Median decision |
|---|---:|---:|---:|---:|---:|
| Original shortlist | 3/24 | 2/2 | 21 | 104 | 19.82 s |
| One example per candidate | 9/24 | 1/2 | 16 | 168 | 27.74 s |

Across all 26, the revised prompt won seven and lost two (two-sided sign test p=0.180). Thirteen revised responses reached the 16-token generation cap. Two more returned other text. Once the model picked an app-version lookup for an Android release question, and the client rejected the missing app literal. The cancellation was handled in both variants. The unsupported question stopped yielding a valid skip. Keep the result exploratory. The prompt costs more time and still misses most requests. See [development](dev-score.json) and [confirmation](confirm-score.json).

## On-device diagnostics

A 250-question set includes the 26 phone questions. Keep those samples separate. Mechanical overlap checks against 276,463 historical records plus all 5,245 training and calibration records found no normalized equality or character-trigram TF-IDF cosine similarity at or above 0.85. This screens surface overlap only. All test sets are synthetic.

| Available tools | Right at rank one | In top three | Correct approved proposals | False approvals on semantic negatives |
|---|---:|---:|---:|---:|
| 2 | 19/20 | 20/20 | 4/20 | 3/21 |
| 10 | 72/84 | 82/84 | 13/84 | 3/43 |
| 20 | 138/164 | 157/164 | 30/164 | 5/66 |

The five at twenty included three cancellations and two unsupported tasks. None of 22 corrections passed even though 20 were in the top three. The repeat seed yielded 26 correct proposals and three false admissions. The calibrated proposer without review chose to skip everything. No tools executed in these diagnostics. Trusted denials blocked all 224 checks across seven paths on 20 distinct questions. Denials test the client guard. They are separate from language-based cancellations.

The Spark trained an [additional veto](safety/README.md). On a disjoint 120-question phone challenge it reduced false proposals from 4/80 to 1/80, all cancellations. Correct positive proposals fell from 3/40 to 2/40. It still admitted a cancellation and left little useful coverage.

## Cost and operating conditions

All 255 Connect calls matched server records, 241 main and 14 probes. The median prompt grew from 197.5 to 426.5 to 732.5 tokens for native calls and from 123.5 to 192.5 to 260.5 for the flat menu. At twenty, median prompt processing was 128.34 s versus 38.99 s. There were no observed dropped messages or reused prefixes. The longest measured prompt was 739 tokens within the 4,096-token engine context. Prompt cost grew substantially within the available context. This experiment did not stress context exhaustion.

The 42 rotating processes included measured first-request model loads. At twenty, median cold/warm times were 150.65/139.01 s for native (six cold), 42.55/40.92 s for flat (four cold), and 49.89/40.55 s for hybrid calls to Qwen (two cold). Median MiniLM setup was 197 ms outside the timer. Engine startup RSS ranged from 3,433 to 6,256 MB. SSH and process startup are excluded. OS cache state was uncontrolled.

The 350 trial timers totaled 2 h 48 min across 6 h 22 min of wall time. Including the 14 sensitivity probes, pretrial samples spanned 6 h 33 min. Of 9,937 total seconds spent in 241 primary Connect calls, 8,498 seconds (85.5%) went into prompt processing. A temporary Termux CPU wake lock was introduced during the first block after Android suspended work. Thirty temperature pauses occurred between trials. Pretrial readings ranged from 33.6 to 38.9 °C. The hottest subsequent pause was 40.6 °C. Battery fell from 100% to 73% and returned to 100% with AC charging. The 166 unplugged and 198 AC samples do not support energy estimates by method. Treat timings as workload observations on one phone. Large p95 values can reflect a single slow attempt.

## Reproduction

The branch contains source, fixtures, trial design, training templates, hashes and aggregate results. Model weights, original evaluation questions, raw Connect responses and device records remain private. See [primary audit](audit.json), [summary](summary.json), [dry diagnostics](diagnostic.json), [telemetry](telemetry.json) and [challenge](safety/comparison.json).

1. Restore the private lab at its root. Verify the two blind manifests, challenge manifest, runtime digest and job hashes. The two seed heads can also be retrained as described in model/. The public scripts alone cannot recreate the private question sets.
2. Run plan.py to create the permuted job files. Place the Git client and experiment files under scale/app in the phone lab, with the runtime files placed at their manifest paths. Send only prompts and the trusted permission flag, plus scheduling metadata. Keep the answer key on the host. The phone must already have its approved Termux workbench, local Qwen model, pinned PR 8 probe and private key.
3. On a fresh lab use block.sh baseline, the Debian-bound offline.mjs and loop.sh live. Existing JSONL rows are resumed. Scored failures stay in the data. Run the separate probes only in the order described in followup.md. The phone processes requests without including credentials in the logs.
4. From the restored host lab run diagnostic.py, safety/check.py, telemetry.py, score.py, audit.py and report.py in this directory by path. The report is a standalone HTML file. Run check-report.mjs with Playwright to exercise the selectors on phone and desktop widths. Run node --test route.test.mjs tools/*.test.mjs from this source directory for the router and fixture tests.
5. checkpoint.sh final archives the pinned code, private evidence and runtime outside Git, then restores to an isolated directory and checks hashes and regenerated aggregates byte for byte.
