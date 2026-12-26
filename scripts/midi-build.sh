#!/bin/bash
# Build and validate an ARM64 Midi candidate. Never deploy from this script.
set -euo pipefail
cd "$(dirname "$0")/.."
base=$(awk '/^\[workspace.package\]/{found=1} found && /^version = /{gsub(/"/,"",$3);print $3;exit}' jarvis/Cargo.toml)
rev=${1:-}
[[ $base =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && $rev =~ ^[1-9][0-9]{0,7}$ ]] || {
    echo 'Usage: bash scripts/midi-build.sh <positive numeric revision>' >&2
    exit 2
}
export VERSION="$base.$rev" REPO=burninganus/YaJarvis STATION_ARCHES=arm64
export JARVIS_REPO="$REPO" CI=true
for tool in cmake ninja npm cargo rustc zig qemu-aarch64 zip; do command -v "$tool" >/dev/null; done
[[ $(zig version) == 0.15.2 ]] || { echo 'Expected Zig 0.15.2' >&2; exit 1; }
for target in aarch64-unknown-linux-musl armv7-unknown-linux-gnueabihf; do
    test -d "$(rustc --target "$target" --print target-libdir)" || { echo "Missing Rust target $target" >&2; exit 1; }
done
npm ci --no-audit --no-fund
npm run build
export JARVIS_UI="$PWD/build/ui/panel"
(cd jarvis && cargo test --locked --workspace --all-features)
# Do not mix artifacts from different builds or architectures.
if [[ -d build/release ]]; then
    mv build/release "$(mktemp -d build/previous.XXXXXXXX)/release"
fi
sh build.sh
python3 scripts/midi-verify.py "$VERSION"
