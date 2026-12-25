set -eo pipefail
shasum -a256 -c active/{assets,frozen}.sha256 >/dev/null
COPYFILE_DISABLE=1 tar --no-xattrs -cf - active/{run.mjs,engine.mjs,flag.mjs,single.mjs,thermal.py,methods.json,assets.sha256} active/a/{lead,lead2}/{net.bin,flag.bin,tuned.onnx} active/b/{audit,audit2}/{net.bin,tuned.onnx} |ssh -o ServerAliveInterval=30 oppo-find-n5 'cd ~/router-lab-v1 && tar xf - && sha256sum -c active/assets.sha256'
