#!/bin/bash
set -eo pipefail
bash selective/sync.sh selective/{locked.json,live.mjs,older.mjs}
python3 selective/monitor.py gate
bash selective/usb.sh 'cd ~/router-lab-v1 && proot-distro login debian --bind "$PWD:/lab" --work-dir /lab -- node selective/live.mjs'
bash selective/usb.sh 'cat ~/router-lab-v1/selective/live.json' >selective/live.json
