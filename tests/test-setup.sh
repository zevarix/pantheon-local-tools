#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT=$(unset CDPATH; cd -- "$(dirname -- "$0")/.." && pwd)
CLI=${CLI:-"$REPO_ROOT/bin/pantheon-local"}
TMP_ROOT=$(mktemp -d)
trap 'rm -rf "$TMP_ROOT"' EXIT HUP INT TERM
MOCK_BIN="$TMP_ROOT/bin"
MOCK_LOG="$TMP_ROOT/provider.log"
mkdir -p "$MOCK_BIN"

fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
assert_contains() { case "$1" in *"$2"*) ;; *) fail "expected output to contain [$2], got [$1]" ;; esac; }
assert_file_contains() { grep -F "$2" "$1" >/dev/null 2>&1 || fail "expected $1 to contain [$2]"; }
assert_file_not_contains() { if [ -f "$1" ] && grep -F "$2" "$1" >/dev/null 2>&1; then fail "expected $1 not to contain [$2]"; fi; }
assert_line() {
  local file=$1 number=$2 expected=$3 actual
  actual=$(sed -n "${number}p" "$file")
  [ "$actual" = "$expected" ] || fail "expected line $number [$expected], got [$actual]"
}
assert_config() {
  local file=$1 key=$2 expected=$3 actual
  actual=$(git config --file "$file" --get "$key" 2>/dev/null || true)
  [ "$actual" = "$expected" ] || fail "expected $key=$expected in $file, got [$actual]"
}
assert_config_missing() {
  local file=$1 key=$2
  if [ -f "$file" ] && git config --file "$file" --get "$key" >/dev/null 2>&1; then
    fail "expected $key to be absent from $file"
  fi
}

cat > "$MOCK_BIN/lando" <<'MOCK'
#!/usr/bin/env bash
set -euo pipefail
line='lando'
for arg in "$@"; do line="$line|$arg"; done
printf '%s\n' "$line" >> "${MOCK_LOG:?}"
if [ "$1" = config ]; then
  case "${MOCK_SOCKET:-unsupported}" in
    unsupported) echo '{"secret":"private-value"}' ;;
    *) printf '"%s"\n' "$MOCK_SOCKET" ;;
  esac
  exit 0
fi
if [ -n "${MOCK_FAIL_MATCH:-}" ]; then
  case "$line" in *"$MOCK_FAIL_MATCH"*) exit 9 ;; esac
fi
MOCK
chmod +x "$MOCK_BIN/lando"

cat > "$MOCK_BIN/ddev" <<'MOCK'
#!/usr/bin/env bash
set -euo pipefail
line='ddev'
for arg in "$@"; do line="$line|$arg"; done
printf '%s\n' "$line" >> "${MOCK_LOG:?}"
if [ -n "${MOCK_FAIL_MATCH:-}" ]; then
  case "$line" in *"$MOCK_FAIL_MATCH"*) exit 9 ;; esac
fi
MOCK
chmod +x "$MOCK_BIN/ddev"

export PATH="$MOCK_BIN:$PATH"
export MOCK_LOG

# Only failed macOS Lando starts may inspect Docker. Never use host tools.
cat > "$MOCK_BIN/uname" <<'MOCK'
#!/usr/bin/env bash
echo "${MOCK_OS:-Linux}"
MOCK
cat > "$MOCK_BIN/docker" <<'MOCK'
#!/usr/bin/env bash
echo "docker|$1" >> "$MOCK_LOG"
case "$1" in
  info) if [ "${MOCK_ENGINE:-up}" = slow ]; then exec sleep 15; fi; [ "${MOCK_ENGINE:-up}" = up ] ;;
  context) echo "${MOCK_ENDPOINT:-unsupported}" ;;
  *) exit 2 ;;
esac
MOCK
chmod +x "$MOCK_BIN/uname" "$MOCK_BIN/docker"
unset DOCKER_HOST DOCKER_CONTEXT MOCK_ENGINE MOCK_SOCKET MOCK_ENDPOINT
export MOCK_OS=Darwin

