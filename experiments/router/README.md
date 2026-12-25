# On-device routing experiments

Research checkpoint after the balanced spelling and field selection study, 25 December 2026. This directory is outside the published npm package. The app does not import these prototypes.

## What the checkpoint contains

- The baseline and deployed snapshots preserve the exact routing code used for comparisons. The classifier, policy, capability, multitask and abstain directories cover earlier approaches.
- Contrast and selective contain the MiniLM training, hard-negative sampling, calibration and ARM export experiments.
- Natural and variations contain the real-question and synthetic variation benchmark harnesses. Transfer retrains on earlier variations.
- [Balanced](balanced/protocol.md) contains the latest training and phone evaluation. [Summary](balanced/summary.json) and [field diagnostics](balanced/diagnostics.json) contain aggregate results.

The latest run compared 29 methods on 1,216 generated prompts on an OPPO Find N5. Among 256 misspelled eligible requests, Focus chose the correct reading 129 times and a wrong reading five times. Expanded scored 132 and nine. On 256 misspelled deferrals, Focus proposed 13 reads and Expanded proposed ten. Neither method answered both directions correctly in any of 64 reversed pairs. Keep both experimental.

In the balanced summary, count arrays use the order correct proposals, unwanted proposals, wrong readings. The main counts cover 1,024 matched prompts. The other sections cover 128 reversed requests and 64 freeform prompts. Timing arrays give median, 95th and 99th percentile milliseconds for a single pass. The protocols describe the comparisons chosen before testing.

## Local checks

From this directory run `python3 check_source.py` with Python 3.10+, Node.js and Bash. This checks syntax and aggregate counts offline without opening device data or starting training.

## Reproducing a private run

The source checkpoint deliberately excludes evaluation corpora, message history, raw decisions, generated HTML, device logs, installed dependencies, model weights and tokenizer assets. A fresh clone supports the offline checks. Replaying the historical experiment requires the corresponding private lab archive or equivalent inputs. Restore a private archive in a separate directory, outside the public checkout, keeping its original file layout and hashes. Source whitespace may differ from archived hashes.

The original lab used Node with onnxruntime-node, Python with NumPy, SciPy, scikit-learn, ONNX, ONNX Runtime and safetensors, and PyTorch on a DGX Spark. The base encoder is sentence-transformers/all-MiniLM-L6-v2 at revision fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9. Install the locked Node dependencies separately for the target platform. Run scripts from the lab root.

For the balanced study, prepare.py reads the earlier selective and transfer inputs. spark.sh runs four training jobs and exports ARM models. The phone harness uses the existing Termux Debian sandbox. analyze.py and diagnose.py read retained logits, and report.py builds an interactive local report. Some generation scripts rewrite other scripts. Use fresh run directories for new experiments because the launchers resume cached checkpoints.

Review shell scripts before use. They assume preconfigured SSH aliases named dgx-spark and oppo-find-n5, write to remote lab directories and can run GPU jobs. The live probes perform actual phone reads. The optional history tools require OMP_HISTORY_ROOT pointing at an explicitly chosen private directory. Their output and reports containing individual prompts must stay private.
