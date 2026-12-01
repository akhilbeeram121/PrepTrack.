#!/usr/bin/env bash
# Checks every external resource/practice link in the curriculum (excluding individual
# LeetCode problem pages) and prints anything that doesn't return HTTP 200.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/backend"
LIST="$(mktemp)"
.venv/bin/python -c "
from planner.data.curriculum import TOPICS, WEEKLY_MOCK_LINKS
urls = set()
for t in TOPICS:
    for i in t['resources'] + t['practice']:
        urls.add(i['url'])
    for task in t['tasks']:
        for l in task[4]:
            urls.add(l['url'])
for l in WEEKLY_MOCK_LINKS:
    urls.add(l['url'])
print('\n'.join(sorted(u for u in urls if '/problems/' not in u)))
" > "$LIST"
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
check() {
  local code
  code=$(curl -s -o /dev/null -L --max-time 20 -A "$UA" -w "%{http_code}" "$1")
  echo "$code $1"
}
export -f check
export UA
xargs -P 12 -n 1 bash -c 'check "$0"' < "$LIST" | sort
rm -f "$LIST"
