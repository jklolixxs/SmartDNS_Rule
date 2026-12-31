#!/usr/bin/env bash
set -euo pipefail

# Resolve locally to test addresses so no query depends on public DNS.
config="$RUNNER_TEMP/smartdns.conf"
cat > "$config" <<EOF
bind 127.0.0.1:16053
server 127.0.0.1:16054
log-console yes
log-file $RUNNER_TEMP/smartdns.log
cache-size 0
speed-check-mode none
address /blob.core.windows.net/192.0.2.1
EOF
for source in blackmatrix7 Loyalsoldier v2fly; do
  for group in ai media; do
    echo "domain-set -name $group -type list -file $PWD/build/release-rules/$source/$group-list.conf" >> "$config"
  done
done
cat >> "$config" <<EOF
address /domain-set:ai/192.0.2.10
address /domain-set:media/192.0.2.20
EOF

"$RUNNER_TEMP/smartdns" -f -x -p - -c "$config" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
check() {
  local answer
  answer=$(dig @127.0.0.1 -p 16053 +short +time=2 +tries=1 "$1" A)
  echo "$1 => $answer"
  test "$answer" = "$2"
}
check chatgpt.com 192.0.2.10
check api.openai.com 192.0.2.10
check openaiassets.blob.core.windows.net 192.0.2.10
check sub.openaiassets.blob.core.windows.net 192.0.2.1
check www.netflix.com 192.0.2.20
check disneyplus.com 192.0.2.20
