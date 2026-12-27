#!/bin/bash
# Run from the private lab root. Archive the tested client and runtime without the phone key.
set -euo pipefail
umask 077
case "${1:-}" in partial) flag=--partial;; final) flag=;; *) exit 2;; esac
root=$PWD
repo="${RESEARCH_REPO:-../omp-mobile-router-checkpoint}"
dir=experiments/router/dispatch
out="${CHECKPOINT_DIR:-../omp-router-checkpoints}/dispatch-$1-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir "$out"
out=$(cd "$out" && pwd)
echo "$out"
git -C "$repo" rev-parse HEAD >"$out/commit.txt"
git -C "$repo" archive HEAD src bin runtime package.json experiments/router >"$out/code.tar"
COPYFILE_DISABLE=1 tar --no-xattrs -cf "$out/evidence.tar" dispatch
COPYFILE_DISABLE=1 tar --no-xattrs -cf "$out/router.tar" -T <(echo contrast/base.safetensors; cut -c67- "$repo/src/readings.sha256"; awk 'index($2,"dispatch/")!=1{print $2}'  dispatch/runtime.sha256)
(cd "$out"; shasum -a 256 *.tar commit.txt >SHA256SUMS; shasum -a 256 -c SHA256SUMS)
scratch=$(mktemp -d)
cd "$scratch"
for f in "$out"/*.tar;do tar xf "$f";done
shasum -a256 -c src/readings.sha256 dispatch/runtime.sha256 dispatch/{large,live}-jobs.sha256 >/dev/null
(cd dispatch/blind; shasum -a256 -c SHA256SUMS >/dev/null)
(cd dispatch; shasum -a256 -c inputs.sha256 outputs.sha256 >/dev/null)
python3 -B "$dir/diagnostic.py" >"$out/diagnostic.log"
python3 -B "$dir/analyze.py" $flag >"$out/analysis.log"
python3 -B "$dir/handoff.py" $flag >"$out/handoff.log"
for name in diagnostic summary telemetry handoff;do cmp "dispatch/$name.json" "$root/dispatch/$name.json";done
if test -f "$dir/report.py" && test -f "$root/dispatch/report.html";then
 python3 -B "$dir/report.py" $flag
 cmp dispatch/report.html "$root/dispatch/report.html"
fi
echo 'Private recovery verified'
