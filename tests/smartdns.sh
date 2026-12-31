#!/usr/bin/env bash
set -euo pipefail

root="$PWD/build/release-rules"
config="$RUNNER_TEMP/smartdns.conf"
log="$RUNNER_TEMP/smartdns.log"

start() {
  "$RUNNER_TEMP/smartdns" -f -x -p - -c "$config" > "$log" 2>&1 &
  pid=$!
  trap 'kill "$pid" 2>/dev/null || true; cat "$log"' EXIT
  sleep 1
  kill -0 "$pid"
}

stop() {
  kill "$pid"
  wait "$pid" || true
  trap - EXIT
  if grep -Ei 'process file .* failed|invalid domain|not readable|open file .* error|unsupported config|process config failed' "$log"; then
    exit 1
  fi
}

check() {
  local answer
  answer=$(dig @127.0.0.1 -p "$1" +short +time=2 +tries=2 "$2" A)
  echo "$2 => $answer (expected $3)"
  test "$answer" = "$3"
}

# Each service gets an isolated listener. SmartDNS supports up to 32 binds.
files=("$root"/*/ai/*.conf "$root"/*/media/*.conf)
for ((offset=0; offset<${#files[@]}; offset+=24)); do
  batch=("${files[@]:offset:24}")
  cat > "$config" <<EOF
server 127.0.0.1:16054
log-console yes
log-file $RUNNER_TEMP/daemon.log
cache-size 0
speed-check-mode none
EOF
  for i in "${!batch[@]}"; do
    cat >> "$config" <<EOF
bind 127.0.0.1:$((16100+i)) -group service$i
group-begin service$i
domain-set -name list$i -type list -file ${batch[i]}
address /domain-set:list$i/192.0.2.$((i+1))
group-end
EOF
  done
  start
  for i in "${!batch[@]}"; do
    read -r domain < "${batch[i]}"
    echo "${batch[i]#$root/}"
    check "$((16100+i))" "${domain#-.}" "192.0.2.$((i+1))"
  done
  stop
done

# Four local DNS upstreams with distinct answers exercise real nameserver rules.
for source in blackmatrix7 Loyalsoldier v2fly; do
  echo "Testing $source"
  cat > "$config" <<EOF
bind 127.0.0.1:16053
log-console yes
log-file $RUNNER_TEMP/daemon.log
cache-size 0
speed-check-mode none
dualstack-ip-selection no
server 127.0.0.1:16054
EOF
  port=16200
  for group in china global ai media; do
    port=$((port+1))
    cat >> "$config" <<EOF
bind 127.0.0.1:$port -group mock_$group
group-begin mock_$group -inherit none
address /com/192.0.2.$((port-16200))
address /net/192.0.2.$((port-16200))
group-end
server 127.0.0.1:$port -group ${group}_dns -exclude-default-group
domain-set -name $group -type list -file $root/$source/$group-list.conf
nameserver /domain-set:$group/${group}_dns
EOF
  done
  start
  check 16053 www.baidu.com 192.0.2.1
  check 16053 github.com 192.0.2.2
  check 16053 chatgpt.com 192.0.2.3
  check 16053 api.openai.com 192.0.2.3
  check 16053 openaicomproductionae4b.blob.core.windows.net 192.0.2.3
  check 16053 sub.openaicomproductionae4b.blob.core.windows.net 192.0.2.2
  check 16053 www.netflix.com 192.0.2.4
  check 16053 disneyplus.com 192.0.2.4
  stop
done

# Keep the example configuration intact except for machine-specific values.
mkdir -p "$RUNNER_TEMP"/{audit,cache,log}
for template in server client client-proxy; do
  echo "Testing docs/$template/smartdns.conf"
  sed -e 's/\[::\]:53/127.0.0.1:16053/' \
      -e "s|/etc/smartdns/rules|$root/v2fly|g" \
      -e "s|/etc/smartdns|$RUNNER_TEMP|g" \
      -e 's|^proxy-server .*|proxy-server socks5://127.0.0.1:16055 -name socks5|' \
      "docs/$template/smartdns.conf" > "$config"
  echo 'address /health.test/192.0.2.5' >> "$config"
  start
  check 16053 health.test 192.0.2.5
  stop
done
