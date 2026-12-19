#!/usr/bin/env bash
# Downloads the Rerun web viewer (used by the rerun shortcode) into static/lib/rerun/.
# Not in git: the viewer's .wasm is 75 MB. Run once locally before `hugo server`; the deploy
# workflow runs it before every build. The release is verified by SHA-256.
# To update: change VERSION and SHA256 (the "digest" of rerun-js-web-viewer.tar.gz on the
# GitHub release page), and regenerate the .rrd files with the same rerun-sdk version.
set -euo pipefail
VERSION=0.47.0
SHA256=bc9e160b684425dc411be55540be884dc127bb7b6d7034811215e121ade31c45

dest="$(cd "$(dirname "$0")/.." && pwd)/static/lib/rerun"
if [ -f "$dest/VERSION" ] && [ "$(cat "$dest/VERSION")" = "$VERSION" ]; then
  echo "Rerun web viewer $VERSION already in $dest"; exit 0
fi
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
curl -fsSL -o "$tmp/viewer.tar.gz" "https://github.com/rerun-io/rerun/releases/download/$VERSION/rerun-js-web-viewer.tar.gz"
echo "$SHA256  $tmp/viewer.tar.gz" | sha256sum -c -
tar -xzf "$tmp/viewer.tar.gz" -C "$tmp" package/index.js package/re_viewer.js package/re_viewer_bg.wasm
rm -rf "$dest"; mkdir -p "$dest"
mv "$tmp/package/index.js" "$tmp/package/re_viewer.js" "$tmp/package/re_viewer_bg.wasm" "$dest/"
echo "$VERSION" > "$dest/VERSION"
echo "Rerun web viewer $VERSION -> $dest"