create_repo() {
  local path=$1 provider=$2 env=$3
  mkdir -p "$path"
  git -C "$path" init -q
  git -C "$path" config user.name 'Test User'
  git -C "$path" config user.email 'test@example.com'
  printf 'fixture\n' > "$path/README.md"
  printf '{"name":"example/site"}\n' > "$path/composer.json"

  case "$provider" in
    lando)
      printf 'name: example-site\nrecipe: pantheon\n' > "$path/.lando.yml"
      ;;
    ddev)
      mkdir -p "$path/.ddev/providers"
      printf 'name: example-site\ntype: drupal11\n' > "$path/.ddev/config.yaml"
      printf '# Pantheon provider fixture\n' > "$path/.ddev/providers/pantheon.yaml"
      ;;
    *) fail "unknown provider fixture: $provider" ;;
  esac

  git -C "$path" add .
  git -C "$path" commit -qm 'Create setup fixture'
  git -C "$path" branch -M misleading-branch

  mkdir -p "$path/.git/pantheon-local-tools"
  git config --file "$path/.git/pantheon-local-tools/state" pantheon.site example-site
  git config --file "$path/.git/pantheon-local-tools/state" pantheon.environment "$env"
  git config --file "$path/.git/pantheon-local-tools/state" local.provider "$provider"
}

state_path() {
  printf '%s/.git/pantheon-local-tools/state\n' "$1"
}

reset_log() {
  : > "$MOCK_LOG"
}

assert_contains "$(bash "$CLI" --help)" 'pantheon-local setup [--provider ddev|lando] [--database-source ENV] [--dry-run]'
setup_help=$(bash "$CLI" setup --help)
assert_contains "$setup_help" 'provider-owned composer install'
assert_contains "$setup_help" 'replaces local database data'
assert_contains "$setup_help" 'stops on the first failed step'
assert_contains "$setup_help" 'checkout-local PLT state'
assert_contains "$setup_help" 'Fix the reported failure and run pantheon-local setup again.'

# Dry-run validates and reports the exact managed environment without any mutation.
DRY="$TMP_ROOT/dry"
create_repo "$DRY" lando phase1
DRY_STATE=$(state_path "$DRY")
rm -f "$MOCK_LOG"
dry_output=$(cd "$DRY" && bash "$CLI" setup --dry-run)
assert_contains "$dry_output" 'Pantheon:    example-site.phase1'
assert_contains "$dry_output" 'pantheon-local pull phase1 --database-only --provider lando'
assert_contains "$dry_output" 'Dry-run only:'
database_dry_output=$(cd "$DRY" && bash "$CLI" setup --dry-run --database-source live)
assert_contains "$database_dry_output" 'pantheon-local pull live --database-only --provider lando'
assert_contains "$database_dry_output" 'replace local database from live'
[ ! -e "$MOCK_LOG" ] || fail 'dry-run executed a provider command'
assert_config_missing "$DRY_STATE" bootstrap.status
assert_config_missing "$DRY_STATE" workflow.setup.status
assert_config_missing "$DRY_STATE" data.database-source

# Lando happy path follows the required order and pulls the recorded environment, not the branch.
LANDO="$TMP_ROOT/lando"
create_repo "$LANDO" lando phase1
LANDO_STATE=$(state_path "$LANDO")
reset_log
lando_output=$(cd "$LANDO" && bash "$CLI" setup)
assert_line "$MOCK_LOG" 1 'lando|start'
assert_line "$MOCK_LOG" 2 'lando|composer|install'
assert_line "$MOCK_LOG" 3 'lando|pull|--code=none|--database=phase1|--files=none'
assert_line "$MOCK_LOG" 4 'lando|drush|updb|-y'
assert_line "$MOCK_LOG" 5 'lando|drush|cr'
assert_contains "$lando_output" 'Drupal bootstrap complete'
assert_contains "$lando_output" 'Environment: phase1'
assert_config "$LANDO_STATE" data.database-source phase1
assert_config_missing "$LANDO_STATE" data.files-source
assert_config "$LANDO_STATE" bootstrap.status complete
assert_config "$LANDO_STATE" bootstrap.step complete
assert_config "$LANDO_STATE" bootstrap.environment phase1
assert_config "$LANDO_STATE" bootstrap.provider lando
[ -n "$(git config --file "$LANDO_STATE" --get bootstrap.updated-at)" ] || fail 'bootstrap timestamp was not recorded'
assert_config "$LANDO_STATE" workflow.setup.schema 1
assert_config "$LANDO_STATE" workflow.setup.kind built-in
assert_config "$LANDO_STATE" workflow.setup.phase complete
assert_config "$LANDO_STATE" workflow.setup.status complete
assert_config "$LANDO_STATE" workflow.setup.step complete
assert_config "$LANDO_STATE" workflow.setup.safe-next-action none
[ -n "$(git config --file "$LANDO_STATE" --get workflow.setup.updated-at)" ] || fail 'workflow timestamp was not recorded'
status_output=$(cd "$LANDO" && bash "$CLI" status)
assert_contains "$status_output" 'Bootstrap status:  complete'
assert_contains "$status_output" 'Bootstrap step:    complete'

