# Live battery and storage reads on the OPPO Find N5

26 December 2026. The [opt-in client](../../../src/readings.js) and [protocol](protocol.md) were committed at 939b59a before writing the new questions. The hybrid returned every requested reading on 16 of 20 live requests. Ten answers contained exactly the requested field. Six supplied additional fields from the same tool. No path ran a read on any of four withdrawals. This is a pilot, not a release recommendation.

| Approach | Complete /20 | Exact /20 | Clean cancellations /4 | Median on complete answers | Median on all 24 trials |
|---|---:|---:|---:|---:|---:|
| Qwen via Connect | 7 | 0 | 1 | 26.06 s | 25.32 s |
| Existing rules | 4 | 0 | 4 | 1.83 s | 0.008 s |
| Active MiniLM and reviewer | 10 | 10 | 4 | 1.76 s | 0.101 s |
| MiniLM with Connect fallback | 16 | 10 | 1 | 1.96 s | 21.30 s |

The all-trial median includes immediate abstentions and errors. The completed-only median covers different questions for each method. Neither establishes a general speedup. The rules and MiniLM alone abstained on 16 and 10 live requests respectively. The hybrid's median over all 20 live attempts, including failed ones, was 11.56 s. Its ten direct answers took a median 1.65 s. Its six successful fallbacks took 25.37 s. On the five questions both Connect and the hybrid completed with a warm server, the respective medians were 24.90 and 24.85 s. Only one of the seven shared successes took the MiniLM shortcut.

## What failed

The hybrid completed six of six conventional questions, five of six paraphrases, three of four corrections and two of four two-field requests. It called Connect 14 times. Among ten live fallbacks, three returned HTTP 500 and one declined. Three of four withdrawn requests returned unrecognized text and one cleanly skipped. All four caused zero workbench reads. The client requires an exact SKIP or a valid structured call. Even SKIP with a trailing period was counted as an error. A future protocol could offer an explicit no-action choice.

Connect alone returned ten HTTP 500s and five unverified replies across the 24 trials. Examples included a bare tool name and a claimed battery reading with no tool call. The client rejected both. The merged PR #8 fix can recover a complete function missing its outer close. It cannot recover arbitrary text safely. The earlier parser stress tests and this model's ability to generate a valid call measure different things.

## Conditions and limitations

* The same 24 new authored messages were used across paths. No normalized duplicates against the 276,415 comparison entries, maximum character trigram similarity 0.734. Only shuffled text reached the device. One observation per cell. The mix deliberately exercises difficult requests. There were no real user messages or general reasoning tasks.
* All paths call the same local workbench and format verified results. Connect chooses between two zero-argument tools, returning the complete battery or storage group. The existing rules select those groups too. MiniLM selects one field. A group can cover the right field alongside unwanted extras. No free-form model output counts as a reading.
* The OPPO CPH2671 ran the final combined PR #8 Connect test server (2f8606d) on loopback with test grants, Qwen4-35B-A3B Fast, v0.7 native libraries and 4K context. Real inference and reads ran on the phone. No installed APK UI, production grants, interactive OMP startup or second generation after a successful read. The benchmark invokes the same answer function as the CLI. The CLI also passed a separate on-device battery check.
* Timings include routing, local HTTP when used, real workbench execution and answer formatting. Exclude process and MiniLM initialization. The phone paused at 39°C after 56 trials and resumed at 35.5°C. No measured cell was discarded. Rotating order still placed seven cold model loads on Connect alone and none on the hybrid. Native logs distinguish those calls. Median warm Connect time across all 17 warm attempts was 24.15 s.
* [Machine-readable results](summary.json) include failure counts and paired comparisons. Questions, readings and credentials are excluded from Git. Timing traces record field names and outcomes without the underlying values.

## Running and checking

Run `python3 experiments/router/live/verify.py` from the research checkout for public aggregate checks. For a private replay run `python3 /path/to/experiments/router/live/score.py` from the evidence directory containing live/. The script checks the 96-cell matrix, pairs engine counters with inference calls and regenerates the HTML report.

The device scripts assume the existing private Debian router lab, the prior PR #8 probe and a configured SSH alias. Use a fresh lab for new runs. Set OMP_ROUTER_DIR to the local lab root, run screen_live.py from that lab with the private questions file and previous datasets, then create live/inputs.sha256 and live/frozen.sha256 for the inputs and labels. Run run.sh from the checkout with Bash. After an interruption use resume.sh only for the same frozen set once the old process exits. Collect engine logs with get-logs.sh. The separate bundle.sh copies just the pinned router assets from the original private lab. The operator must supply ONNX Runtime Node and their own authorized Connect setup.
