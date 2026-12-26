# What went wrong when Qwen chose between two tools?

**OPPO Find N5, 26 December 2026.** The original Connect request completed 10 of 20 live questions. A short decision through the same Connect server completed 19, as did MiniLM with that fallback. This change is confined to the opt-in omp-mobile readings client. General LocalFrontier tool calling, permissions and the server are unchanged.

## Diagnosis

The messages-only engine gets function descriptions and a generic example of a parameterized call in a system prompt. Our two tools take no arguments. In the phone logs, Qwen sometimes chose the right function but put it in a JSON fragment or a tag the server could not use. Sometimes it supplied an invented reading without a call. PR #8's parser can recover a missing outer closing tag after a complete function. It correctly rejects those other malformed calls.

We replayed three selected failures from the [earlier pilot](../live/README.md). Against the two original tools, none produced a valid decision. With just the relevant tool and automatic selection, two succeeded. For the charging question Qwen invented conflicting values even with one tool. Tool count alone cannot explain the failures. Changes in the number of tools also change the prompt length and contents.

On four development cases, requiring one of three functions including a no-action option worked once. Adding full function demonstrations also worked once. On six development items, single-letter codes worked once, descriptive words five times and three short demonstrations with descriptive words six times. These are small overlapping diagnostic sets. They informed the design and do not count toward the held-out results. [Diagnostic totals](diagnostics.json)

## Client change

For this two-read mode Qwen now classifies the final request via an ordinary Connect chat completion. Three examples demonstrate storage, cancellation and battery. A normal stop with exactly one of `battery`, `storage` or `skip` after trimming whitespace is required. The client maps an accepted decision to the same fixed workbench read. It never accepts a generated measurement, arbitrary executable text, a partial response, or a tool call in this mode. An incorrect but well-formed choice remains possible. Use only for user-authorized standalone battery and storage requests. No added regex or MiniLM changes.

## Same-set comparison

[Protocol](protocol.md) and implementation frozen at 41dc468 before authoring the set. One candidate was replaced before scoring for overlap. All 24 final messages passed screening against 276,439 prior entries with maximum trigram cosine 0.806, below 0.85. Only unlabeled questions went to the phone for this benchmark. The prior Connect request is an additional control. Same 20 live questions and four withdrawals, one run per cell. The earlier pilot used different questions.

| Path | Complete /20 | Exact /20 | Clean skips /4 | Median completed | Median all live attempts |
|---|---:|---:|---:|---:|---:|
| Previous Connect tool calls | 10 | 0 | 0 | 27.98 s | 28.44 s |
| New Connect chooser | 19 | 0 | 4 | 16.04 s | 16.08 s |
| Existing rules | 1 | 0 | 4 | 2.08 s | 0.011 s |
| MiniLM + selective reviewer | 10 | 10 | 4 | 1.61 s | 0.219 s |
| MiniLM + Connect chooser | 19 | 10 | 4 | 2.78 s | 7.94 s |

A complete answer includes every requested field. An exact answer includes only requested fields. Connect and the existing rules return a whole tool group. MiniLM chooses a single field. Rules abstained on 19 live questions and MiniLM on 10. Fast abstentions lower the all-attempt median. None of the methods attempted a read after cancellation. The original protocol returned four errors on withdrawals, while every other path cleanly skipped.

The original protocol had six HTTP 500s, seven unverified replies and one abstention across 24 trials. The new chooser and hybrid each gained ten live answers and lost one relative to the original. On a request for the main shared volume's capacity Qwen began an Android API explanation and hit the 16-token cap. Both rejected that incomplete decision. Both completed 6/6 conventional questions, 5/6 paraphrases, 4/4 corrections and 4/4 two-field requests. All multi-field requests were within one tool.

## Time and limitations

* On nine live successes shared by all three Connect-based paths, median times were 28.15 s for original tools, 15.92 s for the new chooser and 1.73 s for the hybrid. This subset favors requests the old method handled.
* The hybrid handled ten readings directly (median 1.60 s) and completed nine via fallback (17.08 s). Its 14 Connect requests included the four cancellations and one failed live decision. On 15 matched warm successes the chooser and hybrid medians were 16.04 s and 1.93 s. Median prompt processing across all original calls was 21.36 s versus 13.12 s for the chooser. Shorter prompts, demonstrations, output format and token budget changed together, so the test cannot isolate one cause.
* Qwen4-35B-A3B Fast, official v0.7 libraries and final PR #8 Connect harness (2f8606d) on loopback, simulated settings and test grants, real reads in Debian/Termux. Time includes routing, any inference, workbench and local formatting. It excludes SSH, JS and MiniLM startup, and the installed APK UI. No second generation after the read. The device paused for temperature after trials 35, 75 and 110. Logs show four Qwen loads on the control, three on the chooser and two on the hybrid. Charging state varied. Single observations and a small synthetic mix do not establish general reliability or a typical user latency.

[Full aggregate results](summary.json) include error counts, temperature observations and paired comparisons. Run `python3 experiments/router/choice/verify.py` from the checkout to verify the public counts.

## Private replay

Run diagnostics.py and score.py from the private lab root with the archived choice directory. For a new run, start from an unused device lab containing the frozen active bundle, workbench dependencies and the combined probe. Use screen_live.py with a fresh private questions file and previous datasets. Seal inputs.json, test.json and questions.txt with SHA-256 in choice/frozen.sha256 and inputs.json separately in choice/inputs.sha256 using paths relative to the lab root. Set OMP_ROUTER_DIR to that root. From the checkout use Bash to run run.sh and get-logs.sh. Use resume.sh only for the same interrupted run. Never run two probes concurrently. Test labels, generated replies, device traces, keys and model weights are excluded from this public checkpoint.