# Explicit database source changes only the local import. The checkout
# environment and bootstrap identity remain the original Pantheon Multidev.
LANDO_LIVE="$TMP_ROOT/lando-live"
create_repo "$LANDO_LIVE" lando phase2
LANDO_LIVE_STATE=$(state_path "$LANDO_LIVE")
reset_log
live_output=$(cd "$LANDO_LIVE" && bash "$CLI" setup --database-source live)
assert_line "$MOCK_LOG" 3 'lando|pull|--code=none|--database=live|--files=none'
assert_contains "$live_output" 'Database:    refreshed from live'
assert_config "$LANDO_LIVE_STATE" pantheon.environment phase2
assert_config "$LANDO_LIVE_STATE" bootstrap.environment phase2
assert_config "$LANDO_LIVE_STATE" data.database-source live
assert_config_missing "$LANDO_LIVE_STATE" data.files-source

# Invalid/duplicate source selections are refused before any provider step.
reset_log
if (cd "$DRY" && bash "$CLI" setup --database-source '' >/dev/null 2>&1); then
  fail 'setup accepted empty database source'
fi
if (cd "$DRY" && bash "$CLI" setup --database-source ../../live >/dev/null 2>&1); then
  fail 'setup accepted an unsafe database source'
fi
if (cd "$DRY" && bash "$CLI" setup --database-source live --database-source test >/dev/null 2>&1); then
  fail 'setup accepted duplicate database sources'
fi
[ ! -s "$MOCK_LOG" ] || fail 'invalid source invoked provider'

# DDEV uses DDEV-owned Composer/Drush and the existing Pantheon database-only pull contract.
DDEV="$TMP_ROOT/ddev"
create_repo "$DDEV" ddev feature1
DDEV_STATE=$(state_path "$DDEV")
reset_log
(cd "$DDEV" && bash "$CLI" setup >/dev/null)
assert_line "$MOCK_LOG" 1 'ddev|start'
assert_line "$MOCK_LOG" 2 'ddev|composer|install'
assert_line "$MOCK_LOG" 3 'ddev|pull|pantheon|--environment=DDEV_PANTHEON_SITE=example-site,DDEV_PANTHEON_ENVIRONMENT=feature1|--skip-files|-y'
assert_line "$MOCK_LOG" 4 'ddev|drush|updb|-y'
assert_line "$MOCK_LOG" 5 'ddev|drush|cr'
assert_config "$DDEV_STATE" data.database-source feature1
assert_config_missing "$DDEV_STATE" data.files-source
assert_config "$DDEV_STATE" bootstrap.status complete

# Known preflight failures happen before the provider starts.
UNMANAGED="$TMP_ROOT/unmanaged"
create_repo "$UNMANAGED" lando feature2
rm -rf "$UNMANAGED/.git/pantheon-local-tools"
reset_log
if (cd "$UNMANAGED" && bash "$CLI" setup >/dev/null 2>&1); then
  fail 'setup accepted a checkout without recorded Pantheon environment state'
fi
[ ! -s "$MOCK_LOG" ] || fail 'unmanaged checkout failure started the provider'

DDEV_MISSING="$TMP_ROOT/ddev-missing"
create_repo "$DDEV_MISSING" ddev feature3
rm "$DDEV_MISSING/.ddev/providers/pantheon.yaml"
reset_log
if (cd "$DDEV_MISSING" && bash "$CLI" setup >/dev/null 2>&1); then
  fail 'setup accepted DDEV without the Pantheon provider integration'
