# Videos, documents and audio

Off by default. `OMP_MOBILE_FILE_KINDS=1` turns it on, and only with the daily phone profile.

Local Qwen answers with one of: `none`, `change`, a follow-up word, or type, action, folder, period and narrowing, each from a closed list. Ordinary code does the rest. Photo checks still use the existing photo path.

Types are decided by how the file name ends. Invoices and other topics are not types: all documents in the folder are offered, and contents are never read. A 3GP voice recording counts as a video.

## Before the phone runs

1. Copy this repository into Debian, for example `/home/jensen/next-files`.
2. The adapter needs one more branch. In Debian, generate a candidate from the installed adapter, then back up, swap and restart as for the photo patch:

        python3 runtime/patch_file_inventory.py /path/to/omp_api.py /path/to/omp_api.candidate.py

The planner run (step A) needs the copy only, not the patch.

`planner.py` and `converse.py` run in native Termux, so keep a second copy of `experiments/files` there. The path given to them is the Debian one.

## A. Planner choice alone

Native Termux, from this folder. No tool is offered or run. Starts each question at 38.5 C or below and resumes if stopped.

    python3 planner.py /home/jensen/next-files

45 questions. Expected 10 to 20 minutes, a guess because this prompt has not run on the phone. Output is in `~/omp-next-files-run/planner.jsonl`.

Go on to B if wrong scope offered is 0 or close to it and the median time is acceptable. These are development questions, not a sealed test.

## B. Full conversations

    python3 converse.py /home/jensen/next-files

Six conversations, 11 turns, synthetic folders bound over `/sdcard` and `phone-lab`. It makes a disposable copy of `omp-phone` and leaves the installed launcher alone. Expected 10 to 25 minutes, also a guess. Do not start within a few minutes of midnight. Run one conversation with `python3 converse.py /home/jensen/next-files B`.

## Known limits

- Every other turn costs one extra planner call while the switch is on. If that call is slow, the existing planner has less of the host callback time left. Step A gives the number to check.
- While it is on, an ordinary request that the planner calls `none` goes to the daily router, not the older file-name gate.
- The answer to "which folder?" only fills the missing words. The confirmation still shows the full scope.
