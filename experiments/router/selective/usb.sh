#!/bin/bash
set -eo pipefail
port=$(adb -d forward tcp:0 tcp:8022)
trap 'adb -d forward --remove tcp:"$port" >/dev/null' EXIT
aliasHost=$(ssh -G oppo-find-n5 2>/dev/null | awk '$1=="hostname" { print $2 }')
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o HostKeyAlias="[$aliasHost]:8022" -o Hostname=127.0.0.1 -p "$port" oppo-find-n5 "$@"