fi
[ ! -s "$MOCK_LOG" ] || fail 'missing DDEV Pantheon integration started the provider'

COMPOSER_MISSING="$TMP_ROOT/composer-missing"
create_repo "$COMPOSER_MISSING" lando feature4
rm "$COMPOSER_MISSING/composer.json"
reset_log
if (cd "$COMPOSER_MISSING" && bash "$CLI" setup >/dev/null 2>&1); then
  fail 'setup accepted a checkout without composer.json'
fi
[ ! -s "$MOCK_LOG" ] || fail 'missing composer.json started the provider'

# Every mutating failure records the exact failed step and prevents later steps.
START_FAIL="$TMP_ROOT/start-fail"
create_repo "$START_FAIL" lando fail1
START_STATE=$(state_path "$START_FAIL")
reset_log
export MOCK_FAIL_MATCH='lando|start'
if (cd "$START_FAIL" && bash "$CLI" setup >/dev/null 2>&1); then fail 'provider start failure unexpectedly succeeded'; fi
unset MOCK_FAIL_MATCH
assert_line "$MOCK_LOG" 1 'lando|start'
assert_file_not_contains "$MOCK_LOG" 'lando|composer|install'
assert_config "$START_STATE" bootstrap.status failed
assert_config "$START_STATE" bootstrap.step provider-start
assert_config "$START_STATE" workflow.setup.kind built-in
assert_config "$START_STATE" workflow.setup.phase apply
assert_config "$START_STATE" workflow.setup.status failed
assert_config "$START_STATE" workflow.setup.step provider-start
assert_config "$START_STATE" workflow.setup.safe-next-action 'rerun pantheon-local setup after resolving the reported failure'
assert_config_missing "$START_STATE" data.database-source

# A socket file is enough for path inspection. No Docker daemon is started.
(cd "$TMP_ROOT" && python3 -I -c 'import socket; socket.socket(socket.AF_UNIX).bind("user.sock")')
export MOCK_ENDPOINT="unix://$TMP_ROOT/user.sock" MOCK_FAIL_MATCH='lando|start'
export MOCK_SOCKET="$TMP_ROOT/missing.sock"
failed_start() {
  reset_log
  if report=$(cd "$START_FAIL" && bash "$CLI" setup 2>&1); then fail 'expected failed start'; fi
  assert_contains "$report" 'setup stopped at provider-start'
  assert_config "$START_STATE" bootstrap.status failed
  assert_config "$START_STATE" bootstrap.step provider-start
  assert_file_not_contains "$MOCK_LOG" 'lando|composer'
}
failed_start
assert_contains "$report" 'Docker CLI can reach the engine'
assert_contains "$report" 'missing socket'
assert_contains "$report" 'https://docs.lando.dev/'
assert_file_contains "$MOCK_LOG" 'lando|config|--path|engineConfig.socketPath|--format|json'
MOCK_SOCKET="$TMP_ROOT/user.sock" failed_start
case "$report" in *'missing socket'*) fail 'matching socket flagged' ;; esac
MOCK_ENGINE=down failed_start
assert_contains "$report" 'Docker CLI cannot reach the engine'
assert_file_not_contains "$MOCK_LOG" 'lando|config'
MOCK_SOCKET=unsupported failed_start
case "$report" in *'missing socket'*|*'private-value'*) fail 'unsupported config leaked or misdiagnosed' ;; esac
MOCK_ENDPOINT=ssh://example.invalid failed_start
assert_file_not_contains "$MOCK_LOG" 'lando|config'
MOCK_SOCKET="$TMP_ROOT/provider.log" failed_start
assert_contains "$report" 'not a socket'
DOCKER_HOST="$MOCK_ENDPOINT" failed_start
assert_file_not_contains "$MOCK_LOG" 'docker|context'
assert_contains "$report" 'missing socket'
started=$SECONDS
MOCK_ENGINE=slow failed_start
[ "$((SECONDS - started))" -lt 12 ] || fail 'Docker inspection exceeded deadline'
assert_file_not_contains "$MOCK_LOG" 'docker|context'
reset_log
if (cd "$DDEV" && MOCK_FAIL_MATCH='ddev|start' bash "$CLI" setup >/dev/null 2>&1); then
  fail 'DDEV start failure unexpectedly succeeded'
