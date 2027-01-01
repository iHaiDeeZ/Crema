#!/usr/bin/env bash
# Package the PS4 Cemu build (after configure-cemu.sh + build-cemu.sh) as Crema, CREM00001
# (IV0000-CREM00001_00-CREMA00000000000.pkg; before v01.17 it was CEMU00001): eboot.bin, Cemu's
# data folders (resources, gameProfiles) and the launcher's assets in /app0.
#   CEMU_PS4_VERSION=01.00 package-cemu.sh [upload]
# upload: puts the pkg in the console's /data/pkg (install it with GoldHEN's Package Installer).
# A game's own app (CMake CREMA_AOT_OBJECTS, its code translated ahead of time and linked in; it
# boots that game): CEMU_BUILD=<its build dir> CEMU_PS4_APP_ID=CREM00003 CEMU_PS4_APP_NAME="..."
# CEMU_PS4_APP_LABEL=... CEMU_PS4_APP_FILE=... [CEMU_PS4_ICON=<512x512 png>].
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/ps4-env.sh"
SRC="${CEMU_SRC:-$PS4_BUILD_ROOT/src/Cemu}"
BUILD="${CEMU_BUILD:-$PS4_BUILD_ROOT/build/cemu}"
# the linked program the eboot is made from (a game's own app: another name, both come from one tree)
PROGRAM="$SRC/bin/Cemu_release"
[ -n "${CEMU_PS4_APP_ID:-}" ] && PROGRAM="$SRC/bin/Cemu_release_app"
EBOOT="$BUILD/src/CemuBin_eboot/eboot.bin"
VERSION="${CEMU_PS4_VERSION:-01.00}"
HOST="ftp://${PS4_HOST:-192.168.0.90}:${PS4_FTP_PORT:-2121}"

[ -f "$EBOOT" ] || { echo "missing $EBOOT: build first" >&2; exit 1; }
# an eboot older than the linked program means create-fself failed: never package it
# the last build must have no compile errors and a fresh eboot (a failed compile leaves the old program
# and eboot in place, which the age check below can't see)
BUILD_LOG="${CEMU_BUILD_LOG:-$PS4_BUILD_ROOT/logs/build.log}"
if [ -f "$BUILD_LOG" ] && grep -qE "error:|^FAILED|Failed to build FSELF" "$BUILD_LOG"; then
    echo "the last build failed ($BUILD_LOG): not packaging" >&2; exit 1
fi
[ "$EBOOT" -nt "$PROGRAM" ] || { echo "$EBOOT is older than $PROGRAM: the last build did not make an eboot" >&2; exit 1; }
[[ "$VERSION" =~ ^[0-9][0-9]\.[0-9][0-9]$ ]] || { echo "version must look like 01.00" >&2; exit 1; }
STAGE="$PS4_BUILD_ROOT/build/cemu-stage"
[ -n "${CEMU_PS4_APP_ID:-}" ] && STAGE="$PS4_BUILD_ROOT/build/cemu-stage-app"
rm -rf "$STAGE"
mkdir -p "$STAGE/sce_sys"
cp "$EBOOT" "$STAGE/eboot.bin"
cp "${CEMU_PS4_ICON:-$HERE/../sce_sys/icon0.png}" "$STAGE/sce_sys/icon0.png"
cp -r "$SRC/bin/resources" "$SRC/bin/gameProfiles" "$STAGE/"
# the launcher's fonts, sounds, languages (xmb/, from DolphinPS4) and artwork (launcher/)
cp -r "$HERE/../launcher-assets/xmb" "$HERE/../launcher-assets/launcher" "$STAGE/"
# the recommended settings for tested games (CremaSettings.h; the newest comes from GitHub)
cp "$HERE/../game-settings.ini" "$STAGE/"
# graphic packs that come with Crema (copied into graphicPacks/Crema at start: GraphicPack2.cpp)
cp -r "$HERE/../graphic-packs" "$STAGE/graphicPacks"
echo "$VERSION" > "$STAGE/version.txt"
# when this package was made: the Lab Link's hello names the build with it (gui/ps4/CremaLink.cpp)
date -u '+%Y-%m-%d %H:%M:%S UTC' > "$STAGE/build.txt"
# PkgTool's pkg_build crashes ("Sequence contains no elements") on empty folders.
find "$STAGE" -type d -empty -delete
# Vulkan (RADV on GNM) runs under the plain homebrew identity (4.5 GiB of direct memory).
# CEMU_PS4_LAB=1: the experimental line as its own app, "Crema Lab" (CREM00002), installed next to
# Crema (the stable line) - both use /data/Crema
if [ -n "${CEMU_PS4_APP_ID:-}" ]; then
    APP_ID=$CEMU_PS4_APP_ID; APP_NAME="$CEMU_PS4_APP_NAME"; APP_LABEL=$CEMU_PS4_APP_LABEL; APP_FILE=$CEMU_PS4_APP_FILE
    # (no updater: the app boots its game, not the launcher; its packages are never released)
    echo app >> "$STAGE/version.txt"
