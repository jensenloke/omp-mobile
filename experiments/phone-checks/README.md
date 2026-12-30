# Confirmed phone checks

The daily 35B extension offers eleven read-only choices in `/phone menu`. A question following `/phone` can reorder that list. Only a choice returned by OMP’s interactive picker can run a check. A wrong suggestion can still cause the wrong read if accepted. Check the highlighted label before pressing Enter.

## How it works

1. A separate local Node process verifies the encoder, vocabulary and quantized MiniLM weights. The question goes to standard input. A missing asset, timeout or unsupported encoding leaves the manual menu available.
2. Frozen MiniLM embeds the question once. A small multinomial logistic layer trained on the Mac scores the eleven choices and a decline label. A score of 0.95 or more can put a single named check above Cancel. This is a ranking threshold, with no calibrated accuracy guarantee.
3. Cancel is first for every other result. When scores are available the two nearest remaining checks appear below Cancel. A manual menu uses a fixed order. The UI accepts one explicit selection, rechecks the active profile and permissions, and looks up fixed inputs from a table. No command, file path, tool parameters or consent come from the model. There are no new routing patterns.
4. The plugin displays verified output. For two-part checks the first failure stops later work. The native battery adapter can fall back to the Debian helper only on a missing endpoint. Screenshot review here reads metadata only.

The selector’s built-in timeout can return the highlighted option. The command instead aborts the selector after 45 seconds. Both wall time and elapsed time are checked again before accepting a returned choice. The keyboard suite starts with a real unattended timeout.

This is an opt-in command. It leaves the two-model conversational router, Qwen fallback, direct commands, permission settings, registered tools and journal handling intact. It needs the existing private Find N5 environment described in [daily phone tasks](../../DAILY-TASKS.md). The small suggestion coefficients are included here. The encoder assets and phone adapter are not bundled.

## What the tests measure

The training set contains 1,579 synthetic examples after deduplication. The 167 development items include an early diagnostic used to revise training. The threshold and fitted weights were fixed before authoring either subsequent set. We exclude normalized duplicates across training or development and either evaluation, as well as within the evaluations. Similar meanings and writing styles can still occur. These counts describe synthetic prompts rather than independent user traffic.

| Synthetic set | Eligible | Right check highlighted | Wrong check highlighted | Cancel highlighted | Unsupported | Unwanted highlight |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Held out | 88 | 49 | 1 | 38 | 56 | 5 |
| Typos and conversational fragments | 66 | 20 | 0 | 46 | 44 | 3 |

The first set exposed an Android release suggestion for a model-number question. The second set exposed partial suggestions for requests with multiple readings. Nothing was executed when scoring either set. These failures rule out treating the score as permission to read a device.

The order **below** Cancel changed after the first evaluation. Initially it stayed fixed on a strong decline prediction. We now retain the nearest two alternatives even on that prediction. The highlighted choice remained identical on every input. On the two development replays of the menu order, the desired check was at most one Down key away on 85/88 and 58/66 eligible questions. At most two Down keys sufficed on 88/88 and 64/66. These are calculated menu positions, not observed keypresses or user acceptance rates.

On a separate archived synthetic panel, 68 questions targeted one of eight shared topics. The menu highlighted the right topic on 18, a different topic on zero, and Cancel on 50. The right topic was within one Down key on 58 and two keys on 65. One of 13 cancellation controls highlighted a check. The archived study used different output requirements. This comparison measures topic selection only.

## Reproducing the checks

Use the private lab directory with its original encoder, quantized ONNX model, vocabulary and Node dependencies. The fitting environment used Python 3.12, NumPy 2.5.5 and scikit-learn 1.10.0. Run from the repository root.

```sh
python3 -B experiments/phone-checks/check_split.py
python3 -B experiments/phone-checks/train.py "$LAB"
node tests/test_phone_checks.mjs "$LAB"
node experiments/phone-checks/evaluate.mjs "$LAB"
node experiments/phone-checks/menu-order.mjs "$LAB"
node experiments/phone-checks/menu-order.mjs "$LAB" followup
```

Training reports development scores by default. Only `--write` replaces the coefficients. Freeze a new panel before drawing conclusions from a changed classifier. The evaluator reports load cost and warm inference separately. Those times exclude process startup, the UI, human confirmation and native device access. [Keyboard probes](../../tests/phone/README.md) measure the actual command path.