fi
assert_file_not_contains "$MOCK_LOG" 'docker|'
MOCK_OS=Linux failed_start
assert_file_not_contains "$MOCK_LOG" 'docker|'
unset MOCK_FAIL_MATCH MOCK_SOCKET MOCK_ENDPOINT MOCK_OS
reset_log
(cd "$START_FAIL" && bash "$CLI" setup >/dev/null)
assert_config "$START_STATE" bootstrap.status complete
assert_file_not_contains "$MOCK_LOG" 'docker|'


COMPOSER_FAIL="$TMP_ROOT/composer-fail"
create_repo "$COMPOSER_FAIL" lando fail2
COMPOSER_STATE=$(state_path "$COMPOSER_FAIL")
reset_log
export MOCK_FAIL_MATCH='lando|composer|install'
if (cd "$COMPOSER_FAIL" && bash "$CLI" setup >/dev/null 2>&1); then fail 'Composer failure unexpectedly succeeded'; fi
unset MOCK_FAIL_MATCH
assert_file_contains "$MOCK_LOG" 'lando|start'
assert_file_contains "$MOCK_LOG" 'lando|composer|install'
assert_file_not_contains "$MOCK_LOG" 'lando|pull|'
assert_file_not_contains "$MOCK_LOG" 'lando|drush|updb|-y'
assert_config "$COMPOSER_STATE" bootstrap.status failed
assert_config "$COMPOSER_STATE" bootstrap.step composer-install
assert_config_missing "$COMPOSER_STATE" data.database-source

PULL_FAIL="$TMP_ROOT/pull-fail"
create_repo "$PULL_FAIL" lando fail3
PULL_STATE=$(state_path "$PULL_FAIL")
reset_log
export MOCK_FAIL_MATCH='lando|pull|'
if (cd "$PULL_FAIL" && bash "$CLI" setup >/dev/null 2>&1); then fail 'database pull failure unexpectedly succeeded'; fi
unset MOCK_FAIL_MATCH
assert_file_contains "$MOCK_LOG" 'lando|pull|--code=none|--database=fail3|--files=none'
assert_file_not_contains "$MOCK_LOG" 'lando|drush|updb|-y'
assert_file_not_contains "$MOCK_LOG" 'lando|drush|cr'
assert_config "$PULL_STATE" bootstrap.status failed
assert_config "$PULL_STATE" bootstrap.step database-pull
assert_config_missing "$PULL_STATE" data.database-source

UPDB_FAIL="$TMP_ROOT/updb-fail"
create_repo "$UPDB_FAIL" lando fail4
UPDB_STATE=$(state_path "$UPDB_FAIL")
reset_log
export MOCK_FAIL_MATCH='lando|drush|updb|-y'
if (cd "$UPDB_FAIL" && bash "$CLI" setup >/dev/null 2>&1); then fail 'updb failure unexpectedly succeeded'; fi
unset MOCK_FAIL_MATCH
assert_file_contains "$MOCK_LOG" 'lando|drush|updb|-y'
assert_file_not_contains "$MOCK_LOG" 'lando|drush|cr'
assert_config "$UPDB_STATE" data.database-source fail4
assert_config "$UPDB_STATE" bootstrap.status failed
assert_config "$UPDB_STATE" bootstrap.step drush-updb

CR_FAIL="$TMP_ROOT/cr-fail"
create_repo "$CR_FAIL" lando fail5
CR_STATE=$(state_path "$CR_FAIL")
reset_log
export MOCK_FAIL_MATCH='lando|drush|cr'
if (cd "$CR_FAIL" && bash "$CLI" setup >/dev/null 2>&1); then fail 'cache rebuild failure unexpectedly succeeded'; fi
unset MOCK_FAIL_MATCH
assert_file_contains "$MOCK_LOG" 'lando|drush|updb|-y'
assert_file_contains "$MOCK_LOG" 'lando|drush|cr'
assert_config "$CR_STATE" data.database-source fail5
assert_config "$CR_STATE" bootstrap.status failed
assert_config "$CR_STATE" bootstrap.step drush-cr

printf 'setup tests passed\n'
