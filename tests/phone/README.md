# Daily OMP 35B replay

Run the standalone `replay.py` in native Termux Python. It starts the Debian entry point `/home/jensen/.local/bin/omp 35b` through a real terminal with a temporary profile, daemon directory and workspace. The local model registry is linked from the installed profile. The harness checks the 35B terminal banner, the mobile extension's `/phone` response and registration of a separate safety extension before sending any question.

Use trusted, single-line conversational input. Supply either a private JSON array of strings or the UUID of a local source session. The latter extracts only user text. It never resumes or writes the original session, and excludes prior model responses and tools. This deliberately tests what the current version does with the same questions. Avoid simultaneous inference because adapter measurements are shared.

```sh
umask 077
private=$(mktemp -d "$HOME/omp-test-XXXXXXXX")
printf '%s\n' '["What can you help with?", "Which of those actions require approval?"]' > "$private/turns.json"
python3 -IB replay.py --turns "$private/turns.json" --resume-after 1 --report "$private/check.json"
```

Replace `--turns "$private/turns.json"` with `--session-id "$SOURCE_UUID"` to replay an existing conversation. Repeat `--resume-after N` to quit with `/exit` after turn N and reopen the disposable session via `omp --resume UUID` before the next question. The UI must exit cleanly. The session identity, messages and `mobile-task-v1` data must persist unchanged through each restart. A final clean exit is mandatory. The timeout defaults to 240 seconds per question.

For an isolated trusted candidate use `--plugin-dir /home/jensen/path/to/candidate`. This copies the installed Debian `omp-phone` launcher into the test directory and changes only its mobile plugin path. The regular mode uses installed `omp` directly. Both modes add the safety extension.

By default the extension blocks every model tool. Repeat `--allow-input '{"command":"termux-battery-status"}'` or use `--allow-input '{"op":"phone_review","query":"screenshots"}'` for screenshot metadata. Image text extraction cannot be authorized through this flag. Each approved input must match exactly, except the display label `i`. The harness never responds to approval dialogs. The guard controls model tool calls. Internal plugin code still runs normally and must already be trusted.

## Reading the result

- `verified` checks transcript and transport integrity only. A saved wrong answer, an unnecessary clarification or an error receipt can still pass this check. Inspect active tasks, replies and tool outcomes against the case expectations before declaring a fix.
- The optional new private report is created with mode 0600. It can contain device information in replies, tool arguments and task data. Keep it on the phone. The console shows counters and operational diagnostics only. Discarded test profiles include all test journals and raw tool responses.
- `attempted_provider_requests` counts extension events. `stats_updates` samples changes to the shared local adapter file. Neither count alone proves which request generated a given reply. `elapsed_s` includes input and journal settling and is unsuitable as a model benchmark.
- Run `python3 -B -m unittest test_replay -v` in this directory on the Mac for synthetic checks using Python PTYs and Node. These checks never connect to a phone or call a model.

## Synthetic OCR test

Inside Debian, run the following with the absolute path of the trusted candidate.

```sh
/usr/bin/python3 -IB synthetic_ocr.py /home/jensen/path/to/candidate/runtime/phone_review.py
```

The test replaces the imported helper's root with a new empty temporary tree. It generates a grayscale PNG of HELLO in memory and uses the candidate's unchanged `/usr/bin/tesseract`. It also checks format and path rejection, symlink exclusion and metadata-only results. The first JSON line reports safety checks. Require exit zero and the second line with `exact_match` for a successful OCR test. This covers the OCR helper on one synthetic English word. The daily UI still needs a separate end-to-end check of consent handling.

## Daily task checks

Use the on-device private report with `judge.py` to check meaning as well as transport. The cases `today`, `dec17` and `history` identify the expected task sequences. The original questions, session IDs and private report contents do not belong in the repository. The `controls` case uses the synthetic input in this directory. This harness refuses to auto-approve Bash, image access or OCR. It allows only the fixed reads named on the command line.

```sh
python3 -IB replay.py --case controls --turns controls.json \
  --allow-input '{"command":"termux-battery-status"}' --report "$private/controls.json"
python3 -IB judge.py controls "$private/controls.json"
python3 -IB smoke_commands.py
```

