#!/usr/bin/env bash
# Add a `Host demos` entry to ~/.ssh/config, unless there is one already, so that `ssh demos`
# reaches the UpCloud server named demos as root. Needs upctl (signed in) and jq.
set -euo pipefail

name=demos
key="$HOME/.ssh/upcloud_ed25519"
config="${SSH_CONFIG:-$HOME/.ssh/config}"  # SSH_CONFIG: another file, e.g. to try it out

if [ -f "$config" ] && grep -qE "^[[:space:]]*Host([[:space:]]+[^[:space:]]+)*[[:space:]]+$name([[:space:]]|\$)" "$config"; then
  echo "$config already has a Host $name entry; leaving it alone." >&2
  exit 0
fi

ip=$(upctl server show "$name" -o json |
  jq -r '[.ip_addresses[] | select(.access == "public" and .family == "IPv4")][0].address // empty')
if [ -z "$ip" ]; then
  echo "No public IPv4 address found for UpCloud server $name." >&2
  exit 1
fi

mkdir -p "$(dirname "$config")"
sep=""
[ -s "$config" ] && sep=$'\n'
{
  printf '%s' "$sep"
  cat <<EOF
Host $name
  HostName $ip
  User root
  IdentityFile $key
  IdentitiesOnly yes
  AddKeysToAgent yes
  UseKeychain yes
EOF
} >> "$config"
chmod 600 "$config"
echo "Added Host $name ($ip) to $config. Try: ssh $name"
