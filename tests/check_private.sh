#!/bin/sh
# Fails if tracked files or commits contain keys, home folders, mail or public IP addresses.
# Extra words to look for (your name, host name ...) can go into .private-words, which is ignored by git.
cd "$(git rev-parse --show-toplevel)" || exit 2
bad=0
found() { [ -z "$2" ] || { echo "$1:"; echo "$2"; bad=1; }; }

found "WireGuard key" "$(git grep -nIE '(^|[^A-Za-z0-9+/])[A-Za-z0-9+/]{43}=' -- .)"
found "Home folder" "$(git grep -nIE '/home/[A-Za-z0-9_-]+' -- . ':!tests/check_private.sh')"
found "Mail address" "$(git grep -nIE '[A-Za-z0-9._+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}' -- .)"
# allowed: private ranges and the documentation ranges of RFC 5737
found "IP address" "$(git grep -nIoE '\b[0-9]{1,3}(\.[0-9]{1,3}){3}\b' -- . |
    grep -vE ':(10\.|127\.|0\.0\.0\.0|192\.168\.|192\.0\.2\.|198\.51\.100\.|203\.0\.113\.)')"
found "Commit address" "$(git log --format='%ae%n%ce' | sort -u |
    grep -vE '@users\.noreply\.github\.com$|^noreply@(github|anthropic)\.com$')"
if [ -f .private-words ]; then
    found "Private word" "$(git grep -niIF -f .private-words -- .)"
    found "Private word in commit" "$(git log --format='%h %an %s %b' | grep -iF -f .private-words)"
    git check-ignore -q .private-words || found "Not ignored" ".private-words"
fi
[ $bad -eq 0 ] && echo "No private data found."
exit $bad
