#!/usr/bin/env bash
# يبني APK موقّع لبرنامج الطالب من غير Gradle: aapt2 + javac + d8 + apksigner.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=${ROOT:-$HERE/..}
SDK=${ANDROID_SDK_ROOT:-/workspace/sdk}
BT="$SDK/android-14"
PLATFORM="$SDK/android-34/android.jar"
export JAVA_HOME=${JAVA_HOME:-/workspace/jdk-17.0.21.1+2}
export PATH="$JAVA_HOME/bin:$PATH"
KEYSTORE=${KEYSTORE:?KEYSTORE required}
KS_PASS_FILE=${KS_PASS_FILE:?KS_PASS_FILE required}
KEY_ALIAS=${KEY_ALIAS:-lessons}
KEY_PASS_FILE=${KEY_PASS_FILE:-$KS_PASS_FILE.key}
VERSION_NAME=${VERSION_NAME:-1.0.0}
STATS_URL=${STATS_URL:-}
VERSION_CODE=${VERSION_CODE:-1}
OUT=${OUT:-$HERE/build}
PKG=com.almandoub.lessons

rm -rf "$OUT"
mkdir -p "$OUT/gen" "$OUT/classes" "$OUT/dex"

echo "== 1/6 نسخ ملفات الموقع جوه الـAPK =="
WWW="$HERE/assets/www"
rm -rf "$HERE/assets"
mkdir -p "$WWW/content"
cp "$ROOT/index.html" "$ROOT/manifest.webmanifest" "$WWW/"
cp -r "$ROOT/assets" "$WWW/assets"
cp -r "$ROOT/icons" "$WWW/icons"
cp "$ROOT/content/index.json" "$WWW/content/index.json"
cp "$HERE/web/mascot.png" "$WWW/mascot.png"
python3 "$HERE/gen-sizes.py" "$ROOT/content" "$WWW/content/sizes.json"
cp "$HERE/web/android.js" "$WWW/assets/js/android.js"

python3 - "$WWW" "$VERSION_NAME" "${STATS_URL:-}" <<'PY'
import sys, os
www = sys.argv[1]
p = os.path.join(www, 'index.html')
s = open(p, encoding='utf-8').read()
ver = sys.argv[2] if len(sys.argv) > 2 else ''
stats = sys.argv[3] if len(sys.argv) > 3 else ''
inject = '<script>window.__ANDROID_APP__=true;</script>\n<script src="assets/js/android.js"></script>\n'
needle = '<script src="assets/js/boot.js"></script>'
assert needle in s, 'boot.js script tag not found in index.html'
if 'android.js' not in s:
    s = s.replace(needle, inject + needle)
if '__APP_VERSION__' not in s:
    head = '<script>window.__APP_VERSION__="%s";window.__STATS_URL__="%s";</script>' % (ver, stats)
    s = s.replace('<head>', '<head>\n' + head, 1)
open(p, 'w', encoding='utf-8').write(s)
b = os.path.join(www, 'assets/js/boot.js')
t = open(b, encoding='utf-8').read()
old = "'serviceWorker' in navigator"
assert old in t, 'service worker check not found'
if '!window.__ANDROID_APP__ &&' not in t:
    t = t.replace(old, "!window.__ANDROID_APP__ && " + old, 1)
open(b, 'w', encoding='utf-8').write(t)
print('   shell ok:', len(s), 'bytes index.html')
PY

echo "== 2/6 aapt2 compile =="
"$BT/aapt2" compile --dir "$HERE/res" -o "$OUT/res.zip"

echo "== 3/6 aapt2 link =="
"$BT/aapt2" link \
  -o "$OUT/base.apk" \
  -I "$PLATFORM" \
  --manifest "$HERE/AndroidManifest.xml" \
  -A "$HERE/assets" \
  --java "$OUT/gen" \
  --min-sdk-version 24 \
  --target-sdk-version 34 \
  --version-code "$VERSION_CODE" \
  --version-name "$VERSION_NAME" \
  "$OUT/res.zip"

echo "== 4/6 javac + d8 =="
find "$HERE/src" -name '*.java' > "$OUT/sources.txt"
echo "$OUT/gen/${PKG//.//}/R.java" >> "$OUT/sources.txt"
javac -nowarn -encoding UTF-8 -source 8 -target 8 -classpath "$PLATFORM" -d "$OUT/classes" @"$OUT/sources.txt"
find "$OUT/classes" -name '*.class' > "$OUT/classes.txt"
"$BT/d8" --min-api 24 --lib "$PLATFORM" --output "$OUT/dex" @"$OUT/classes.txt"

echo "== 5/6 دمج dex + zipalign =="
(cd "$OUT/dex" && zip -q -X "$OUT/base.apk" classes.dex)
"$BT/zipalign" -f -p 4 "$OUT/base.apk" "$OUT/aligned.apk"

echo "== 6/6 توقيع =="
"$BT/apksigner" sign \
  --ks "$KEYSTORE" \
  --ks-pass "file:$KS_PASS_FILE" \
  --key-pass "file:$KEY_PASS_FILE" \
  --ks-key-alias "$KEY_ALIAS" \
  --v1-signing-enabled true \
  --v2-signing-enabled true \
  --out "$OUT/app-release.apk" \
  "$OUT/aligned.apk"

"$BT/apksigner" verify --print-certs "$OUT/app-release.apk" | head -5
ls -la "$OUT/app-release.apk"
