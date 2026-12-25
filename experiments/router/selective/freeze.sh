#!/bin/bash
set -eo pipefail
cat contrast/frozen.sha256 > selective/frozen.sha256
shasum -a256 selective/{initial.json,protocol.md,choice.json,locked.json,engine.mjs,device.mjs,encoder.mjs,older.mjs,metrics.py,choose.py,train.json,cal.json,val.json,devstats.json} selective/{cost4,plain,div4,divce,div12}/{net.bin,tuned.onnx} >> selective/frozen.sha256
date -u > selective/locked_at.txt
