# Picture answers

The 35B cannot read pictures ([evidence](../vision/README.md)). Qwen 4B with a projector file does the looking.

**Ships only if `../vision/phone_probe.py small` passes on the phone.** Nothing here has run on a phone.

## What happens

1. Qwen's planner, or the existing reviewers, read the request as `visual`.
2. The file planner, when it runs, answers `look <source>` itself. Otherwise Qwen picks from `camera`, `screenshot`, `file`, `unclear`, `none`. Unclear gets one short question. A file name comes from the person's own words.
3. The adapter finds that one file. The exact path, size and date are shown. Cancel is the default and the choice expires after 18 s.
4. The 35B is unloaded, Qwen 4B with the projector answers once and is stopped. The reply says Qwen 4B looked and can be wrong.

PNG or JPEG, up to 16 MiB and 8192 px a side. A newer HEIC photo gets "another format", never an older picture. The answer goes to the screen only: no later model call sees it or the file name, and words in a picture cannot start anything.

On by default in the daily phone profile. `OMP_MOBILE_PICTURES=0` turns it off. Without the projector or adapter route the reply says it is not installed.

## Install on the phone

The planner prompt is unchanged. In native Termux, with nothing generating:

```sh
base=~/.local/share/local-ai-mobile
cp mmproj-F16.gguf $base/llama/
cp picture_service.py vision_look.py phone_review.py $base/
cp $base/omp_api.py $base/omp_api.before-pictures.py
python3 -IB patch_picture.py $base/omp_api.before-pictures.py omp_api.with-pictures.py
cp omp_api.with-pictures.py $base/omp_api.py
```

Then restart the adapter (stop its `serve` process, `python3 $base/omp_api.py ensure`). To undo: copy `omp_api.before-pictures.py` back and restart.

## Phone checks

| Script | Where | What | Time (a guess) |
| --- | --- | --- | --- |
| `node experiments/pictures/choices.mjs`, then the same with `held-out` | Debian, repo root | 36 tuning questions and 10 held-out ones through the real reviewers, planners and picture choice. No file touched. Pass: `wrong_looks` 0, 23 of 26 and 9 of 10 right | 10 to 20 min |
| `python3 phone_path.py` | Termux, after install | 8 small synthetic pictures and a 12 MP and 50 MP one through find and look, one cancel, then a 35B reply. Needs 38.5 C or below and 1500 MiB free | 8 to 15 min |

## Large pictures

llama-server shrinks a picture before encoding it. `vision_look.py` caps this at 1024 image tokens (about 1 MP), half of llama.cpp's Qwen default, so a 12 MP and a 50 MP photo cost the encoder the same. Small print in a large photo may be lost. The original is still decoded in full first: about 36 MB of pixels at 12 MP and 151 MB at 50 MP, with working copies on top. `phone_path.py` measures one of each.

Measured on the Find N5 on 1 January 2027 with synthetic pictures, model start included:

| Encoder | Tokens | 12 MP receipt photo | Answers |
| --- | --- | --- | --- |
| CPU, 4 threads | 1024 | 97 s | 1 of 1 |
| CPU, 7 threads | 1024 | 58 s | 1 of 1 |
| CPU, 7 threads | 640 | 35 s | 3 of 3 |
| NPU (`HTP0`) | 1024 | 10 s, then 3 to 5 s a question | 16 of 16 on five pictures |
| NPU (`HTP0`) | 2116 | 15 s, then 8 to 10 s a question | 11 of 11, stopped by heat |

The encoder runs on the NPU at 1024. `GPUOpenCL` crashed on start. Many looks in a row heat the phone: a run without pauses reached 44 C at the battery, and OPPO's heat protection closed the open apps. Keep pauses in any repeated test.

Neither presses the approval button. Check once by hand in OMP: ask about a picture you made for the test, approve, then try Cancel and Esc.

## Attached images

Not built. The profile declares `input: ["text"]`, and how OMP treats an attachment under that was not checked. To pass one through it would need: `image` added to the profile's input, which also has to hold for the `phone/*` entry kept in the user's own registry; the plugin taking the image part out before any provider sees it; a `find` variant that accepts bytes; and the same approval. A mistake there sends image bytes to the 35B adapter or, after a model switch, to a remote provider. That is not small.