For the two-check screenshot inventory case, add both `--allow-input '{"command":"df -h /sdcard"}'` and `--allow-input '{"op":"phone_review","query":"screenshots"}'`. The persistent session must contain a verified disk result and a separately verified inventory. The tool must clearly disclose that it did not understand the contents of the images. Two follow-ups after reopening should make no new calls.

For a private synthetic OCR check use Debian Python with `python3 -IB synthetic_ocr.py /absolute/path/to/runtime/phone_review.py`. The script substitutes a temporary screenshot directory before calling the helper. The engine must read HELLO from the synthetic PNG and ignore a symlink. It never opens user screenshots.


For scenario replays, pass `--case today`, `--case dec17`, `--case history` or `--case controls`. The replay guard intersects the explicit read list with the expected reads on each turn. Each input is allowed at most once on its assigned turn. After a resume the schedule starts at the next input. A rejected attempt fails the semantic check even if the final answer appears correct.

Run `judge.py` first. When testing a staged release, run `release_check.py candidate CASE REPORT` or `release_check.py installed CASE REPORT` from the directory containing the trusted `deploy/manifest.json`. This compares the recorded plugin hashes, actual receipt IDs and follow-up decisions with the expected release and task. It supplements verification of the launcher and all files before and after the run. The files `test_replay.py` and `test_release_check.py` run on the host with synthetic fixtures.

## Battery latency

In native Termux run `python3 -IB time_ui.py --repeat 3` on the installed release. Add `--plugin-dir /home/jensen/path/to/candidate` for an isolated candidate, `--prompt "How much battery do I have left?"` for different wording or `--slash` to time the explicit command. Every trial opens a fresh disposable session, waits for the UI and safety guard and verifies a clean exit. The conversational path checks the displayed value against a successful matching Workbench receipt and a completed task. The slash command has no model or session turn.

`enter_to_visible_s` starts when Enter is sent and ends when the percentage first appears. `replay_elapsed_s` includes typing and journal settling. Startup, thermal holds between sessions and shutdown are outside both clocks. The shared model process may already be warm. Run `python3 -B -m unittest test_time_ui` on the host for synthetic tests.

## Confirmed checks in a disposable 35B terminal

Use native Termux Python when the benchmark and other sessions are idle. Run the script from a trusted QA copy next to `replay.py`. Choose new, private report paths.

```sh
python3 -IB check_menu.py --report "$private/keyboard.json"
python3 -IB check_menu.py --timing --report "$private/battery-commands.json"
```

The normal path goes through installed `omp 35b`. Use `--plugin-dir` with the absolute Debian candidate path for a preactivation check. The first script leaves a highlighted battery check unattended for 45 seconds and requires cancellation. It then exercises all eleven options, Escape, Cancel, the manual list and an uncertain choice. It checks the expected focused row before pressing Enter. A real confirmation runs its fixed read. The guard permits no model tool calls. The script checks the journal, provider events, adapter stats timestamp and clean exit. It never answers Bash or file-access prompts. Only aggregate results and code hashes are written.

The timing run uses ten known battery phrasings in a fresh terminal. Measure submission to picker and confirmation to visible result separately. The sum omits startup, typing and human time to read the menu. These are successful-path speed checks, not samples of natural routing accuracy.

### Fixed battery sample with recovery

The optional field replay covers the previous [synthetic battery set](../../experiments/battery/heldout.tsv). The SHA-256 check rejects different inputs. The script sorts case IDs within groups by the hash of `find-n5-confirmed-20261230/` followed by the ID. It takes twelve ordinary and twelve varied level questions. It also presses Esc on all ten cancellation or switch controls. The positive cases can run a battery lookup, so use a quiet phone. The script checks the exact focus before sending Enter. It tries at most two Down keys from Cancel, then dismisses the picker and reopens the fixed menu for a further miss. The report records manual recoveries separately.

```sh
python3 -IB check_menu.py --battery-panel "$private/heldout.tsv" --report "$private/field.json"
```

Keep `field_menu.py` beside the other test scripts. This is an end-to-end replay on a previously scored synthetic corpus. The sample does not estimate independent user accuracy. Use the timing suite for question-to-result times, since recovering a missed suggestion involves extra user input.