elif [ -n "${CEMU_PS4_LAB:-}" ]; then
    APP_ID=CREM00002; APP_NAME="Crema Lab"; APP_LABEL=CREMALAB; APP_FILE=Crema-Lab
    # version.txt's second line: the updater (CremaUpdater.h) looks for Crema-Lab-v<version>.pkg
    echo lab >> "$STAGE/version.txt"
else
    APP_ID=CREM00001; APP_NAME="Crema"; APP_LABEL=CREMA; APP_FILE=Crema
fi
PKG="$(SFO_STYLE=plain NO_RIGHT_SPRX=1 "$HERE/make-pkg.sh" "$STAGE" "$APP_ID" "$APP_NAME" "$VERSION" "$APP_LABEL" "$PS4_BUILD_ROOT/out" | tail -1)"
ls -la "$PKG"
# a copy next to the repo (E:\PS4 Projects\CEMUPS4\out), easy to find from Windows; *.pkg is ignored by git.
# Its name is what a GitHub release needs for the in-app updater: Crema-v<version>.pkg /
# Crema-Lab-v<version>.pkg (CremaUpdater.h).
mkdir -p "$HERE/../out"
cp "$PKG" "$HERE/../out/$APP_FILE-v$VERSION.pkg"
# Keep the symbols of every packaged build: crash logs must be symbolized against the exact binary.
mkdir -p "$PS4_BUILD_ROOT/oelf"
SYMBOLS="v$VERSION"
[ -n "${CEMU_PS4_APP_ID:-}" ] && SYMBOLS="$APP_FILE-v$VERSION"
cp "$BUILD/src/CemuBin_eboot/CemuBin.oelf" "$PS4_BUILD_ROOT/oelf/$SYMBOLS.oelf"
cp "$PROGRAM" "$PS4_BUILD_ROOT/oelf/$SYMBOLS.elf"
if [ "${1:-}" = upload ]; then
    # the old package goes first, so the size check below can't pass on it (two builds can have
    # the same size); an upload from WSL has reported success while the old package stayed
    curl -s -Q "DELE /data/pkg/$(basename "$PKG")" "$HOST/" -o /dev/null 2>/dev/null || true
    curl -sS -T "$PKG" "$HOST/data/pkg/"
    REMOTE_SIZE="$(curl -s --max-time 30 "$HOST/data/pkg/" | awk -v f="$(basename "$PKG")" '$NF == f {print $5}')"
    if [ "$REMOTE_SIZE" != "$(stat -c %s "$PKG")" ]; then
        echo "UPLOAD FAILED: /data/pkg/$(basename "$PKG") is ${REMOTE_SIZE:-missing} bytes, not $(stat -c %s "$PKG")" >&2
        exit 1
    fi
    echo "uploaded $(basename "$PKG") ($REMOTE_SIZE bytes, checked)"
    # the package from before the rename (CEMU00001), superseded: /data/pkg stays clean
    curl -sS -Q "DELE /data/pkg/IV0000-CEMU00001_00-CEMUPS4000000000.pkg" "$HOST/" -o /dev/null 2>/dev/null &&
        echo "removed the old IV0000-CEMU00001_00-CEMUPS4000000000.pkg from /data/pkg" || true
    # (The test homebrew in tests/out is uploaded by hand now: creating data_dir/games from here
    # before the app has run made it skip moving the old /data/CemuPS4 into /data/Crema.)
fi
