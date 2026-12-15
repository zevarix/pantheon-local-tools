#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT=$(unset CDPATH; cd -- "$(dirname -- "$0")/.." && pwd)
CLI=${CLI:-"$REPO_ROOT/bin/pantheon-local"}
TMP_ROOT=$(mktemp -d)
trap 'rm -rf "$TMP_ROOT"' EXIT HUP INT TERM
export HOME="$TMP_ROOT/home"
export PANTHEON_LOCAL_CONFIG="$TMP_ROOT/config/pantheon-local-tools/config"
mkdir -p "$HOME"
export SHELL=/bin/zsh

fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
assert_eq() { [ "$1" = "$2" ] || fail "expected [$2], got [$1]"; }
assert_contains() { case "$1" in *"$2"*) ;; *) fail "expected output to contain [$2], got [$1]" ;; esac; }
assert_not_contains() { case "$1" in *"$2"*) fail "expected output not to contain [$2], got [$1]" ;; *) ;; esac; }

run_guided_init() {
  input=$1
  command -v python3 >/dev/null 2>&1 || fail 'python3 is required for guided config PTY tests'
  python3 - "$CLI" "$input" <<'PY'
import errno
import os
import pty
import sys

cli = sys.argv[1]
data = sys.argv[2].encode()
pid, fd = pty.fork()
if pid == 0:
    os.execv('/bin/bash', ['bash', cli, 'config', 'init'])

while data:
    written = os.write(fd, data)
    data = data[written:]

while True:
    try:
        chunk = os.read(fd, 4096)
    except OSError as exc:
        if exc.errno == errno.EIO:
            break
        raise
    if not chunk:
        break
    sys.stdout.buffer.write(chunk)
    sys.stdout.buffer.flush()

_, status = os.waitpid(pid, 0)
if os.WIFEXITED(status):
    raise SystemExit(os.WEXITSTATUS(status))
if os.WIFSIGNALED(status):
    raise SystemExit(128 + os.WTERMSIG(status))
raise SystemExit(1)
PY
}

# The documented example must remain valid Git config data, not executable shell.
assert_eq "$(git config --file "$REPO_ROOT/config.example" --get local.provider)" 'auto'
assert_eq "$(git config --file "$REPO_ROOT/config.example" --get local.browser)" 'system'
if grep -Eq '(^|[[:space:]])(declare|source|eval)[[:space:]]' "$REPO_ROOT/config.example"; then
  fail 'config.example contains executable shell syntax'
fi

assert_eq "$(bash "$CLI" config path)" "$PANTHEON_LOCAL_CONFIG"
assert_eq "$(bash "$CLI" config get provider)" 'auto'
assert_eq "$(bash "$CLI" config get root)" "$HOME/sites/pantheon"
assert_eq "$(bash "$CLI" config get doctor-layout)" 'auto'
bash "$CLI" config set doctor-layout compact
assert_eq "$(bash "$CLI" config get doctor-layout)" 'compact'
bash "$CLI" config set doctor-layout full
assert_eq "$(bash "$CLI" config get doctor-layout)" 'full'
if bash "$CLI" config set doctor-layout unrecognized >/dev/null 2>&1; then
  fail 'config accepted unsupported Doctor layout'
fi
assert_eq "$(bash "$CLI" config get doctor-layout)" 'full'
bash "$CLI" config unset doctor-layout
assert_eq "$(bash "$CLI" config get doctor-layout)" 'auto'

# No-option init is intentionally interactive and must not hang in automation.
non_tty_output="$TMP_ROOT/non-tty.out"
if bash "$CLI" config init </dev/null >"$non_tty_output" 2>&1; then
  fail 'config init without flags unexpectedly succeeded without a terminal'
fi
assert_contains "$(cat "$non_tty_output")" 'interactive config init requires a terminal'

# Flags provide the concise, non-interactive path and may be supplied independently.
rm -f "$PANTHEON_LOCAL_CONFIG"
output=$(bash "$CLI" config init --provider ddev)
assert_contains "$output" 'Configuration saved.'
assert_contains "$output" 'provider=ddev'
assert_eq "$(bash "$CLI" config get provider)" 'ddev'
assert_eq "$(bash "$CLI" config get root)" "$HOME/sites/pantheon"

