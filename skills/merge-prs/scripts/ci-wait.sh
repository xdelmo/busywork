#!/bin/sh
if [ $# -lt 1 ]; then
  echo "usage: ci-wait.sh <PR number> [--required] [-R owner/repo]" >&2
  exit 2
fi
pause=${CI_WAIT_PAUSE:-15}
tries=${CI_WAIT_TRIES:-120}
i=0
last=
while [ "$i" -lt "$tries" ]; do
  i=$((i + 1))
  out=$(gh pr checks "$@" 2>&1)
  code=$?
  rows=$(printf '%s\n' "$out" | awk -F '\t' 'NF > 1 { print $2 "\t" $1 }')
  if [ -z "$rows" ]; then
    [ "$out" = "$last" ] || printf '%s\n' "$out" >&2
    last=$out
  elif [ "$code" -ne 8 ]; then
    states=$(printf '%s\n' "$rows" | cut -f1)
    if printf '%s\n' "$states" | grep -qvxE 'pass|skipping'; then
      printf '%s\n' "$rows" "CI RED"
      exit 1
    fi
    if printf '%s\n' "$states" | grep -qx 'pass'; then
      printf '%s\n' "$rows" "CI GREEN"
      exit 0
    fi
  fi
  sleep "$pause"
done
echo "CI NOT FINISHED after $tries checks"
exit 8
