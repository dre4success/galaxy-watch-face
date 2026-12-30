#!/bin/sh
# Builds and signs a watch face APK. Usage: tools/build-apk.sh <face folder>
# A watch face holds only resources, no code, so aapt2 and apksigner are enough; Gradle isn't needed.
# Signed with this Mac's debug key: fine for installing on your own watch, not for the Play Store.
set -eu
[ -f "$1/AndroidManifest.xml" ] && [ -f "$1/res/raw/watchface.xml" ] || {
    echo "$1 isn't a watch face folder: it needs AndroidManifest.xml and res/raw/watchface.xml" >&2
    exit 1
}
face=$(cd "$1" && pwd)
name=$(basename "$face")
sdk=${ANDROID_HOME:-$HOME/Library/Android/sdk}
bt=$sdk/build-tools/${BUILD_TOOLS:-36.1.0}

# Work in a temporary folder, so a failed build leaves the last good APK alone.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$bt/aapt2" compile --dir "$face/res" -o "$tmp/res.zip"
"$bt/aapt2" link -o "$tmp/unaligned.apk" -I "$sdk/platforms/android-34/android.jar" --manifest "$face/AndroidManifest.xml" "$tmp/res.zip"
"$bt/zipalign" -f 4 "$tmp/unaligned.apk" "$tmp/$name.apk"
"$bt/apksigner" sign --v4-signing-enabled false --ks "$HOME/.android/debug.keystore" --ks-pass pass:android --key-pass pass:android "$tmp/$name.apk"
mkdir -p "$face/build"
mv "$tmp/$name.apk" "$face/build/$name.apk"
echo "$face/build/$name.apk"
