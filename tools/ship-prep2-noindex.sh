#!/bin/bash
# نشر بدون إعادة بناء content/index.json (وكيل الابتدائي هو اللي بيبنيه في الآخر).
# الاستخدام: tools/ship-prep2-noindex.sh "رسالة الكوميت"
set -u
cd /tmp/lessons || exit 1
MSG="${1:-content: update}"
TOK=/home/sandbox/.vault/github-token-invoice-paper-plane-912d16/password
[ -r "$TOK" ] || { echo "TOKEN MISSING: $TOK"; exit 1; }
T="$(tr -d ' \t\r\n' < "$TOK")"
git add -A
git -c user.name="Instinct" -c user.email="agent@instinct.local" commit -q -m "$MSG" 2>/dev/null || echo "(nothing new to commit)"
for attempt in 1 2 3; do
  if git pull --rebase --autostash -q origin main 2>/tmp/rb.log; then
    if grep -q '<<<<<<<' content/index.json 2>/dev/null; then
      echo "INDEX HAS CONFLICT MARKERS — restoring origin copy"
      git checkout origin/main -- content/index.json
      git add content/index.json
      git -c user.name="Instinct" -c user.email="agent@instinct.local" commit -q -m "index: restore origin copy" || true
    fi
    if git push -q "https://x-access-token:${T}@github.com/menasafwataa/Lessons.git" HEAD:main 2>/tmp/push.log; then
      echo "PUSHED $(git rev-parse --short HEAD)"
      exit 0
    fi
  fi
  sleep 2
done
echo "PUSH FAILED"; tail -5 /tmp/push.log
