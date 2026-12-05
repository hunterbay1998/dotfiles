#!/usr/bin/env sh
# Preview noctalia-greeter in a window inside the current Wayland session.
# Works on a throwaway copy of the real config, so /var/lib/noctalia-greeter is never modified.
# Login won't work (no greetd socket) — close the window to finish.
set -eu

state_dir="$(mktemp -d -t noctalia-greeter-test.XXXXXX)"
trap 'rm -rf "$state_dir"' EXIT

sudo cat /var/lib/noctalia-greeter/greeter.toml > "$state_dir/greeter.toml"
sudo cat /var/lib/noctalia-greeter/sync.toml > "$state_dir/sync.toml" 2>/dev/null || true

echo "Testing with copy in $state_dir — close the greeter window to exit."
env -u GREETD_SOCK \
  NOCTALIA_GREETER_STATE_DIR="$state_dir" \
  NOCTALIA_GREETER_LOG=stderr \
  WLR_LOG=error \
  noctalia-greeter-compositor 2>&1 |
  grep --line-buffered -E '^\[(INF|WRN|ERR)\] \[(greeter-config|greeter-prefs|main)\]|\[WRN\]|invalid|Configuration errors' |
  grep --line-buffered -v 'greetd'
