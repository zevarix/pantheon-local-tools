#!/usr/bin/env bash
set -euo pipefail
repo=$(unset CDPATH; cd -- "$(dirname -- "$0")/.." && pwd)
CLI=${CLI:-"$repo/bin/pantheon-local"}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/home" PANTHEON_LOCAL_CONFIG="$tmp/config" LOG="$tmp/log"
export PATH="$tmp/bin:$PATH"
unset WSL_INTEROP WSL_DISTRO_NAME
mkdir -p "$tmp/bin" "$HOME" "$tmp/site/.ddev/providers"
cd "$tmp/site"
git init -q
mkdir -p .git/pantheon-local-tools
state=.git/pantheon-local-tools/state
git config --file "$state" pantheon.site example-site
git config --file "$state" pantheon.environment feature
git config --file "$state" local.name example-site-feature
touch composer.json .lando.yml .ddev/config.yaml .ddev/providers/pantheon.yaml
git add .
git -c user.name=Test -c user.email=test@example.com commit -qm 'Create local checkout'

fail() { echo "FAIL: $1" >&2; exit 1; }
contains() { grep -Fq "$1" "$tmp/out" || fail "missing message: $1"; }
absent() { if grep -Fq "$1" "$LOG"; then fail "unexpected operation: $1"; fi; }

cat > "$tmp/bin/provider" <<'MOCK'
#!/usr/bin/env bash
set -eu
echo "${0##*/} $1 ${2:-}" >> "$LOG"
case "$1" in
  info) printf '["%s/"]\n' "$ORIGIN" ;;
  describe) printf '{"raw":{"primary_url":"%s"}}\n' "$ORIGIN" ;;
  drush)
    if [ "$2" = cr ] && [ "${MODE:-}" = cache ]; then exit 7; fi
    if [ "$2" = uli ]; then
      [ "$#" = 4 ] && [ "$3" = --no-browser ] && [ "$4" = "--uri=$ORIGIN" ] || exit 8
      [ "$(git config --file .git/pantheon-local-tools/state --get bootstrap.status)" = complete ] || exit 9
      echo fixtureOnly >&2
      echo "${RESULT:-$ORIGIN/user/reset/1/123/fixtureOnly/login}"
      if [ "${MODE:-}" = drush ]; then exit 10; fi
    fi ;;
esac
MOCK
cat > "$tmp/bin/launcher" <<'MOCK'
#!/usr/bin/env bash
set -eu
cmd=${0##*/}
case "$cmd" in
  powershell.exe)
    case "$*" in
      *fixtureOnly*) exit 11 ;;
      *Test-Path*) echo preflight >> "$LOG"; [ "${MODE:-}" != missing ]; exit ;;
      *'-ArgumentList'*) cmd=windows-firefox ;;
      *'Start-Process'*) cmd=windows-system ;;
      *) exit 12 ;;
    esac
    IFS= read -r url ;;
  open)
    if [ "$#" = 3 ]; then
      [ "$1" = -a ] && [[ "$2" == *'/Firefox Developer Edition.app' ]] || exit 13
      cmd=mac-firefox
      shift 2
    fi
    url=$1 ;;
  *) url=$1 ;;
esac
echo "launch $cmd" >> "$LOG"
echo "$url"
echo "$url" >&2
[ "$url" = "$ORIGIN/user/reset/1/123/fixtureOnly/login" ] || exit 14
[ "${MODE:-}" != launch ]
MOCK
cat > "$tmp/bin/uname" <<'MOCK'
#!/usr/bin/env bash
echo "$OS_NAME"
MOCK
for tool in lando ddev; do cp "$tmp/bin/provider" "$tmp/bin/$tool"; done
for tool in open xdg-open firefox-developer-edition powershell.exe; do cp "$tmp/bin/launcher" "$tmp/bin/$tool"; done
chmod +x "$tmp/bin/"*
export OS_NAME=Linux ORIGIN=https://example-site-feature.lndo.site
provider=lando
run() {
  : > "$LOG"
  local rc=0
  bash "$CLI" setup --provider "$provider" "$@" </dev/null >"$tmp/out" 2>&1 || rc=$?
  if grep -Fq fixtureOnly "$tmp/out" "$LOG" .git/pantheon-local-tools/*; then fail 'login material disclosed'; fi
  return "$rc"
}
success() {
  run --open-login
  [ "$(tail -n 2 "$LOG")" = "$provider drush uli
launch $1" ] || fail "unexpected launcher or order for $1"
  if grep -q 'Warning:' "$tmp/out"; then fail "login failed for $1"; fi
}
warning() {
  run --open-login
  contains 'Warning: setup succeeded'
  [ "$(git config --file "$state" --get bootstrap.status)" = complete ] || fail 'lost completed setup'
}
run
absent 'drush uli'
absent launch
run --open-login --dry-run
contains 'After success'
[ ! -s "$LOG" ] || fail 'dry-run ran a command'
if run --open-login --open-login; then fail 'duplicate flag accepted'; fi
if MODE=cache run --open-login; then fail 'ignored cache rebuild failure'; fi
absent 'drush uli'
absent launch

success xdg-open
OS_NAME=Darwin success open
WSL_DISTRO_NAME=fixture success windows-system
bash "$CLI" config set browser firefox-developer-edition
success firefox-developer-edition
bundle="$HOME/Applications/Firefox Developer Edition.app/Contents/MacOS"
mkdir -p "$bundle"
touch "$bundle/firefox"
chmod +x "$bundle/firefox"
OS_NAME=Darwin success mac-firefox
WSL_INTEROP=fixture success windows-firefox
WSL_DISTRO_NAME=fixture MODE=missing warning
contains 'plt config unset browser'
absent 'drush uli'
absent launch
git config --file "$PANTHEON_LOCAL_CONFIG" local.browser 'unknown command'
warning
absent 'drush uli'
absent launch
printf '[invalid\n' > "$PANTHEON_LOCAL_CONFIG"
warning
absent 'drush uli'
absent launch
rm "$PANTHEON_LOCAL_CONFIG"
provider=ddev
ORIGIN=https://example-site-feature.ddev.site:8443
success xdg-open
MODE=launch warning
MODE=drush warning
absent launch
for bad in https://example-site.ddev.site https://example-site-feature.example.org "$ORIGIN/path"; do
  ORIGIN="$bad" warning
  absent 'drush uli'
  absent launch
done
for bad in "http://${ORIGIN#https://}" "$ORIGIN.attacker.test" "$ORIGIN@other.test" \
           https://example-site.ddev.site "$ORIGIN/extra/path" $'noise\n'"$ORIGIN"; do
  RESULT="$bad/user/reset/1/123/fixtureOnly/login" warning
  contains 'Check the provider URL'
  absent launch
done
RESULT="$ORIGIN/user/reset/1/123/fixtureOnly/login?destination=https://other.test" warning
absent launch
echo 'open-login tests passed'
