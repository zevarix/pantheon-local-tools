#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT=$(unset CDPATH; cd -- "$(dirname -- "$0")/.." && pwd)
TMP_ROOT=$(mktemp -d)
trap 'rm -rf "$TMP_ROOT"' EXIT HUP INT TERM

fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
assert_eq() { [ "$1" = "$2" ] || fail "expected [$2], got [$1]"; }

if ! command -v dpkg-deb >/dev/null 2>&1; then
  printf 'debian package tests skipped (dpkg-deb unavailable)\n'
  exit 0
fi

PACKAGE=$(bash "$REPO_ROOT/packaging/debian/build-deb.sh" "$TMP_ROOT/dist")
[ -f "$PACKAGE" ] || fail 'Debian builder did not create a package'

VERSION=$(cat "$REPO_ROOT/VERSION")
assert_eq "$(dpkg-deb -f "$PACKAGE" Package)" 'pantheon-local-tools'
assert_eq "$(dpkg-deb -f "$PACKAGE" Version)" "$VERSION"
assert_eq "$(dpkg-deb -f "$PACKAGE" Architecture)" 'all'
assert_eq "$(dpkg-deb -f "$PACKAGE" Depends)" 'bash, git'

CONTROL_EXTRACT="$TMP_ROOT/control"
mkdir -p "$CONTROL_EXTRACT"
dpkg-deb -e "$PACKAGE" "$CONTROL_EXTRACT"
for maintainer_file in preinst postinst prerm postrm config triggers; do
  [ ! -e "$CONTROL_EXTRACT/$maintainer_file" ] ||
    fail "Debian package unexpectedly contains maintainer hook: $maintainer_file"
done

EXTRACT="$TMP_ROOT/root"
mkdir -p "$EXTRACT"
dpkg-deb -x "$PACKAGE" "$EXTRACT"

[ -x "$EXTRACT/usr/lib/pantheon-local-tools/bin/pantheon-local" ] || fail 'packaged command is missing or not executable'
[ -r "$EXTRACT/usr/lib/pantheon-local-tools/shell/pantheon-local.sh" ] || fail 'packaged shell navigation integration is missing'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-core" ] || fail 'packaged core module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-shell-setup" ] || fail 'packaged shell setup module is missing'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-config-profile" ] || fail 'packaged tag-profile module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-config-export" ] || fail 'packaged config-export module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-checkout" ] || fail 'packaged checkout module is missing or not executable'
[ -r "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-estate-common" ] || fail 'packaged estate-common module is missing or unreadable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-estate-status" ] || fail 'packaged estate-status module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-doctor" ] || fail 'packaged doctor module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-multidev-create" ] || fail 'packaged multidev-create module is missing or not executable'
[ -r "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-output" ] || fail 'packaged output-contract module is missing or unreadable'
[ -r "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-terminal" ] || fail 'packaged terminal-presentation module is missing or unreadable'
[ -r "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-terminus" ] || fail 'packaged Terminus module is missing or unreadable'
[ -r "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-login" ] || fail 'packaged login module is missing or unreadable'
[ -r "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-interaction" ] || fail 'packaged interaction module is missing or unreadable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-provider-url" ] || fail 'packaged URL module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-provider-init" ] || fail 'packaged provider-init module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-pull" ] || fail 'packaged pull module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-readiness" ] || fail 'packaged readiness module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-setup" ] || fail 'packaged setup module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-status" ] || fail 'packaged status module is missing or not executable'
[ -x "$EXTRACT/usr/lib/pantheon-local-tools/libexec/pantheon-local-workflow-state" ] || fail 'packaged workflow-state module is missing or not executable'
[ -f "$EXTRACT/usr/lib/pantheon-local-tools/VERSION" ] || fail 'packaged VERSION is missing'
[ -L "$EXTRACT/usr/bin/pantheon-local" ] || fail 'packaged command link is missing'
assert_eq "$(readlink "$EXTRACT/usr/bin/pantheon-local")" '../lib/pantheon-local-tools/bin/pantheon-local'
[ -L "$EXTRACT/usr/bin/plt" ] || fail 'packaged short alias link is missing'
assert_eq "$(readlink "$EXTRACT/usr/bin/plt")" '../lib/pantheon-local-tools/bin/pantheon-local'

