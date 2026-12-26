# Decision-format follow-up

The first 26 end-to-end rows showed a failure on both the Android release and storage questions despite retrieving the target at rank one. One output claimed a version without a reading, the other was an unrecognized field name. Neither could be used. The shortlisting prompt only retains the original battery and storage examples when those tools appear in the menu.

Test a single change through Connect on the same Find N5. Keep the top-three candidates, system message, generation cap, exact parser and argument checks fixed. In the intervention replace the demonstrations with one example per retrieved tool, built from the first training phrase per ID and generic slots, plus the cancellation demonstration. Use both prompt variants on eight calibration questions, six positives and two negatives (dev indices 17, 50, 87, 20, 6, 34, 4, 25). Compare correct typed proposals and clean skips at size 20, no executions. Advance only if overall correct is at least tied and wrong proposals, false approvals and errors each do not increase. A tie permits an independent test, never a claim of improvement.

On passing development, run both variants on the 26 disjoint reserve questions at size 20, randomly interleaved with seed 33512. Count pairs won and lost, false approvals, errors and median decision time. No repeat on these questions to choose a prompt. These are decision-only probes. Added context and demonstration content change together.

## Replaying the split

Use repair.py prepare dev from the private lab root and copy only the dev job file and its hash to the phone. Use probes.sh dev after the primary runner exits. Copy dev-results.jsonl, dev-requests.jsonl and the corresponding probe server logs back to the lab. Run repair.py score dev. The gate checks a correct proposal and typed argument or clean abstention on each question. Only if advance is true, repeat the same steps with confirm. For a fresh setup place awake.sh and supervise.sh in the phone lab's scale directory as well. The approval comparison always checks matching candidates and byte-equivalent system and user text. No question-specific routing patterns were added.

The private job file digests were d07b07a24b8bea1c66c959c1c621d816bd6dac511f5bc0bbca9627daf8d16c49 (dev) and bab78b4766ef393b32577f0b883894b36e060b411e33b1c202f3078defe1568c (confirm). The implementation and advance rule were committed in b240f33. Extra logging checks for the confirmation score verify that every call matches its measured token counts and that only the demonstrations changed.
