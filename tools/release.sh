#!/usr/bin/env bash
# Build the ESP8266 distribution locally. No upload, tagging or publishing.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -x .venv-release/bin/pio ]]; then
  export PATH="$PWD/.venv-release/bin:$PATH"
fi
for tool in python3 pio c++ node sha256sum; do
  command -v "$tool" >/dev/null || { echo "Missing $tool. See README.md for setup." >&2; exit 1; }
done
python3 -c 'import PIL'
python3 tools/gzip_webui.py --check
export PLATFORMIO_BUILD_FLAGS='-D FW_VERSION_SUFFIX=\"-yagee\"'
pio run -e smalltv
test -s .pio/build/smalltv/firmware.bin
python3 tools/ci_checks.py size --envs smalltv --min-free 8192
sh tests/notify/run.sh
sh tests/update/run.sh
sh tests/buildflags/run.sh
python3 tools/package_release.py
(cd dist && sha256sum --check SHA256SUMS)
