#!/bin/bash
# Run from the private lab. Recover to an isolated directory and verify the saved scores.
set -euo pipefail
umask 077
case "${1:-}" in partial) mode=--partial;; final) mode=;; *) exit 2;; esac
root=$PWD
repo="${RESEARCH_REPO:-../omp-mobile-router-checkpoint}"
dest="${CHECKPOINT_DIR:-../omp-router-checkpoints}/scale-$1-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir "$dest"
dest=$(cd "$dest" && pwd)
echo "$dest"
git -C "$repo" rev-parse HEAD >"$dest/commit.txt"
git -C "$repo" archive HEAD bin src runtime package.json experiments/router >"$dest/code.tar"
# Only the experiment directory and pinned assets. The Connect key never leaves the phone.
COPYFILE_DISABLE=1 tar --no-xattrs -cf "$dest/evidence.tar" scale
COPYFILE_DISABLE=1 tar --no-xattrs -cf "$dest/router.tar" -T <(cut -c67- "$repo/src/readings.sha256";tail -3 scale/model/runtime.sha256|cut -c67-)
(cd "$dest"; shasum -a 256 *.tar commit.txt >SHA256SUMS; shasum -a 256 -c SHA256SUMS)
scratch=$(mktemp -d)
cd "$scratch"
for a in "$dest"/*.tar;do tar xf "$a";done
shasum -a256 -c src/readings.sha256 scale/model/runtime.sha256 scale/large-jobs.sha256 scale/live-jobs.sha256 >/dev/null
(cd scale/safety && shasum -a256 -c veto.sha256 >/dev/null)
for dir in blind challenge; do (cd "scale/$dir"; shasum -a256 -c SHA256SUMS >/dev/null);done
d=experiments/router/scale
for split in dev confirm;do
 if test -f "scale/$split-score.json";then
  shasum -a256 -c "scale/$split-jobs.sha256"
  python3 -B "$d/repair.py" score "$split" >"$dest/$split.log"
  cmp "scale/$split-score.json" "$root/scale/$split-score.json"
 fi
done
for step in safety/check diagnostic telemetry score audit report; do python3 -B "$d/$step.py" $mode >"$dest/$(basename "$step").log";done
for f in diagnostic.json safety/comparison.json telemetry.json summary.json audit.json report.html;do cmp "scale/$f" "$root/scale/$f";done
echo 'Verified evidence, runtime and independent replay'
