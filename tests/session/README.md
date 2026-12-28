# OMP session regression checks

Run from the repository root with Python 3.9 or later and a local OMP executable. Use the CLI itself. A phone launcher may start a real adapter or select a different profile. No account, model download, phone or GPU is required.

```sh
python3 -I -B tests/session/run.py "$(command -v omp)"
```

The fixture loads this checkout's mobile extension and configuration. A scripted provider on an ephemeral loopback port supplies 35B-style responses. Each test uses a private temporary home, agent directory, daemon directory, work area and journal. Only the executable and PATH come from the host. No existing session is resumed.

Two capability questions must each make one provider request and zero tool calls. A fresh process must receive the entire first exchange, preserve the session ID and append to the same journal. The test checks all four messages on disk. A separate Bash proposal must be refused because there is no interactive approval UI. The tool result must reach the provider and the proposed marker file must remain absent.

## Exercise the interactive exit path

On a Unix host with a pseudoterminal, use the raw OMP binary. This check drives its own disposable terminal, sends a synthetic prompt, exits via `/exit` and resumes the journal in a fresh process. It uses the same loopback provider and never sends input to an existing terminal.

```sh
python3 -B tests/session/interactive.py /path/to/omp
```

On a Termux phone, open the test terminal **outside** PRoot. Nested terminal output
can bypass the test harness. Use a checkout visible to both Termux and Debian.
The following command runs in native Termux. Replace the executable path and
user with their values inside Debian.

```sh
python3 -B tests/session/interactive.py /path/to/debian/omp --debian-user USER
```

The native process creates the test terminal and starts `proot-distro`.
The Debian process receives a clean environment, temporary storage and the
same scripted model used by the noninteractive test. This check never starts
the managed phone launcher or asks a live model for a response.

## Stall the lease service

```sh
python3 -I -B tests/session/run.py "$(command -v omp)" --stall
```

The optional loopback daemon emulates OMP's session lease handshake and leaves listener registration unanswered. The test requires an actual registration attempt and a wait through the ten-second deadline. On a build with offline lease fallback, the turn must reach disk. A second process must then restore the exact exchange and append another turn. Allow time for multiple waits. This tests persistence under a controlled stall. It does not establish what caused a particular phone timeout or guarantee a quick response.

## Compare the original and fixed binaries

Pass paths to both unpacked executables. This version-specific regression deliberately expects the failure on 19.6.1.

```sh
python3 -I -B tests/session/run.py /path/to/omp-19.7.1 \
  --previous /path/to/omp-19.6.1 --stall
```

| Check | Expected outcome |
| --- | --- |
| Ordinary journal | 19.6.1 writes, 19.7.1 resumes, 19.6.1 resumes again. One session ID and six messages survive. |
| Stalled 19.6.1 | The CLI reports the lease claim timeout and writes no journal. It may stop before contacting the scripted provider. |
| Stalled 19.7.1 | The CLI saves the turn offline. The next process can reopen and continue it. |

Omit `--stall` for the journal compatibility check without the induced timeout. The CLI timeout behavior lives in OMP core. These tests exercise the installed builds without modifying either executable. The opt-in checks run separately from `tests/run.sh`.
