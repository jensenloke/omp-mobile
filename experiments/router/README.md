# On-device routing experiments

Research checkpoint through 28 December 2026. The [live comparison](live/README.md) tests an opt-in omp-mobile command that loads the active models from a separate trusted bundle. The ordinary chat path is unchanged.

[Clarification before Qwen](clarify/README.md) tested 120 fresh questions at 20 tools. A second MiniLM classifier withheld 67 of 71 unsuitable referrals but kept just 5 of 28 valid ones. The previous reviewer remains the research baseline.

[When to ask Qwen](dispatch/README.md) compares 11 approaches across 682 Find N5 trials. The tuned reviewer improved local tool selection on a larger diagnostic. At 20 tools it completed 21 of 24 supported requests with Qwen, compared with 22 for the previous reviewer. Both made two unnecessary reads.

Start with [Your first MiniLM experiment](FIRST-RUN.md) for the workflow, vocabulary, failure cases and recovery instructions.

[Final active instructions](active/README.md) covers the two-model fine-tune. On the Find N5 both new pairs blocked 448 of 448 cancellations and handled 145 of 448 changes correctly. Wrong readings rose from five to 26 and 16.

[Reviewer penalty experiment](pairguard/README.md) held the active router fixed. On the Find N5, wrong readings stayed at 27 or rose to 30. Both weighted reviewers had a median routing time of 6.83 ms.

[Choosing between two device tools](choice/README.md) compares the short decision with native Connect tool calls on the same 24 messages. Both the chooser alone and MiniLM with fallback covered 19 of 20 live requests.

## Experiment log

| Study | Question | Find N5 result on that study’s holdout |
|---|---|---|
| [Reversal](reversal/README.md) | Does changing the order change the answer? | The reversal penalty got 104 of 384 pairs right, versus 85 for its control. The repeat improved by one pair. |
| [Span](span/README.md) | Can it mark the requested words? | Exact on 140 of 768 requests, then 112 on repeat. |
| [Ranking](rank/README.md) | Can it choose a reading or neither? | 77 of 384 three-way trials, then 65. Both controls got 64. |
| [Candidate](candidate/README.md) | Can it label each reading separately? | Named macro F1 was 74.8% and 72.8%. The ranker alone completed more trials. |
| [Selective verification](cascade/README.md) | When should a second model check the ranker? | 306 of 1,696 prompts triggered verification. Wrong two-field proposals fell from 56 to 4, correct ones from 290 to 234. |
| [Cancellations](cancel/README.md) | Does the final instruction override the first one? | Unwanted proposals fell from 75 to 30 of 352. Correct changes rose from 35 to 56, with fewer correct reaffirmations. |
| [First-stage revisions](revision/README.md) | Can MiniLM spot a change of mind before verification? | Correct switches rose from 19 to 103 of 256 before verification. Only one survived. Unwanted proposals after cancellations fell from 50 to 19 of 352 in the two-stage system. |
| [Second-stage verification](rethink/README.md) | Can the verifier preserve a corrected choice? | Correct switches rose from 2 to 24 of 256, then 29 on repeat. Gains clustered in a few phrasings. Requiring agreement cut wrong switches from 22 to 15 in the first run. |
| [Single-answer reviewer](reviewer/README.md) | Can one proposal replace eight checks? | Correct switches rose from 49 to 97 of 256. Median routing on reviewed prompts fell from 36.91 to 12.19 ms. Four multi-reading requests were incompletely approved. |
| [Completeness review](whole/README.md) | Does one reading cover the whole request? | Partial answers fell from 62 to 59 of 288. Of those 59, 52 skipped review. Checking every proposal reduced errors to 17 at a cost to ordinary requests. |
| [First-stage sufficiency](suffice/README.md) | When should a proposal skip review? | Direct partial answers fell from 38 to zero, but 42 passed review. Unwanted proposals after cancellations rose from 5 to 17. |

Each study had fresh wording. Compare methods on the same test before drawing conclusions. Raw outputs and per-prompt HTML inspectors referenced by study notes are private archive artifacts.

## What the checkpoint contains

- The baseline and deployed snapshots preserve the exact routing code used for comparisons. The classifier, policy, capability, multitask and abstain directories cover earlier approaches.
- Contrast and selective contain the MiniLM training, hard-negative sampling, calibration and ARM export experiments.
- Natural and variations contain the real-question and synthetic variation benchmark harnesses. Transfer retrains on earlier variations.
- [Balanced](balanced/protocol.md) contains the spelling study training and phone evaluation. [Summary](balanced/summary.json) and [field diagnostics](balanced/diagnostics.json) contain aggregate results.

The balanced run compared 29 methods on 1,216 generated prompts on an OPPO Find N5. Among 256 misspelled eligible requests, Focus chose the correct reading 129 times and a wrong reading five times. Expanded scored 132 and nine. On 256 misspelled deferrals, Focus proposed 13 reads and Expanded proposed ten. Neither method answered both directions correctly in any of 64 reversed pairs. Keep both experimental.

In the balanced summary, count arrays use the order correct proposals, unwanted proposals, wrong readings. The main counts cover 1,024 matched prompts. The other sections cover 128 reversed requests and 64 freeform prompts. Timing arrays give median, 95th and 99th percentile milliseconds for a single pass. The protocols describe the comparisons chosen before testing.

## Local checks

From this directory run `python3 check_source.py` with Python 3.10+, Node.js and Bash. This checks syntax and aggregate counts offline without opening device data or starting training.

## Reproducing a private run

The source checkpoint deliberately excludes evaluation corpora, message history, raw decisions, generated HTML, device logs, installed dependencies, model weights and tokenizer assets. A fresh clone supports the offline checks. Replaying the historical experiment requires the corresponding private lab archive or equivalent inputs. Restore a private archive in a separate directory, outside the public checkout, keeping its original file layout and hashes. Source whitespace may differ from archived hashes.

The original lab used Node with onnxruntime-node, Python with NumPy, SciPy, scikit-learn, ONNX, ONNX Runtime and safetensors, and PyTorch on a DGX Spark. The base encoder is sentence-transformers/all-MiniLM-L6-v2 at revision fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9. Install the locked Node dependencies separately for the target platform. Run scripts from the lab root.

For the balanced study, prepare.py reads the earlier selective and transfer inputs. spark.sh runs four training jobs and exports ARM models. The phone harness uses the existing Termux Debian sandbox. analyze.py and diagnose.py read retained logits, and report.py builds an interactive local report. Some generation scripts rewrite other scripts. Use fresh run directories for new experiments because the launchers resume cached checkpoints.

Review shell scripts before use. They assume preconfigured SSH aliases named dgx-spark and oppo-find-n5, write to remote lab directories and can run GPU jobs. The live probes perform actual phone reads. The optional history tools require OMP_HISTORY_ROOT pointing at an explicitly chosen private directory. Their output and reports containing individual prompts must stay private.
