set -eo pipefail
shasum -a 256 cascade/{embed.mjs,fit.py,protocol.md,gate.json,run.mjs,verifier.mjs,thermal.py} rank/{engine.mjs,locked.json,ranker/net.bin,ranker/tuned.onnx} candidate/{fields.json,names.json,words.mjs,cross/tuned.onnx,cross/net.bin} selective/{initial.json,encoder.mjs} vocab.txt >cascade/frozen.sha256
date -u >cascade/time.txt
