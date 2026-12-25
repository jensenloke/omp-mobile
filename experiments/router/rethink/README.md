# Does the verifier preserve a change of mind?

## What happened on the phone

Correct switches went from 2 to 24 of 256, then 29 in the repeat. Gains were concentrated in three of 16 wording frames for the primary run and four for the repeat. All three primary gains involved repeating the final choice by name. The first run improved by 8.6 percentage points, with an exploratory 95% interval from 0 to 19.1. Leaving out the strongest frame still gave 11 extra correct switches. Generalization to other ways of correcting a request remains uncertain.

| Route | Correct switches | Wrong switches | Unwanted after cancellation | Correct reinstatements | Correct ordinary | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| First stage alone | 79 | 63 | 52 | 38 | 138 | 4.87 / 7.07 |
| Previous verifier | 2 | 25 | 13 | 17 | 137 | 5.42 / 46.64 |
| New verifier | 24 | 22 | 11 | 21 | 137 | 5.02 / 46.36 |
| New verifier repeat | 29 | 22 | 11 | 20 | 137 | — |
| Agreement only | 23 | 15 | 9 | 21 | 137 | — |
| Agreement only repeat | 28 | 18 | 7 | 20 | 137 | — |

Of 256 switches, the first stage deferred 114. Of its 79 correct choices, two bypassed verification in every selective method. The previous verifier retained none of the 77 it saw. The new one retained 21, deferred 49 and changed seven to an incorrect reading. It also fixed one wrong choice, giving 24 correct in total. Of the 49 deferrals, 36 had no candidate above the acceptance threshold and 13 had competing candidates.

Allowing the verifier to replace a choice cost seven correct switches in return for one rescue. Across all 992 eligible questions, the previous system got 266 correct with 28 wrong readings. The new system got 300 with 31 wrong readings. Requiring agreement got 288 with 22 wrong readings. The agreement variant is a useful control for further testing. Even it proposed 15 wrong switches out of 38 attempts. Keep the prototype out of production.

The cancellation difference of two in 352 is inconclusive. Both previous and updated routes checked 394 questions. Median and p95 routing times were similar. The unchanged regex baseline selected no tools for the 256 ordinary rephrasings, TF-IDF picked the right tool for 80, and both two-stage systems picked it for 139. Tool choice alone cannot distinguish same-tool switches.

## How the experiment works

Imagine asking for the charge level and then correcting that to charging status. Both use the battery tool. A router that gets the tool right can still answer the wrong question.

The first MiniLM proposes a specific reading or hands the question back to the assistant. A flag decides which proposals get checked. The verifier looks at the same message paired with each of eight possible readings and scores whether each is requested, rejected, mentioned or absent. It can confirm the first choice, replace it within the same tool or decline. It cannot act when the first stage declines. A stricter variant called agreement only can confirm or decline.

We held the first-stage weights, flag, execution policy and field descriptions fixed. As before, one reading must have a request probability of at least 0.8 and every other reading must be below 0.2. No new regex or post-test threshold adjustments. No proposed tool calls were executed.

## Training on the DGX Spark

We started both runs from the identical previous cancellation verifier. We added 5,192 distinct generated examples to the previous 9,968. For instance, the same two fields could end with a request to keep the first, switch to the second or cancel everything. We swapped their order and put typos on either side. Single-field examples covered withdrawals and reinstatements.

Each training step compares three readings per question, prioritising named ones. Alongside the four-way role loss we added a ranking loss. The score for each reading is the log odds that it is requested. The extra choice of no request has score zero. For questions with at most one sampled request, the ranking loss rewards the requested reading or the no-request choice, weighted by 0.85. The comparison measures extra data, further training and the changed loss together. It cannot separate their contributions.

Seeds 125 and 218 each trained all six transformer layers and the role head for three epochs on the GB10, taking 23.5 and 23.8 seconds of training time. Both exports use the same ARM quantization procedure. The model was already scoring individual candidates before this experiment. We kept its inputs unchanged.

## Testing on the Find N5

The training code and comparison plan are in d7d47f0. Spark model hashes were locked before writing the new test. All 1,408 questions passed normalized duplicate and character trigram checks against training and earlier evaluation data. Maximum similarity was 0.783 against a cutoff of 0.85. The phone received only shuffled questions. The same author generated the examples and labels. These are unseen phrasings of familiar tasks with shared field names. They cover corrections within one message. Real conversations, multiple turns and unrelated tools remain untested.

The 256 triples use 16 wording frames, eight field pairs and both orders. Each triple requires keeping the first, switching to the second and cancelling both correctly. Another 96 pairs ask to reinstate or withdraw a single request. Controls include 128 plain and 128 typo requests, 128 unchanged requests mentioning another field and 64 required deferrals. A fallback counts as a missed opportunity when a reading is requested and as correct when no reading is wanted. The assistant's eventual response is outside this test.

The 11 policies share recorded phone scores. Six were independently replayed on 320 prompts in rotating order with decisions checked against the full sweep. Latency covers warm routing in Termux under Debian proot, excluding startup, tool calls and fallback. The unchanged regex and TF-IDF baselines ran separately and only choose a tool. Intervals use 10,000 paired draws resampling entire wording frames within each ending. They quantify variation within these generated examples. Two seeds check repeatability on the same questions.

## Evidence

See the [protocol](protocol.md), [method definitions](methods.json), [counts](summary.json), [before and after decisions](diagnostics.json), [switch breakdown](breakdown.json), [paired differences in percentage points](intervals.json) and [tool-level comparison](tools.json). The private archive includes model weights, test text, per-question decisions, hashes and the interactive inspector. Run `bash rethink/finish.sh` at the restored lab root to rebuild the analysis without either device.
