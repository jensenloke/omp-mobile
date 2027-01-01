# Videos, documents and audio

On by default in the daily phone profile. `OMP_MOBILE_FILE_KINDS=0` turns it off completely: the daily prompt is byte-identical and behaviour is as before. Every read still needs its own approval, with Cancel selected first.

Local Qwen answers with one of: `none`, `change`, a follow-up word, or type, action, folder, period and narrowing, each from a closed list. Ordinary code does the rest. Photo checks still use the existing photo path.

Types are decided by how the file name ends. Invoices and other topics are not types: all documents in the folder are offered, and contents are never read. A 3GP voice recording counts as a video.

## Before the phone runs

1. Copy this repository into Debian, for example `/home/jensen/next-files`.
2. The adapter needs one more branch. In Debian, generate a candidate from the installed adapter, then back up, swap and restart as for the photo patch:

        python3 runtime/patch_file_inventory.py /path/to/omp_api.py /path/to/omp_api.candidate.py

The planner run (step A) needs the copy only, not the patch.

Without the patch a file check stops with one message saying nothing was read and naming the patch. What the unpatched adapter itself replies has not been observed; it may even complete the call.

`planner.py` and `converse.py` run in native Termux, so keep a second copy of `experiments/files` there. The path given to them is the Debian one.

## A. Planner choices

Native Termux, from this folder. No tool is offered or run. Each question waits for 38.5 C or below, and a stopped run resumes.

    python3 planner.py /home/jensen/next-files

45 questions plus 10 battery and storage controls from `phone-checks/development.json`. For each it runs the daily prompt with the `files` label, then the file prompt only where the wrapper would. Controls run the daily prompt with and without the label. About 95 model calls. Expected 20 to 35 minutes, estimated from 7 to 8 seconds a warm call. Output is in `~/omp-next-files-run/planner.jsonl`.

Go on to B if wrong scope offered is 0 or close to it, the controls are no worse with the label, and the time is acceptable. These are development questions, not a sealed test.

## B. Full conversations

    python3 converse.py /home/jensen/next-files

Six conversations, 11 turns, synthetic folders bound over `/sdcard` and `phone-lab`. It makes a disposable copy of `omp-phone` and leaves the installed launcher alone. Expected 10 to 25 minutes, also a guess. Do not start within a few minutes of midnight. Run one conversation with `python3 converse.py /home/jensen/next-files B`.

## Who pays for a second planner call

The file planner runs first only after a file check on this branch, when the existing reviewers read the request as about files, or when the photo dialogue hears a folder with no request. Every other turn keeps its route. When on, the daily prompt gains one `files` label, and only that label calls the file planner. A turn headed for the older file-name gate, such as "show ... in Downloads", asks for that label alone first, then carries on as before if it is not picked.

## Follow-ups

After a file check, Qwen first says one word: next, retry, recap, cancel, adjust, forbidden or new. Only `adjust` asks what differs, and code keeps the rest. Only `new` runs the five-word prompt. A value outside its list becomes one short question.

## Held-out questions

`holdout.json` is not used for tuning. Run it by id. If a round fails, its questions become tuning questions and the next round needs new ones.

## Host check of converse.py

`tests/test_converse.py` runs all six conversations against `tests/stub_omp.mjs`: real hooks, wrapper, guard and readers, with scripted planner replies and an imitation picker. It does not run proot, the real OMP screen, the real `omp-phone` launcher, the adapter or the phone models.

## Known limits

- The label call is extra on turns headed for the older file gate. Elsewhere only the file turns pay twice.
- Two planner calls share the host callback time. Step A gives the numbers to check.
- The answer to "which folder?" only fills the missing words. The confirmation still shows the full scope.