bash "$CLI" config init --root "$HOME/Flag Root" >/dev/null
assert_eq "$(bash "$CLI" config get root)" "$HOME/Flag Root"
assert_eq "$(bash "$CLI" config get provider)" 'ddev'

bash "$CLI" config init --root "$HOME/Both Root" --provider lando >/dev/null
assert_eq "$(bash "$CLI" config get root)" "$HOME/Both Root"
assert_eq "$(bash "$CLI" config get provider)" 'lando'

# Validate all requested values before writing any of them.
if bash "$CLI" config init --root "$HOME/Must Not Persist" --provider nope >/dev/null 2>&1; then
  fail 'config init accepted an invalid provider'
fi
assert_eq "$(bash "$CLI" config get root)" "$HOME/Both Root"
assert_eq "$(bash "$CLI" config get provider)" 'lando'

# Guided setup uses effective defaults/current values and confirms before writing.
# Mutation defaults to No: pressing Enter at the final prompt changes nothing.
rm -f "$PANTHEON_LOCAL_CONFIG"
output=$(run_guided_init $'\n\n\n\n')
assert_contains "$output" 'Save configuration? [y/N]'
assert_contains "$output" 'Configuration not changed.'
[ ! -e "$HOME/.zshrc" ] || fail 'cancelled guided init wrote shell startup config'
[ ! -e "$PANTHEON_LOCAL_CONFIG" ] || fail 'guided config init wrote configuration without explicit consent'

rm -f "$PANTHEON_LOCAL_CONFIG"
output=$(run_guided_init $'\n\n\ny\n')
assert_contains "$output" 'Auto - use the project DDEV or Lando configuration (recommended)'
assert_contains "$output" 'Configuration saved.'
[ -f "$HOME/.zshrc" ] || fail 'guided init did not initialize automatic navigation'
[ "$(grep -Fc '# >>> Pantheon Local Tools shell navigation >>>' "$HOME/.zshrc")" -eq 1 ] || fail 'guided init duplicated navigation hook'
assert_eq "$(bash "$CLI" config get root)" "$HOME/sites/pantheon"
assert_eq "$(bash "$CLI" config get provider)" 'auto'

rm -f "$PANTHEON_LOCAL_CONFIG"
run_guided_init $'\n2\n2\ny\n' >/dev/null
assert_eq "$(bash "$CLI" config get browser)" firefox-developer-edition
assert_eq "$(bash "$CLI" config get provider)" 'ddev'

rm -f "$PANTHEON_LOCAL_CONFIG"
run_guided_init $'\n3\n\ny\n' >/dev/null
assert_eq "$(bash "$CLI" config get provider)" 'lando'

bash "$CLI" config set root "$HOME/Keep Root"
bash "$CLI" config set provider auto
output=$(run_guided_init "$HOME/Cancelled Root"$'\n2\n2\nn\n')
assert_contains "$output" 'Configuration not changed.'
assert_eq "$(bash "$CLI" config get root)" "$HOME/Keep Root"
assert_eq "$(bash "$CLI" config get provider)" 'auto'

assert_eq "$(bash "$CLI" config get browser)" system
bash "$CLI" config set browser firefox-developer-edition
assert_eq "$(git config --file "$PANTHEON_LOCAL_CONFIG" --get local.browser)" firefox-developer-edition
bash "$CLI" config init --provider auto </dev/null >/dev/null
assert_contains "$(bash "$CLI" config list)" 'browser=firefox-developer-edition'
if bash "$CLI" config set browser 'open --other' >/dev/null 2>&1; then fail 'accepted arbitrary command'; fi
assert_eq "$(bash "$CLI" config get browser)" firefox-developer-edition
bash "$CLI" config unset browser
assert_eq "$(bash "$CLI" config get browser)" system

tilde='~'
bash "$CLI" config set root "$tilde/Pantheon Sites"
assert_eq "$(bash "$CLI" config get root)" "$HOME/Pantheon Sites"

