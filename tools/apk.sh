#!/usr/bin/env bash
# Builds build/support.apk without Gradle: the Blood library, two fonts and the icon. 64-bit ARM only.
# Needs the Android SDK (platform 35, build-tools, NDK) and a JDK, for the packing tools.
#
#   tools/apk.sh          the app
#   tools/apk.sh --mock   build/mock.apk: a second app, "Support mock", that talks to tools/mock.py
#
# The version code is the time in minutes, so a newer build always installs over an older one.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.blood/bin:$PATH"
sdk=${ANDROID_HOME:-$HOME/android-sdk}
bt=$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)
jar="$sdk/platforms/android-35/android.jar"
[ -f "$jar" ] || { echo "no $jar: sdkmanager 'platforms;android-35'" >&2; exit 1; }
export ANDROID_NDK_HOME=${ANDROID_NDK_HOME:-$(ls -d "$sdk"/ndk/* | sort -V | tail -1)}
# `java` may be a lone link without the rest of the JDK beside it.
jdk=${JAVA_HOME:-$(dirname "$(dirname "$(readlink -f "$(command -v java)")")")}
export JAVA_HOME="$jdk" PATH="$jdk/bin:$PATH"

out=support extra=()
if [ "${1:-}" = "--mock" ]; then out=mock; extra=(--debug-mode --rename-manifest-package dev.support.blood.mock --rename-resources-package dev.support.blood); fi

work=$PWD/build/apk-$out
mkdir -p "$work/lib/arm64-v8a" "$work/res/values"
nice -n 19 ${CORES:+taskset -c $CORES} blood build support.main --emit cdylib --release --target android-arm64 -o "$work/lib/arm64-v8a/libsupport.so"
if [ $out = mock ]; then
  # A second value of the same name from a later -R wins.
  echo "<resources><string name=\"name\">Support mock</string><string name=\"server\">${MOCK:-http://10.0.2.2:8931}</string><bool name=\"plain\">true</bool></resources>"  > "$work/res/values/strings.xml"
  "$bt/aapt2" compile --dir "$work/res" -o "$work/over.zip"
  extra+=(-R "$work/over.zip" --auto-add-overlay)
fi
"$bt/aapt2" compile --dir android/res -o "$work/res.zip"
"$bt/aapt2" link -I "$jar" --manifest android/AndroidManifest.xml -A android/assets \
  --min-sdk-version 30 --target-sdk-version 35 --version-code "${VERSION_CODE:-$(($(date +%s) / 60))}" --version-name "${VERSION_NAME:-0.5.0}" \
  "${extra[@]}" -o "$work/base.apk" "$work/res.zip"
# Stored, not compressed: Android maps the library straight out of the APK.
(cd "$work" && jar u0f base.apk lib/arm64-v8a/libsupport.so)
"$bt/zipalign" -f -P 16 4 "$work/base.apk" "$work/aligned.apk"

# A throwaway key. Android only updates an app signed with the same one, so keep build/debug.keystore.
key=build/debug.keystore
[ -f "$key" ] || keytool -genkeypair -keystore "$key" -storepass android -keypass android -alias debug \
  -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Support debug"
"$bt/apksigner" -J-enable-native-access=ALL-UNNAMED sign --ks "$key" --ks-pass pass:android --out "build/$out.apk" "$work/aligned.apk"
"$bt/apksigner" -J-enable-native-access=ALL-UNNAMED verify "build/$out.apk"
ls -la "build/$out.apk"
