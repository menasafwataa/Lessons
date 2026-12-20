#!/bin/bash
# يبني الفهرس، يعمل كوميت، يعمل rebase على origin/main (ويحل تعارض index.json بإعادة بنائه)،
# ويعمل push، ويتأكد إن الريموت = اللوكال. الاستخدام: tools/ship-prep2.sh "رسالة الكوميت"
set -u
cd /tmp/Lessons
MSG="${1:-content: prep2}"
TOK=/home/sandbox/.vault/github-token-invoice-paper-plane-912d16/password
node tools/build-index.mjs > /tmp/bi.log 2>&1 || { echo "BUILD INDEX FAILED"; tail -5 /tmp/bi.log; exit 1; }
git add -A
git -c user.name="Instinct" -c user.email="agent@instinct.local" commit -q -m "$MSG" 2>/dev/null || echo "(nothing new to commit)"
T="$(tr -d ' \t\r\n' < "$TOK")"
for attempt in 1 2 3; do
  git fetch -q origin main
  if ! git rebase -q origin/main >/tmp/rb.log 2>&1; then
    git checkout --ours content/index.json 2>/dev/null
    git add content/index.json 2>/dev/null
    GIT_EDITOR=true git rebase --continue >/tmp/rb2.log 2>&1 || { git rebase --abort 2>/dev/null; echo "REBASE FAILED"; tail -5 /tmp/rb2.log; exit 1; }
  fi
  node tools/build-index.mjs >/dev/null 2>&1
  git add -A
  git -c user.name="Instinct" -c user.email="agent@instinct.local" commit -q --amend --no-edit 2>/dev/null
  git push "https://x-access-token:$T@github.com/menasafwataa/Lessons.git" HEAD:main >/tmp/push.log 2>&1
  if [ "$(git ls-remote origin main 2>/dev/null | cut -f1)" = "$(git rev-parse HEAD)" ]; then
    echo "PUSHED $(git rev-parse --short HEAD)"
    tail -3 /tmp/bi.log
    exit 0
  fi
  echo "attempt $attempt: retry"
done
echo "PUSH FAILED"; sed 's/x-access-token:[^@]*@/x-access-token:***@/' /tmp/push.log | tail -5
exit 1
