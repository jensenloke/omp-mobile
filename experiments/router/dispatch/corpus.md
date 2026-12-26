# Training and calibration questions

The data generator uses only the authored tool phrases in `phrases.txt` and the templates and slot pools in `prepare.py`. It reads neither test questions nor previous predictions. From the private lab root, put these files in `dispatch/` and run `python3 -B dispatch/prepare.py`. Seeds 78117 and 78118 produce UTF-8 JSON arrays of questions, routing targets and example kinds. Keep the generated arrays out of Git.

| Split | Questions | Positive per tool | Positive total | Skip | Explicit quantities |
|---|---:|---:|---:|---:|---|
| Train | 6,640 | 216 | 4,320 | 2,320 | 1 and 3 |
| Calibration | 940 | 31 | 620 | 320 | 2 |

The twenty labels follow catalogue order. A positive means one named capability covers the final active request. `skip` means the example has no appropriate single-tool answer. It is a training target for declining direct execution. The caller still decides when to involve Qwen, when to abstain outright and whether a particular argument is authorized. Fictional names used for training do not grant access to any resource.

The positive set includes explicit contrasts, changes of mind, prior mentions, informal requests and combinations of readings from one tool. On 16 confusing pairs of tools, the generator swaps the two objects in the same sentence frame with the same slot, so the correct label changes even though the words are the same. This yields 224 paired groups in training and 32 in calibration. Other contrasts can mention a rival that takes a different kind of argument. The rejected alternative then uses a generic description. Negatives cover cancellation, cancellation after a change, multiple tools, explanation or history requests, quoted text, explicit rejection, ambiguity and actions outside the read-only catalogue. Random adjacent character swaps affect both positive and negative examples, leaving quoted slots intact. The `typo` category tracks only the direct-request variants. Other variants retain their semantic category.

Calibration uses separate full sentence frames, object phrases, quoted slot values and quantities. The two splits have zero matching case-folded alphanumeric keys, zero identical bags of alphanumeric words, and zero shared quoted values. The maximum calibration-to-training cosine similarity was 0.712 using character-trigram TF-IDF fitted to the training text. Independent regeneration matched both files byte for byte.

| File | SHA-256 |
|---|---|
| train.json | `a7543a56a5c808d4ad6aa46c73b2c04779019c58cb88febd431e33f324f3eb7d` |
| dev.json | `1540add008e1c2e6a83b7848f1e44bbead120843d5a2302b5490a35d064b96f5` |

The prompts are synthetic, with a deliberately balanced distribution of positive tools. They share vocabulary, related concepts and construction patterns. Some generated sentences are awkward. The split tests transfer to other phrasings of known tools. It cannot estimate real traffic frequencies or performance on new tools.
