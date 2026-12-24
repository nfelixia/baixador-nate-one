#!/bin/bash
# Monta "Downloads da Mari.app" (chips M e Intel) e o instalador .pkg. Roda em um Mac.
set -euo pipefail
cd "$(dirname "$0")/.."
S=saida; rm -rf $S; mkdir -p $S/dl $S/raiz $S/pkg
APP="$S/raiz/Downloads da Mari.app"; R="$APP/Contents/Resources"
mkdir -p "$APP/Contents/MacOS" "$R/bin"

pegar() { curl -fsSL --retry 4 --retry-all-errors -o "$S/dl/$2" "$1"; echo "$3  $S/dl/$2" | shasum -a 256 -c -; }
PY=https://github.com/astral-sh/python-build-standalone/releases/download/20261215
DENO=https://github.com/denoland/deno/releases/download/v2.9.10
FF=https://ffmpeg.martin-riedl.de/download/macos
pids=()
pegar "$PY/cpython-3.12.16%2B20261215-aarch64-apple-darwin-install_only_stripped.tar.gz" py-arm64.tgz 608715a9847420a9928bdf8d2fb8138b85fdd688880a5f957c25513160597255 & pids+=($!)
pegar "$PY/cpython-3.12.16%2B20261215-x86_64-apple-darwin-install_only_stripped.tar.gz" py-x86_64.tgz c6383b7e07bfda82bde259e716b1a66b57e794601bc883c4a60a14d5685fa995 & pids+=($!)
pegar $DENO/deno-aarch64-apple-darwin.zip deno-arm64.zip ca251cc3a3e5372d6e3e45fe897f618b85b810996d23397d5c07c2581e7d0b85 & pids+=($!)
pegar $DENO/deno-x86_64-apple-darwin.zip deno-x86_64.zip 23cf3f22b41bed39eb3b417f75420125241a6813f82d2e13c582b3d7da54f26c & pids+=($!)
pegar $FF/arm64/1795207104_9.1/ffmpeg.zip ffmpeg-arm64.zip 1f66e9a690a7f1c9e60b012379f8869c11818d1797f45b21dbb2f2564ba61ae1 & pids+=($!)
pegar $FF/arm64/1795207104_9.1/ffprobe.zip ffprobe-arm64.zip 6ef2df5f575042923a28537ab37adf936f28bf3e7b85de23a1447ed447ec1dbd & pids+=($!)
pegar $FF/amd64/1767299902_N-122320-g38e89fe502/ffmpeg.zip ffmpeg-x86_64.zip 6f0736d424b7426f8cbb7bba5c5448d94c976c138c669593b1f40ba534ed192f & pids+=($!)
pegar $FF/amd64/1767299902_N-122320-g38e89fe502/ffprobe.zip ffprobe-x86_64.zip 46852ce00ae6f722ed30be269f310ea96c106a4246f2905d3147c5e02293081c & pids+=($!)
for p in "${pids[@]}"; do wait "$p"; done

for a in arm64 x86_64; do
  tar -xzf $S/dl/py-$a.tgz -C $S/dl && mv $S/dl/python "$R/python-$a"
  rm -rf "$R/python-$a"/{include,share} "$R/python-$a"/lib/{tcl*,tk*,itcl*,thread*,pkgconfig,libtcl*,libtk*} "$R/python-$a"/lib/python3.12/{test,idlelib,tkinter,turtledemo,lib2to3}
  rm -f "$R/python-$a"/lib/python3.12/lib-dynload/_tkinter*
  for t in deno ffmpeg ffprobe; do mkdir -p $S/dl/$a; unzip -qo $S/dl/$t-$a.zip -d $S/dl/$a; done
done
for t in deno ffmpeg ffprobe; do lipo -create $S/dl/arm64/$t $S/dl/x86_64/$t -output "$R/bin/$t"; chmod 755 "$R/bin/$t"; done

mkdir -p "$R/app"; cp app/servidor.py mac/marca.txt "$R/app/"; cp -R app/web "$R/app/web"; cp mac/LICENCAS.txt "$R/"
"$R/python-$(uname -m)/bin/python3.12" -m pip install -q --disable-pip-version-check --no-compile --only-binary=:all: --python-version 3.12 --implementation cp \
  --platform macosx_12_0_universal2 --target "$R/app/motor" "yt-dlp[default]"
for f in $(find "$R/app/motor" -name '*.so' | tr ' ' '?'); do lipo "$f" -verify_arch arm64 x86_64; done
for a in "$R/app/motor" "$R/python-arm64/lib" "$R/python-x86_64/lib"; do "$R/python-$(uname -m)/bin/python3.12" -m compileall -q -j 0 --invalidation-mode unchecked-hash "$a" || true; done

for a in arm64 x86_64; do swiftc -O -parse-as-library -target $a-apple-macos12.0 mac/App.swift -o $S/dl/app-$a; done
lipo -create $S/dl/app-arm64 $S/dl/app-x86_64 -output "$APP/Contents/MacOS/Baixador"
cp mac/Info.plist "$APP/Contents/Info.plist"; plutil -lint "$APP/Contents/Info.plist"
I=$S/dl/icone.iconset; mkdir $I
for n in 16 32 128 256 512; do sips -z $n $n mac/icone.png --out $I/icon_${n}x$n.png >/dev/null; sips -z $((n*2)) $((n*2)) mac/icone.png --out $I/icon_${n}x$n@2x.png >/dev/null; done
iconutil -c icns $I -o "$R/icone.icns"

# assinatura local (sem conta paga da Apple): de dentro para fora
find "$R" -type f \( -name '*.so' -o -name '*.dylib' -o -perm -u+x \) -print0 | while IFS= read -r -d '' f; do
  if file -b "$f" | grep -q Mach-O; then codesign -f -s - --timestamp=none "$f" 2>/dev/null; fi; done
codesign -f -s - --timestamp=none "$APP"; codesign --verify --deep --strict --verbose=1 "$APP"

pkgbuild --analyze --root $S/raiz $S/dl/comp.plist >/dev/null
/usr/libexec/PlistBuddy -c "Set :0:BundleIsRelocatable false" $S/dl/comp.plist
pkgbuild --root $S/raiz --component-plist $S/dl/comp.plist --install-location /Applications --identifier com.nateone.downloadsdamari --version 1.0 $S/dl/baixador.pkg
productbuild --distribution mac/distribuicao.xml --resources mac/telas --package-path $S/dl "$S/pkg/Instalar-Downloads-da-Mari.pkg"
du -sh "$APP" $S/pkg/*
