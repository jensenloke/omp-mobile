# Picture input on the Find N5

1 January 2027.

## Verdict

The 35B model supports images. The installed engine cannot use them, and neither can the newest Android release. An adapter or plugin change alone cannot fix this.

A local path with the installed Qwen3.5 4B plus a projector file is plausible. It has **not** run on the phone.

## Evidence

| Claim | Where |
| --- | --- |
| Installed 32K engine is TensorFold `android-0.4.3`, commit `98508fb`, plus a long-context patch | `build-long.sh`, `long-engine.patch` in the private phone project |
| Its library entry points take a JSON string of messages, with no image argument | `ThinkOffApp/TensorFold@98508fb` `vulkan_m1/vk_android_chat.zig` |
| Its engine takes token ids only and looks up each embedding by id | same commit, `vulkan_m1/vk_engine.zig:3239,3435,3562,3850` |
| No vision code under `vulkan_m1/` | same commit, and `android-0.8` `e7908ac`: search for `vision`, `image`, `pixel_values` finds nothing |
| Newest app (LocalFrontier 0.9, `644dd8e`) pins `android-0.8` and refuses images | `engine-pin.json`; `ConnectServer.java:252` "Images are not supported by TensorFold Connect yet." |
| Qwen4 35B images exist in TensorFold's Mac (Metal) server, not in Android Vulkan | `ashhart/TensorFold` commits `74f3abd`, `badd65f`; receipts in `docs/receipts/qwen4-35b-vision` |
| The desktop Vulkan engine `engines/vulkan_tf` targets AMD on Windows and Linux. Its Qwen4 files have no vision code | its `README.md` |
| 0.9 "Dreamworld" pictures are generation, not input | release note `v0.9` |

## What is missing in the Android engine

1. Picture decode, resize and patch cutting.
2. The vision tower: 27 layers, width 1152, patch 16, merge 2 (published `config.json`, no deepstack), with its weights loaded.
3. The merger that projects to width 2048.
4. One image placeholder token per merged patch, and replacing those embeddings in the Vulkan and Hexagon prefill paths.
5. Two-dimensional positions for the picture (M-RoPE).
6. A library entry point that accepts picture bytes, and a prompt cache that tells two pictures apart.

This is engine work for the TensorFold maintainers, not for this plugin.

**Risk to check:** the chat template may turn a picture part into vision marker tokens with no picture behind them. The model would then guess. Keep the adapter's rejection of non-text parts.

## Cheapest offline alternative

The installed `qwen3.5-4b-q4_0.gguf` (2,583,221,408 bytes, same size as unsloth's file) is a vision model. llama.cpp b13171 is installed. Only the projector is missing.

| Choice | Model | Projector | New download |
| --- | --- | --- | --- |
| Installed 4B (try first) | 2.58 GB | `mmproj-F16` 0.67 GB | 0.67 GB |
| Qwen3.5 2B Q4_0 | 1.21 GB | 0.67 GB | 1.88 GB |
| Qwen3.5 0.8B Q4_0 | 0.51 GB | 0.20 GB | 0.71 GB |
| SmolVLM2 500M Q8_0 | 0.44 GB | 0.11 GB | 0.55 GB |

These are file sizes from the Hugging Face repositories (all Apache 2.0). Running memory is not published and not measured.

The 4B does not fit beside a loaded 35B: 3.3 GB of weights against about 4 GB available, with 1.5 GB to be kept free. So the 35B is unloaded first, and the next 35B turn pays a cold load.

## What is built

- `runtime/vision_look.py`: one named PNG or JPEG, up to 8 MiB, 4096 px a side. Off unless `OMP_MOBILE_VISION_PROJECTOR` names a local file. Private Unix socket, no network address. Cancel and timeout kill the model. A failure is an error, never another reading or provider.
- It is **not** wired into the plugin or adapter, and the OMP profile still says `input: [text]`. Wire it only if the probe passes.

## Phone probe

Copy `experiments/vision/phone_probe.py`, `runtime/vision_look.py` and `runtime/phone_review.py` into `~/vision-probe` on the phone. Run in native Termux with nothing else generating. `engine` and `small` refuse to start above 38.5 C or below 1500 MiB free.

```sh
cd ~/vision-probe
python3 phone_probe.py static | tee static.jsonl
python3 phone_probe.py engine | tee engine.jsonl
python3 phone_probe.py small --projector ~/vision-probe/mmproj-F16.gguf | tee small.jsonl
```

The projector (needs the owner's yes, 672 MB):

```sh
curl -fLo mmproj-F16.gguf https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/e87f176479d0855a907a41277aca2f8ee7a09523/mmproj-F16.gguf
echo "cd88edcf8d031894960bb0c9c5b9b7e1fea6ebee02b9f7ce925a00d12891f864  mmproj-F16.gguf" | sha256sum -c
```

| Part | Expected time (a guess) | Expected result |
| --- | --- | --- |
| `static` | under 10 s, no model load | text model names found, no `visual.*` names |
| `engine` | 2 to 6 min | `sees_pictures: false` |
| `small` | 4 to 12 min | unknown. This is the real question |

Pictures are generated in memory or a temporary folder: four questions, each with two pictures that need different answers, then the same words with no picture. Pass means all 8 ran and at least 7 are right. Each row records seconds, temperature, lowest free memory and any error or crash. Free memory is phone-wide, so other apps affect it.
