# Your first MiniLM experiment

The practical question was whether a phone could answer a simple device question quickly and recognize when a small change in wording made that shortcut unsafe. Imagine “Check charge level, skip temperature.” Now reverse it. Then try “I changed my mind, skip both.” A useful router must change its decision with the request.

## Follow one question through the system

1. **The Mac prepares the lesson.** In [prepare.py](candidate/prepare.py) we generate examples with known answers. Each reading has a role. Requested means actively wanted, rejected includes cancellations, mentioned means background, and absent means the question never brought it up. [tokenize.mjs](candidate/tokenize.mjs) turns text into integer IDs using the same vocabulary as the phone.
2. **The Spark learns.** [spark.sh](candidate/spark.sh) copies inputs over SSH into a dedicated lab directory. The temporary Docker container uses the GB10 GPU and a read-only mount of the original base weights. Its Python entry point runs [train.py](candidate/train.py). The container image supplies the software environment. MiniLM is the model being trained.
3. **One training step** scores a batch, compares scores to labels and uses the resulting loss to update the weights with AdamW. We keep the input embeddings fixed and update all six transformer layers and the classifier. Five passes through the question set are five epochs. One training seed controls randomness. A second seed checks whether a result survives a different run.
4. **Save a checkpoint.** The Spark writes encoder.safetensors for the changed layers, net.bin for the classifier and run.json for the device and run statistics. These files need the original base and tokenizer. A Git commit preserves the code. The private archive preserves the exact experiment.
5. **The Mac prepares the phone model.** [export.py](candidate/export.py) inserts the trained weights into an ARM ONNX graph and quantizes matrix weights to 8 bits. Quantization can change answers. Measurements come from the exported model running on the phone.
6. **Freeze before the exam.** Hash the weights, code and thresholds before authoring new questions. Screen for earlier examples. Keep answer keys on the Mac. A test used to guide a new decision becomes development data for the next round.
7. **Measure the result.** The Find N5 runs ONNX Runtime in a Termux Debian environment. The harness records proposals without executing the requested tools. Termux battery probes monitor temperature. USB is optional when the SSH alias works over the network. The Spark needs no phone to train.

## Read the numbers

A correct proposal chooses the right tool and field. A wrong proposal returns another reading. An unwanted proposal acts when the assistant should handle the prompt. A pass leaves the question with the assistant. Count passes alongside mistakes because declining everything can make a router appear safe.

Macro F1 gives each named role equal weight. On the candidate test only two fields per question were named. Guessing absent everywhere would get six of eight labels right without understanding the request. We measure absent fields separately.

The median is the middle timing. The 95th percentile describes the slower end. Warm routing timings exclude loading, tool execution and response generation. A five-millisecond router does not mean a five-millisecond battery answer.

## Revisit a run without retraining

Run `python3 check_source.py` from this directory to check the public snapshot. For the exact private run, verify each archive with `shasum -a 256 -c SHA256SUMS` in its own directory. Extract the balanced lab archive into a new private workspace and overlay subsequent lab-delta archives in chronological order. Keep the original files untouched. Install compatible dependencies separately. From the restored lab root run `bash candidate/finish.sh` and open candidate/report.html. It reconstructs results locally from retained phone scores.

Before starting a new run, choose new local and remote output directories. Existing launchers can silently resume previously completed jobs. Check available unified memory and current GPU activity on the shared Spark. Do not stop another workload. Keep device addresses, private inputs and model files outside this repository. The training records describe the setup used here, not a turnkey installer.
