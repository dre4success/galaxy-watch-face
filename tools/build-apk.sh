#!/bin/sh
# Builds and signs a watch face APK. Usage: tools/build-apk.sh <face folder>
# A watch face holds only resources, no code, so aapt2 and apksigner are enough; Gradle isn't needed.
# Signed with this Mac's debug key: fine for installing on your own watch, not for the Play Store.
set -eu
face=$(cd "$1" && pwd)
sdk=${ANDROID_HOME:-$HOME/Library/Android/sdk}
bt=$sdk/build-tools/${BUILD_TOOLS:-36.1.0}
out=$face/build
name=$(basename "$face")
rm -rf "$out"; mkdir -p "$out"
"$bt/aapt2" compile --dir "$face/res" -o "$out/res.zip"
"$bt/aapt2" link -o "$out/unaligned.apk" -I "$sdk/platforms/android-34/android.jar" --manifest "$face/AndroidManifest.xml" "$out/res.zip"
"$bt/zipalign" -f 4 "$out/unaligned.apk" "$out/$name.apk"
"$bt/apksigner" sign --ks "$HOME/.android/debug.keystore" --ks-pass pass:android --key-pass pass:android "$out/$name.apk"
rm "$out/res.zip" "$out/unaligned.apk"
echo "$out/$name.apk"
