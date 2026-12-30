# omp-mobile

Use [Oh My Pi (OMP)](https://github.com/can1357/oh-my-pi) on Android to check battery and storage, find recent camera photos, or edit and test a small Python project. Run inference on the same phone with an OpenAI-compatible server. The plugin works in **Debian inside Termux** and leaves the OMP executable alone.

**Experimental · tested with OMP 19.6.1 and 19.7.1.** Bring a running inference server and your own model. This repository contains the OMP plugin, launcher, and bounded phone workspace. It includes no model weights, native inference binaries or private server credentials.

## Where this came from

Thank you to the **[Qwen team (@QwenDevs)](https://x.com/QwenDevs)** for [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) and to **[RadixArk](https://huggingface.co/RadixArk/Qwen4-35B-A3B-NVFP4)** for the NVFP4 quantization used in the OPPO experiment.

Thanks to **[Petrus Pennanen (@ThinkOffApp)](https://github.com/ThinkOffApp)** and the [TensorFold for Android / LocalFrontier contributors](https://github.com/ThinkOffApp/tensorfold-android). Their Android work and the [0.4.4 release](https://github.com/ThinkOffApp/tensorfold-android/releases/tag/v0.4.4) made the original on-device Qwen4 35B experiment possible. LocalFrontier already provides chat and [TensorFold Connect](https://github.com/ThinkOffApp/tensorfold-android/blob/main/connect/README.md) for OpenAI-compatible access.

The engine comes from [Ash and the TensorFold contributors](https://github.com/ashhart/TensorFold) via [ThinkOffApp's Android fork](https://github.com/ThinkOffApp/TensorFold). The OPPO development setup used a separate extended-context build based on the [engine pinned by 0.4.4](https://github.com/ThinkOffApp/tensorfold-android/blob/v0.4.4/engine-pin.json). Its 32K window is specific to that build. Installing this plugin does not extend a server's context.

Thanks also to the contributors behind [Oh My Pi](https://github.com/can1357/oh-my-pi) for the agent and extension API, [Termux](https://github.com/termux/termux-app) for the Android terminal environment, and [PRoot-Distro](https://github.com/termux/proot-distro) for running Debian on the phone.

**What this project adds** is the OMP integration. It starts a small tool set, requests approval for Bash, provides bounded file operations and handles some common failures of small models. It can also display queue and timing data from the development adapter. It is independent of the Android app and engine.

## Quick start with your own server

1. In native Termux, grant shared storage access with `termux-setup-storage` if you want photos. For battery data, install the matching Termux:API companion and the `termux-api` package. Check `termux-battery-status` there first.
2. Start your on-device server on loopback. It needs streaming OpenAI chat completions and tool calling. Check its model ID, port, context limit and key. Keep the server running.
3. Enter a Debian PRoot shell with OMP available on PATH. Use a regular user. Install Git, Bash, Python 3 and libseccomp2 using Debian's package manager. Then run the following in Debian.

```bash
git clone https://github.com/jensenloke/omp-mobile.git
cd omp-mobile
mkdir -p ~/.local/bin ~/projects/phone-lab
ln -s "$PWD/bin/omp-mobile" ~/.local/bin/omp-mobile
export PATH="$HOME/.local/bin:$PATH"
omp plugin install "$PWD"
omp plugin list
```

The linked checkout must stay in place. The launcher explicitly loads this extension with `-e` and disables unrelated extensions for that session. The plugin manager link makes `/phone` help available in ordinary OMP sessions. You can skip the manager link if you only want the launcher.

```bash
# Replace these examples with values from the server.
export OMP_MOBILE_MODEL=my-model
export OMP_MOBILE_PORT=8080
export OMP_MOBILE_CONTEXT=8192
# Only if the server requires authentication
read -rs -p 'Local server key: ' OMP_MOBILE_KEY
export OMP_MOBILE_KEY

omp-mobile local
```

The general profile connects to `http://127.0.0.1:PORT/v1`. Use a simple model ID containing letters, digits, periods, underscores, colons or hyphens. The launcher reserves up to 1,024 output tokens. Keep the declared context within the real server limit. If the server has no key, skip the two key lines. Avoid putting secrets in your shell history.

## Optional Hex dictation in the current conversation

With the Android bridge installed, tap **Hex** in Termux's extra keys or type `/hex` in a mobile OMP session. Speak, tap ✓ in Hex, then review the draft and press Enter yourself. Back or ✕ cancels. The key maps to F12, so other terminal apps still receive F12. Sending a prompt in a remote profile such as DGX sends the text to that profile as usual.

1. Install [Hex for Android](https://github.com/anomalyco/hex) with its offline model. Enable **Labs → Keyboard → Answer apps’ speech requests**. The bridge checks the OPPO Fix package first and the Preview package second. It uses Hex's [speech request activity](https://github.com/anomalyco/hex/blob/b174c41f60c4e06052a89055d2693eea7f366658/android/app/src/main/java/ly/anoma/hex/SpeechRequest.kt). The plugin does not use Vosk, the clipboard or an online recognition fallback.
2. With JDK 17, Android SDK 36 (build tools 36.0.0), `ANDROID_HOME` and your own standard Android debug keystore, run `bash android/hex/build.sh /tmp/OMP-Hex-Bridge.apk`. Install the resulting APK yourself on the phone. This source build requests no Android permissions. Hex handles microphone access. The bridge returns its result through a temporary local socket and checks the Termux UID.
3. Add `{key: F12, display: 'Hex'}` to one existing row of `extra-keys` in the active Termux properties file. Run `termux-reload-settings` and start a fresh mobile OMP session. Termux must be visible when you tap. The shortcut uses the Termux `am` executable and Python 3 in Debian.
4. To check the bridge from a foreground Debian shell without recording, run `python3 -IB runtime/hex.py --check` from the checkout. Look for `READY` and a Hex package name.

## Try it offline

After setup, switch on airplane mode, turn off Wi-Fi, disconnect USB and start a fresh `omp-mobile local` session. A local model can work without Tailscale. Model downloads, remote inference and SSH require connectivity.

- Ask “Check my battery charge and temperature.” Compare the result with Termux:API.
- Ask “Find my five most recent camera photos and show their filenames and sizes in bytes.” Verify the actual tool result. The lookup reads metadata, ordered by modification time. It does not inspect image contents.
- Ask “Which apps do I have installed? Tell me when the inventory was last updated.” With an optional snapshot, `/phone apps` shows its count and UTC timestamp directly. For names ask about one app at a time.
- Try `/phone photos 5` to list names and bytes directly in the OMP UI without inference.
- Ask “In phone-lab write a small Fibonacci function and test_fib.py. Run the tests and report the outcome.”

### Bash approvals

Only the OMP approval control can request permission for Bash. A model's reply cannot submit a command. If the reply claims an approval is pending or prints a command instead of calling the tool, the local plugin checks the recorded calls and results before presenting the final answer. Ask “I don't see the approval” to check what happened. This question never retries the command. A read-only Phone workspace result needs no Bash approval.

### Verified phone lookups

Ask “Check my storage and battery health” to get both readings in one call. “List the largest photos on my phone” returns up to ten files from DCIM/Camera sorted by byte size. The metadata lookup reads no image contents. It excludes other albums and cloud items.

On local profiles, short requests such as “List phone-lab”, “What’s my battery percentage?”, “Show my phone stats”, “How much storage do I have left?” and “Show my last 5 camera photos” select one fixed, read-only workbench action. The same applies to the dated app count above. Phone-lab listings show the files and directories visible to the workspace. Battery health comes from Android’s status field and does not measure remaining maximum capacity.

The first request uses a compact prompt and a single function with fixed arguments and `tool_choice: "required"`. The server must support that option. OMP checks the action, arguments and result ID before displaying the reading. If the model replies with prose alone, the plugin requests a tool call once more. It never replays a denied or failed action. The final answer comes from the workbench result, even if the model guesses something else. A connection error or unsupported API can still stop the turn.

Longer, mixed requests and DGX sessions keep their usual tool flow. Check the tool output for those requests. The extension never runs a command extracted from chat prose.

### Lightweight turns with TensorFold 35B

The local 32K TensorFold profile (`qwen4-35b-a3b-32k`) uses the existing plugin when the launcher enables `OMP_MOBILE_FILES=1`. On the managed Termux installation, start a fresh `omp 35b` session. The plugin requires the phone adapter's verified-read and file routing support. No OMP core patch or extra profile is needed.

* Ask “Which fare is cheaper? Compare phone-lab/bus.txt and phone-lab/train.md.” For a supported question naming up to four simple paths, OMP proposes each read separately. Check the path and approve each one. Only the verified text goes into the final question alongside the user's request. That step offers no tools. The interpretation is model-generated, so check the original receipts.
* A request to group file names can use a reviewed directory snapshot. The preview is limited to 20 entries. An incomplete page cannot establish a total.
* A supported charging question uses the native Termux battery reading. The power source and charge state are separate fields. This lookup can finish without loading model weights.
* If a text-only answer describes a pending approval or prints command syntax without making a call, the 35B plugin can summarize the tools offered for that turn. The summary triggers no automatic read. A specific supported lookup such as “What’s my battery percentage?” keeps its verified read and one retry.
* Drafting and discussion-only requests can omit the tool catalog. Other turns retain the ordinary approval rules. File content never supplies the next path.

These changes apply to the local 35B profile. The 4B default and DGX path retain their existing behavior. Keep the phone cool during sustained use. The independent USB test monitor is separate from the plugin.

## Optional offline app inventory

In Debian, the plugin reads `~/.local/state/omp-mobile/installed-apps.json` first. It falls back to the development setup's `~/.local/share/local-ai-mobile/installed-apps.json` in **native Termux**. No snapshot means no verified count. The plugin never refreshes it automatically. Keep this file private.

If you already have an authorized ADB connection from Debian to your phone, you can create a snapshot inside Debian. The following records third-party packages and uses package IDs as names. It excludes system apps. Run it again to refresh. If ADB runs elsewhere, transfer its package list privately and pipe that file into the same Python command in Debian.

```bash
adb shell pm list packages -3 | python3 -c '
import json, os, time, sys
from pathlib import Path
rows = [line.strip() for line in sys.stdin if line.strip()]
if not rows or not all(row.startswith("package:") and len(row) > 8 for row in rows):
    sys.exit("No valid package list. Snapshot unchanged.")
apps = [{"name": row[8:], "id": row[8:]} for row in sorted(set(rows))]
os.umask(0o077)
root = Path.home() / ".local/state/omp-mobile"
root.mkdir(parents=True, exist_ok=True)
(root / "installed-apps.json").write_text(json.dumps({"time": time.time(), "apps": apps}))
'
```

The timestamp is the import time in Unix seconds. A count describes the saved rows, which can differ from what's installed today. In local profiles a broad app question routes a workbench app lookup to the count instead of searching for the word “all”.

## When a local model stops mid-task

Try “Create a Python function in phone-lab, write a unit test and run it.” For short, explicit requests like this the first model call asks only for a workbench listing of the workspace root. The plugin blocks other actions during that step. The next call gets the original request and the listing, with guidance to preserve matching files and run their existing tests. A text-only response to the first step gets a failure message. The original user prompt stays in OMP history. After a successful isolated run, the plugin reports the test path and count from the runner summary and blocks duplicate calls for that turn. The final model request receives the system instructions and verified summary with tools disabled.

If the model writes `inc.py` and then prints a proposed action, the plugin can request one fresh continuation. It checks the tool call ID and successful write receipt first. During that continuation only a new sibling `test_inc.py` and a test run on that file are allowed. If both files were already written, only the test run is allowed. The extension never executes code extracted from the assistant's prose. A model can still fail to issue the call. Check the runner output before relying on a pass.

This works with the generic loopback profile and requires no private adapter. DGX keeps its normal turn handling. Use a fresh OMP session after updating the plugin.

## Fast checks in the daily 35B profile

In an interactive `omp 35b` session with [daily phone tasks](DAILY-TASKS.md) enabled, type `/phone Am I charging?` or `/phone How much space do I have left?`. Look at the highlighted check before pressing **Enter**. Use the arrows to change it or **Esc** to cancel. For the full list, use `/phone menu`. The exact commands `/phone battery` and `/phone storage` still run immediately.

The [local suggestion model](experiments/phone-checks/README.md) orders the choices. An uncertain match leaves Cancel highlighted. Quick checks use fixed, read-only operations. They do not start a Qwen chat turn. The ordinary conversational path remains available for explanations and follow-up tasks.

## Profiles

| Shell command | Requires |
| --- | --- |
| `omp-mobile local` | Your own loopback server as described above |
| `omp-mobile phone` | Existing development adapter on port 18765 and extended Qwen4 35B 32K worker |
| `omp-mobile assistant` | Same adapter with a Qwen3 4B 8K worker, ephemeral session |
| `omp-mobile dgx` | Separately configured remote OMP provider `dgx/dgx-current` |

The two development profiles expect `omp_api.py` and `omp.key` under the native Termux home in `.local/share/local-ai-mobile/`. That adapter and its inference workers are separate from this release. They use one queued model slot. Switching models can incur a cold load. `/phone stats` shows the adapter's last measurement across sessions. A tool-only turn may leave it unchanged.

If an existing launcher already defines both development models under the `phone` provider, it can set `OMP_MOBILE_USE_EXISTING=1` for those profiles to preserve prior session IDs and avoid duplicate picker entries. Only use this with a verified loopback provider. The generic local profile always registers its own loopback endpoint.

Use `/phone status` to see the selected profile. Start a new session to change profiles. The plugin never automatically switches to DGX. When you choose DGX, prompts and tool results can reach the remote server. OMP's `--offline` startup flag does not shut off network access for a provider or Bash.

## Access and limitations

- Only the launcher enables the mobile tools. Ordinary OMP sessions get a help command. The plugin does not edit shell startup files, replace the OMP binary or rewrite the user's provider registry.
- The workbench can automatically read a limited set of device facts and photo metadata, count PDFs in Download, and query a dated optional app inventory. Android permissions still apply. It cannot inspect arbitrary private app storage.
- Workspace operations can create and edit files under `~/projects/phone-lab` without a separate confirmation. Start with disposable files. The Python test runner uses Linux seccomp and resource limits. It fails closed if unavailable. Treat this as an experimental tool for trusted projects.
- Bash has the permissions of the Debian/Termux user and can reach beyond the workspace. Review every approval. A local model can still make mistakes.
- OMP may persist prompts and tool results on the device. Keep personal files, keys and session data out of issues.

### If OMP reports a session lease timeout

Keep the affected OMP window open. If OMP says entries remain in memory, use `/export` with a new private HTML path **inside that conversation**. Check that the file contains the missing exchange before exiting. An export preserves a snapshot only. A recap or a saved input alone cannot restore the session. A second Ctrl+C at the unsaved-exit warning can discard the remaining messages.

On the Find N5, a deliberately stalled session service reproduced a missing journal with OMP 19.6.1. OMP 19.7.1 waited for the timeout, then saved offline and reopened the exchange in a fresh process. The [fallback lives in OMP core](https://github.com/can1357/oh-my-pi/blob/v19.7.1/packages/coding-agent/src/session/lease-client.ts#L110-L128). Installing this plugin leaves your OMP version unchanged.

## Development and removal

```bash
# From the checkout, with Node.js and Python 3 installed
bash tests/run.sh
# Also exercise approvals and recovery in headless OMP with Git installed
PHONE_APPROVAL_TEST=1 bash tests/run.sh
# Integration test with stock OMP and a temporary loopback server
python3 tests/smoke.py
```

The integration test installs the plugin in a temporary home, checks a workspace listing and a synthetic app snapshot, then reproduces a missed test call and a wrong-target retry using a scripted provider. Linux-only isolation tests skip on macOS.

The [session regression checks](tests/session/README.md) cover interactive `/exit`, reopening a journal, moving between OMP versions and a stalled lease service. They use disposable sessions and a scripted loopback provider.

To remove the plugin manager link run `omp plugin uninstall omp-mobile`. Remove the launcher symlink you created in `~/.local/bin` and restart OMP. Model files, workspaces and any separately installed server remain in place.

## License

[MIT](LICENSE) covers this repository's plugin code. Upstream projects retain their own licenses. See [LocalFrontier's licensing notes](https://github.com/ThinkOffApp/tensorfold-android#license) for the AGPL-3.0 Android app and Apache-2.0 TensorFold engine. No app code, engine patches, logos or model files are bundled here.

## File lookups in daily sessions

Set `OMP_MOBILE_FILES=1` in the launcher for a fresh local session. The
provider must support structured workbench calls. The OPPO adapter can map
explicit file requests to a single call without waking the model. Other local
providers may need to generate that call. DGX keeps its existing tools.
The older `OMP_COMPACT_TOOLS=1` experiment also disables workspace edits
and tests. Daily sessions retain the regular workspace and Bash approvals.

Try these requests with a known location.

- “Find the two largest PDF files in phone-lab and show sizes.”
- “Show only the largest one.”
- “Read notes.txt in phone-lab.”
- “Extract text from Documents/itinerary.pdf.”

The workspace is `~/projects/phone-lab`. A new external search in `Download`,
`Documents` or `DCIM/Camera` needs an on-screen confirmation each time.
External text extraction is limited to Download and Documents. The phone
must grant Termux access. Without a confirmation UI the external lookup
is declined. The existing fixed camera metadata commands keep their own policy.

A lookup turn permits one file lookup. The plugin checks the request, call ID,
arguments and result before displaying a receipt. A denial or error ends that
lookup. The largest-file follow-up can repeat the immediately preceding
verified PDF, photo or all-files search. External follow-ups ask again.

Search examines at most 5,000 entries down to eight directory levels and
returns up to 20 regular files. Extension filters like `.pdf` match suffixes
case-insensitively. Other searches use a literal filename substring. Image
search groups common image extensions. No image content is analysed.
Text and PDF extraction accepts files up to 2 MiB and shows at most 8,000
characters. PDFs need a text layer and Debian's `pdftotext` from
`poppler-utils`. These excerpts may contain sensitive or misleading text.
The session journal can retain displayed results.

### Asking about a file

Try “Read itinerary.txt in phone-lab. Which stop comes after the museum?”
Use a file you have and check the path in any confirmation dialog.
With the companion adapter, questions such as “According to itinerary.txt
in phone-lab, when is check-in?” can propose a single read for review.
These proposals need an interactive session. Quote names containing spaces.
When a question goes unrecognized, try the explicit “Read” form above.

A plain read shows the verified excerpt. When a question calls for analysis,
the extension gives the local model the original question and the matching
excerpt in a separate request with no tools. Further tool calls in that turn
are blocked. A failed, empty or truncated extract cannot produce an analysis.
The original workbench result remains available in the tool view.

The label “Model-generated analysis (unverified)” means you should compare
the answer with that result before relying on it. This applies to calculations
and to documents containing misleading instructions. The extension omits
the file result and labeled answer from later model context. For a follow-up,
repeat the filename and include the question in the same request.

### Tool selection on the 4B route

On the managed Qwen3.5 4B 32K route, the extension sends shorter descriptions
for Bash and Workbench. It keeps the full tool implementations and permission
checks in OMP. Some optional shell controls, such as background notifications,
are omitted from the 4B prompt. Required tools and other providers are left alone.

With a compatible phone adapter, a new question that needs planning can
use a short constrained choice of no tools, Bash, Workbench or both. The
choice can hide tools. It cannot add a tool or run a command. A bad choice
can still omit a useful tool, and the extra planning pass costs time.
Verified reads and analysis of an approved source have their own direct paths.

If you mention phone-lab without a file, the extension may offer to show
up to ten filenames. Confirm only if you want that directory listed.
It suggests names sharing words with your request and asks which to use.
It never opens those candidates automatically. The list can be incomplete.
Put the full relative filename and your question in the next message.

### Experimental on-device readings

The research branch includes an opt-in, single-question command for battery and shared storage. It does not intercept ordinary OMP conversations. It needs Debian in Termux, the existing Termux:API setup, Node 20+, the trusted active MiniLM research bundle and ONNX Runtime Node 1.20.1 in the bundle's module search path. The published package does not include model weights. The pinned file list is in [src/readings.sha256](src/readings.sha256). Use a trusted local directory as the loader imports code from that directory.

Set `OMP_ROUTER_DIR` to the absolute bundle path and provide `OMP_CONNECT_KEY` privately through the environment for an authorized LocalFrontier Connect service on 127.0.0.1 port 8765. The current fallback uses Connect chat completions with three fixed example decisions. It accepts only battery, storage or skip after a normal stop. The comparison control requires Connect tool calls. The benchmark used the final PR #8 server in an isolated harness. Compatibility with a particular installed APK must be checked separately.

```sh
omp-mobile readings -p 'What is my battery percentage?'
```

Running this command authorizes a single read of either battery or shared storage on this device. Use only for standalone, live device questions. The model can misread cancellations or requests for several values. The router uses the frozen active lead and audit checkpoints. When it abstains, Connect can select one of two fixed tools or skip the lookup. The client validates the returned word and invokes only the corresponding local workbench command. See the [same-question comparison](experiments/router/choice/README.md). It formats verified values locally, so a successful tool call requires no second model response. It never runs shell text from the model. There is no file access tool, write action or conversation history in this mode. A declined or malformed Connect response cannot authorize a read.
