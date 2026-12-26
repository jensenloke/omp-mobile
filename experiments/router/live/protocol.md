# End-to-end pilot on OPPO Find N5

One fresh set of 24 authored standalone questions. Six conventional requests, six paraphrases, four changes of mind, four same-tool two-field requests and four withdrawals. Screen normalized strings and character trigram similarity against prior training and test sets before on-device execution. No further tuning on these items. Only text goes to the device. One measurement per method per prompt, rotating order. No cached results. All trials explicitly allow only current battery and shared storage reads on this phone.

1. LocalFrontier Connect with Qwen4-35B-A3B Fast chooses one of two fixed tools or SKIP.
2. Existing omp-mobile battery/storage rules alone. Abstain on a miss.
3. Frozen active lead + audit (selective reviewer) alone. Abstain on a miss.
4. Same MiniLM path, calling Connect on each abstention.

Same omp-mobile workbench execution and local formatting. No model-generated values or second generation after a lookup. Time from function entry through routing, loopback HTTP when applicable, Python and real device lookup, verification and formatted answer. Exclude starting Debian, loading JS and MiniLM, printing, test instrumentation and SSH. Include Qwen first-load cost in each four-question server block. Report initial calls separately. PR #8 final combined test server on loopback with test grants, actual release v0.7 engine, 4K context. No app UI, file operations or shell supplied by a model. If interrupted restart on a clean server and resume missing cells. No replacement of recorded errors.

Primary measure is complete requested fields returned on 20 live requests, separately report exact field sets, abstentions, partial or wrong answers and failures. Battery and storage tools return their groups, MiniLM selects a particular field. Score coverage separately from exactness. An explicit no-read on cancellation counts as success, an error does not. Compare all-request latency, complete answers and paired successful responses. This small synthetic pilot cannot establish population rates.