# WSL uses Linux paths; /mnt/<drive>/... is accepted while native Windows paths are rejected.
bash "$CLI" config set root '/mnt/c/Users/example/Pantheon Sites'
assert_eq "$(bash "$CLI" config get root)" '/mnt/c/Users/example/Pantheon Sites'
if bash "$CLI" config set root 'C:\Users\example\Pantheon' >/dev/null 2>&1; then
  fail 'native Windows root path was accepted'
fi
if bash "$CLI" config set root 'relative/path' >/dev/null 2>&1; then
  fail 'relative root path was accepted'
fi

bash "$CLI" config set root "$HOME/Pantheon Sites"
bash "$CLI" config set provider lando
assert_eq "$(bash "$CLI" config get provider)" 'lando'
if bash "$CLI" config set provider nope >/dev/null 2>&1; then fail 'invalid provider was accepted'; fi

bash "$CLI" config tag set 'Client Sites.v2' 'clients/main'
assert_eq "$(bash "$CLI" config tag get 'Client Sites.v2')" 'clients/main'
assert_contains "$(bash "$CLI" config tag list)" 'Client Sites.v2=clients/main'

bash "$CLI" config tag set 'General Sites' general
bash "$CLI" config tag set 'Other Sites' other
bash "$CLI" config tag prefer set 'Client Sites.v2' 'General Sites'
assert_contains "$(bash "$CLI" config tag prefer list)" 'Client Sites.v2>General Sites'
bash "$CLI" config tag prefer set 'General Sites' 'Client Sites.v2'
assert_contains "$(bash "$CLI" config tag prefer list)" 'General Sites>Client Sites.v2'
assert_not_contains "$(bash "$CLI" config tag prefer list)" 'Client Sites.v2>General Sites'
bash "$CLI" config tag prefer set 'Other Sites' 'General Sites'
assert_contains "$(bash "$CLI" config tag prefer list)" 'Other Sites>General Sites'
bash "$CLI" config tag prefer unset 'General Sites' 'Client Sites.v2'
assert_not_contains "$(bash "$CLI" config tag prefer list)" 'General Sites>Client Sites.v2'
assert_contains "$(bash "$CLI" config tag prefer list)" 'Other Sites>General Sites'
if bash "$CLI" config tag prefer set 'Same' 'Same' >/dev/null 2>&1; then fail 'self preference was accepted'; fi
if bash "$CLI" config tag prefer set 'Client Sites.v2' 'Missing Route' >/dev/null 2>&1; then fail 'preference to an unconfigured route was accepted'; fi

if bash "$CLI" config tag set Unsafe '/absolute/path' >/dev/null 2>&1; then fail 'absolute tag directory was accepted'; fi
if bash "$CLI" config tag set Unsafe '../escape' >/dev/null 2>&1; then fail '.. tag directory was accepted'; fi
if bash "$CLI" config tag set Unsafe 'foo\\bar' >/dev/null 2>&1; then fail 'backslash tag directory was accepted'; fi

output=$(bash "$CLI" config list)
assert_contains "$output" "root=$HOME/Pantheon Sites"
assert_contains "$output" 'provider=lando'
assert_contains "$output" 'doctor-layout=auto'
assert_contains "$output" 'tag.Client Sites.v2=clients/main'
assert_contains "$output" 'route.preference=Other Sites>General Sites'
if printf '%s\n' "$output" | grep 'site-prefix' >/dev/null; then fail 'removed site-prefix setting is still exposed'; fi

bash "$CLI" config unset provider
assert_eq "$(bash "$CLI" config get provider)" 'auto'
bash "$CLI" config tag prefer set 'Client Sites.v2' 'General Sites'
bash "$CLI" config tag unset 'Client Sites.v2'
assert_not_contains "$(bash "$CLI" config tag prefer list)" 'Client Sites.v2>General Sites'
bash "$CLI" config tag unset 'General Sites'
assert_not_contains "$(bash "$CLI" config tag prefer list)" 'Other Sites>General Sites'
bash "$CLI" config tag unset 'Other Sites'
assert_eq "$(bash "$CLI" config tag list)" ''
assert_eq "$(bash "$CLI" config tag prefer list)" ''

printf 'config tests passed\n'
