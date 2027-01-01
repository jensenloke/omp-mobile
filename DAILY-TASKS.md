# Daily phone tasks

The 35B launcher can opt in with `OMP_MOBILE_DAILY=1` on the existing phone profile, local adapter, original model registry and Workbench. The extension also needs `OMP_MOBILE_FILES=1` and OMP journal support. Other profiles keep their existing behavior. This implementation assumes the private handset's Debian paths and native Termux router lab. Private encoder weights, credentials, user prompts, device logs and private screenshots are excluded from this repository.

## Quick checks with confirmation

Open a fresh `omp 35b` session. Type a slash command at its prompt. Review what the menu highlights before pressing Enter. Escape dismisses the menu. The arrow keys let you change the proposed action.

| Command | What to expect |
| --- | --- |
| `/phone Am I charging?` | Battery level, status, power source, temperature and Android’s health label |
| `/phone How much space do I have left?` | Shared storage capacity, used and free space |
| `/phone Show me my RAM` | Available and total RAM |
| `/phone Check storage and screenshots` | Shared storage plus screenshot sizes and dates |
| `/phone menu` | All eleven options with Cancel first, even when the model is unavailable |
| `/phone` or `/phone status` | Profile and shortcuts |

The full list also includes battery with storage, screenshot inventory alone, model, Android version, API level, chipset and the **saved** app count. A failed read is reported as unavailable. The screenshot inventory does not open images or recognize text. The old exact shortcuts such as `/phone battery` run immediately, without the suggestion menu.

The [MiniLM suggestion layer](experiments/phone-checks/README.md) runs only on a question following `/phone`. It can put two alternatives below Cancel even when the score is too low to preselect a check. The choice expires after 45 seconds. If the model, session, permission or active tool changes, ask again. Confirmed checks display a local notification and do not issue a chat request or modify the journal of conversational tasks. Use ordinary chat if you need the answer to be part of a conversation.

## Ask about photos in conversation

In the Find N5 daily profile, start with “How many photos have I taken recently?” If the assistant asks for a folder, reply “DCIM”. The confirmation shows exactly which folder, dates and results it will use. **Cancel** is selected first. Press **↓**, then **Enter** on **Read photo metadata once** to continue. **Esc** cancels. Leaving the menu alone for 18 seconds cancels even when the read is highlighted.

| What to try | What it does |
| --- | --- |
| “List yesterday’s camera photos” | Lists names, sizes and dates from DCIM/Camera, up to ten at a time. |
| “Next” | Requests a fresh confirmation for the next page. If the folder changed, start a new search. |
| “How many was that in total?” | Uses the last verified result in this session without another read. |
| “How much space did the photos added to Documents take today?” | Returns a count and summed size. |
| “Cancel that” | Drops the pending request. A folder name alone cannot start a new one. |
| “Retry” | After a failed read, requests a new confirmation. A declined search needs a new request. |
| “Which app is using my RAM?” | Explains the limit on app-level information. For a total, use `/phone Show me my RAM`. |

**Recent** means today and the previous two calendar dates in the phone’s time zone. These are **file modification dates**. Copying or editing a photo can change that date. A request with no time limit can search all dates. Other options include today, yesterday, this week since Monday, the last 1–31 days and the latest 1–100 photos. Check the period on the confirmation before continuing.

The operation counts visible, supported image filenames directly in one of `DCIM/Camera`, `Download` or `Documents`. It skips hidden entries, links and subfolders. It checks extensions and file metadata only. It does not open pictures, inspect capture metadata or query a gallery database. There is a limit of 20,000 directory entries. A failed check supplies no total. Names in list results stay in your local OMP session, so take care when sharing an export.

The local task model proposes the output, location and period. Only the client can build the read. An interactive approval applies to one matching call. Continuing a session cannot restore approval. A verified result can supply follow-up context for up to 12 hours on the same branch. To switch folders or recover from confusion, make a fresh, explicit request. For image contents, this connection currently accepts only text. Screenshot text extraction is a separate approved operation.

## Videos, documents and audio

The daily profile can also count or list videos, documents and audio in one of the same three folders, with one approval per read and **Cancel** selected first. Types go by the file name ending; contents are never read. Set `OMP_MOBILE_FILE_KINDS=0` to turn this off. The phone adapter needs `runtime/patch_file_inventory.py`. See [the details](experiments/files/README.md).

## Execution

1. On each new plain-text request the extension starts a fresh task. Existing file, snapshot, coding, public-fact and approval handlers keep their own boundaries.
2. A short-lived Debian Node process checks both manifests, loads the frozen MiniLM proposer, and consults its trained reviewer under the research policy. The larger menu also has a verifier. A model failure removes its proposal. A high score by itself cannot authorize a tool.
3. For a supported solo battery percentage question, the [selective classifier](experiments/battery/README.md) can agree with an unambiguous MiniLM decision and skip Qwen. Otherwise local Qwen independently selects requested outcomes from a closed list. A separate source check distinguishes live data from language requests and images, and resolves ambiguous RAM and disk requests. No model input reaches a shell. Incompatible plans stop. Chat or other tasks return to normal OMP processing with its existing approval policy.
4. A fixed mapping turns each accepted label into one specific Workbench input. The adapter proposes only that exact call. The extension checks its ID and arguments, and waits for a matching successful tool result with validated data. On failure the response names unfinished work. It cannot advance to another step without a receipt.
5. The journal stores requested operations, completed operations, receipt IDs and status under `mobile-task-v1`. A restart never transfers permission. A follow-up can resume an unissued remainder after verified work. A missing result, denial or text extraction requires a fresh request. A vague continuation never opens a screenshot.

For a direct, explicit reading, `/phone battery` and `/phone storage` run a fixed lookup without either model. The optional local adapter patch supplies battery readings directly from native Termux. Conversational requests outside the selective shortcut still have additional inference cost. The 35B path keeps camera and workspace handling separate and bypasses legacy battery, storage and charging patterns. It skips the generic speculative retry for daily-managed turns.

## Screenshot boundaries

An inventory reads sizes and modification dates in the standard screenshot folders and reports a count, total size and up to five recent items. The Workbench receipt omits filenames. The assistant distinguishes this inventory from an image-content review.

A separate request for words in the newest screenshot requires an interactive confirmation tied to that single operation. It uses local English Tesseract on a bounded PNG or JPEG. The text can contain mistakes and remains in the private session journal. It is removed from subsequent provider context. The extension cannot interpret graphs, layout or visual meaning. It does not install or enable a vision model.

## Verification

Run `bash tests/run.sh` and optionally `node tests/test_daily_model.mjs /path/to/verified-private-lab`. [Phone replay instructions](tests/phone/README.md) cover the disposable terminal, source session extraction, clean close and restart, semantic checks, command smoke tests and synthetic OCR. The adapter installer at `runtime/patch_phone_review.py` accepts the audited adapter functions and generates a separate candidate file. Back up and check the running version before any switch.

Session persistence depends on the underlying OMP journal. A successful restart checks the observed run. It cannot guarantee that a future Android process eviction or session lease timeout will never occur.
