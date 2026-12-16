#!/bin/bash
# Build against Android SDK 36 with JDK 17 and the developer's debug key.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
sdk=${ANDROID_SDK_ROOT:-${ANDROID_HOME:?set ANDROID_HOME or ANDROID_SDK_ROOT}}
bt="$sdk/build-tools/36.0.0"
jar="$sdk/platforms/android-36/android.jar"
dest=${1:?supply an absolute, unused output APK path}
[[ $dest == /* && ! -e $dest ]]
tmp=$(mktemp -d)
trap 'find "$tmp" -depth -delete' EXIT
mkdir "$tmp/classes"
"$bt/aapt2" link -I "$jar" --manifest AndroidManifest.xml -o "$tmp/bridge.apk"
javac --release 11 -classpath "$jar" -d "$tmp/classes" Dictate.java
"$bt/d8" --min-api 28 --lib "$jar" --output "$tmp" "$tmp"/classes/org/ompmobile/hex/*.class
(cd "$tmp" && zip -q -0 bridge.apk classes.dex)
"$bt/zipalign" -f 4 "$tmp/bridge.apk" "$tmp/aligned.apk"
"$bt/apksigner" sign --ks "$HOME/.android/debug.keystore" --ks-key-alias androiddebugkey \
    --ks-pass pass:android --out "$dest" "$tmp/aligned.apk"
"$bt/apksigner" verify "$dest"
"$bt/aapt" dump permissions "$dest"
