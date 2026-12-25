#!/bin/bash
set -eo pipefail
COPYFILE_DISABLE=1 tar --no-xattrs -cf - "$@"|bash selective/usb.sh 'cd ~/router-lab-v1 && tar xf -'