expected="pantheon-local $VERSION"
assert_eq "$("$EXTRACT/usr/bin/pantheon-local" --version)" "$expected"
assert_eq "$("$EXTRACT/usr/bin/pantheon-local" version)" "$expected"
assert_eq "$("$EXTRACT/usr/bin/plt" --version)" "$expected"
assert_eq "$("$EXTRACT/usr/bin/plt" version)" "$expected"

export HOME="$TMP_ROOT/home"
unset XDG_CONFIG_HOME PANTHEON_LOCAL_CONFIG
mkdir -p "$HOME"
assert_eq "$("$EXTRACT/usr/bin/pantheon-local" config path)" "$HOME/.config/pantheon-local-tools/config"
"$EXTRACT/usr/bin/pantheon-local" config set provider ddev
assert_eq "$("$EXTRACT/usr/bin/pantheon-local" config get provider)" 'ddev'
"$EXTRACT/usr/bin/pantheon-local" config tag set 'Package Example' package-example
"$EXTRACT/usr/bin/pantheon-local" config tag profile set 'Package Example' config-strategy full-export
"$EXTRACT/usr/bin/pantheon-local" config tag profile set 'Package Example' config-path config/sync
assert_eq "$("$EXTRACT/usr/bin/pantheon-local" config tag profile get 'Package Example' config-strategy)" 'full-export'
assert_eq "$("$EXTRACT/usr/bin/pantheon-local" config tag profile get 'Package Example' config-path)" 'config/sync'
"$EXTRACT/usr/bin/pantheon-local" config export --help | grep -F 'MUTATES PROJECT CONFIGURATION FILES' >/dev/null 2>&1 || fail 'packaged config export help is unavailable'
"$EXTRACT/usr/bin/pantheon-local" checkout --help | grep -F 'pantheon-local checkout SITE.dev' >/dev/null 2>&1 || fail 'packaged checkout help is unavailable'
"$EXTRACT/usr/bin/pantheon-local" estate status --help | grep -F 'cross-system overview' >/dev/null 2>&1 || fail 'packaged estate status help is unavailable'
"$EXTRACT/usr/bin/pantheon-local" doctor --help | grep -F 'pantheon-local doctor [--timing] [--format default|json] [--record FILE]' >/dev/null 2>&1 || fail 'packaged doctor help is unavailable'
"$EXTRACT/usr/bin/pantheon-local" multidev create --help | grep -F 'EXPLICIT REMOTE PANTHEON WRITE' >/dev/null 2>&1 || fail 'packaged multidev create help is unavailable'
"$EXTRACT/usr/bin/pantheon-local" setup --help | grep -F 'pantheon-local setup' >/dev/null 2>&1 || fail 'packaged setup help is unavailable'
"$EXTRACT/usr/bin/pantheon-local" provider init --help | grep -F 'pantheon-local provider init --provider ddev|lando' >/dev/null 2>&1 || fail 'packaged provider-init help is unavailable'
"$EXTRACT/usr/bin/pantheon-local" readiness --help | grep -F 'pantheon-local readiness' >/dev/null 2>&1 || fail 'packaged readiness help is unavailable'

# Packaging must not ship user state, provider project configuration, or credentials.
if find "$EXTRACT" -type f -o -type l | grep -E '/\.config/|/\.lando|/\.ddev|pantheon-local-tools/state|machine-token' >/dev/null 2>&1; then
  fail 'Debian package unexpectedly contains user/provider state'
fi

printf 'debian package tests passed\n'
