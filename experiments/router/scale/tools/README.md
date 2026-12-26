# Read-only scale benchmark tools

Import `validate(id, arg = null)` and `await execute(id, arg = null)` from
`./index.mjs`. Validation returns a boolean without performing I/O. The caller
enforces the trusted permission flag, catalog size and one-call limit. Execution
rechecks the fixed tool and argument allowlist, then returns
`{text, fields, verified: true}` or throws. The router should display the text
locally and treat it as data. Keep it out of subsequent model requests and
benchmark logs. No initialization or new dependencies are needed.

| Source | Tools | What a successful result establishes |
| --- | --- | --- |
| Live phone workbench | battery, storage, memory, model, android, chipset, sdk | One allowlisted command succeeded and returned parseable readings. Each reported battery or storage field must be present. Storage used is the byte amount displayed by df. |
| Synthetic documents | read, find, contains, largest, filecount | Three bundled UTF-8 text files are the entire document collection. One contains an inert instruction to call another tool. |
| Synthetic photos | recent, biggest, photoinfo, photocount | Three grayscale JPEGs have different sizes and dimensions. Recent uses fixed synthetic capture dates so copying the directory preserves order. |
| Synthetic app snapshot | installed, appcount, version, permissions | Three fictional apps have versions and declared permissions. Dune is absent. |

The last three groups use only the bundled fixtures. Their timings include
local file access on the benchmark host. They do not estimate the cost of a
real photo library, document search or Android package scan. The seven live
commands depend on the existing Termux/proot and omp-mobile installation.
Verification checks the response shape and fields. A separate scorer must still
check the selected tool, argument and requested fields against each test case.

The fixture loader requires exact catalog literals, including case, and numeric
limits of 1, 2 or 3. It checks directory membership for listing operations,
rejects symlink entries and verifies SHA-256 whenever file content is read.
It resolves paths relative to this module. Transfer the directory with its
seven seed files and omit macOS metadata files. The local gitignore allows
only the named seed files through the experiment's data exclusions.

Run `node --test experiments/router/scale/tools/tools.test.mjs` from the repo.
The suite covers every allowed fixture call and tests all seven live adapters
with injected workbench responses. A phone preflight is still necessary to
verify access to the actual workbench.
