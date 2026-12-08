#!/usr/bin/env bash
# Download the pinned grant, verify its SHA-256 and put it on PATH. Run by the first step
# of action.yml and by the test job of .github/workflows/ci.yml, so that the version and
# the checksums live only here. Reads RUNNER_OS, RUNNER_ARCH, RUNNER_TEMP and GITHUB_PATH,
# which GitHub Actions sets for every step.
set -euo pipefail

GRANT_VERSION=0.7.1

# The archives of the pinned version, with their SHA-256 from the release's checksums
# file.
case "$RUNNER_OS-$RUNNER_ARCH" in
  Linux-X64) platform=linux_amd64 sha=e02123ea9286611d01ba5ff2d71ba34227991402ac5aa668dc1d1f40573825f7 ;;
  Linux-ARM64) platform=linux_arm64 sha=cc086082418d375cb7814e510a18fed5fe592164273099595c6672bca8957dfd ;;
  macOS-X64) platform=darwin_amd64 sha=8dbe6dc487343583431ec42287f36d2652f723e0d55f1a73f4a550caf05e679a ;;
  macOS-ARM64) platform=darwin_arm64 sha=abf7fc521cf072b9d8b413e247c885304c6fb2750d2746b0204bb4c0fc9732e7 ;;
  *) echo "::error::grant has no release for $RUNNER_OS-$RUNNER_ARCH."; exit 1 ;;
esac
archive="grant_${GRANT_VERSION}_${platform}.tar.gz"
dir="$RUNNER_TEMP/grant"
mkdir -p "$dir"
curl -sSfL -o "$dir/$archive" \
  "https://github.com/anchore/grant/releases/download/v${GRANT_VERSION}/$archive"
echo "$sha  $dir/$archive" | sha256sum -c -
tar -xzf "$dir/$archive" -C "$dir" grant
echo "$dir" >> "$GITHUB_PATH"
