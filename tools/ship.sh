#!/bin/bash
# نشر آمن: يبني الفهرس، يرفض يكمّل لو البناء فشل أو الفهرس مش JSON صالح،
# ولو فيه تعارض في content/index.json أثناء الـrebase يعيد بناءه من الشجرة (مش بياخد نسخة متعارضة).
# الاستخدام: tools/ship.sh "رسالة الكوميت"
set -u
cd /tmp/lessons || exit 1
MSG="${1:-content: update}"
TOK=/home/sandbox/.vault/github-token-invoice-paper-plane-912d16/password
[ -r "$TOK" ] || { echo "TOKEN MISSING: $TOK"; exit 1; }
T="$(tr -d ' \t\r\n' < "$TOK")"

build_index() {
  node tools/build-index.mjs > /tmp/bi.log 2>&1 || { echo "BUILD INDEX FAILED"; tail -5 /tmp/bi.log; return 1; }
  python3 -c "import json,sys;json.load(open('content/index.json'))" || { echo "INDEX NOT VALID JSON"; return 1; }
  if grep -q '<<<<<<<' content/index.json; then echo "INDEX HAS CONFLICT MARKERS"; return 1; fi
  return 0
}


# ── بوابات المحتوى (قبل أي commit أو push) ───────────────────────────────
changed_content() {
  { git diff --name-only origin/main...HEAD 2>/dev/null
    git diff --name-only
    git diff --cached --name-only
    git ls-files -o --exclude-standard
  } | sort -u | grep -E '^content/.*\.json$' || true
}

gate_content() {
  local files
  files="$(changed_content)"
  if [ -n "$files" ]; then
    # ١) توزيع الإجابات (تكدس فوق ٧٠٪) + ٢) تكرار نص الخيارات جوه السؤال
    if ! printf '%s\n' "$files" | python3 tools/check-changed-files.py; then
      echo "GATE FAILED: توزيع الإجابات/تكرار الخيارات — مفيش نشر"
      return 1
    fi
  fi
  # ٣) normalize-mcq --check (فحص المستودع كله)
  if ! python3 tools/normalize-mcq.py --check > /tmp/nm.log 2>&1; then
    if [ -n "$files" ] && grep -Fq -f <(printf '%s\n' "$files") /tmp/nm.log; then
      echo "GATE FAILED: normalize-mcq على ملفات اتغيّرت — مفيش نشر"
      tail -20 /tmp/nm.log
      return 1
    fi
    echo "تنبيه: normalize-mcq فيه مخالفات في ملفات مش من ضمن تغييراتي (مش هتوقف النشر):"
    grep -E '^  - ' /tmp/nm.log | head -5
  fi
  return 0
}

build_index || exit 1
gate_content || exit 1
if ! git diff --check; then echo "WHITESPACE/CONFLICT CHECK FAILED"; exit 1; fi
git add -A
git -c user.name="Instinct" -c user.email="agent@instinct.local" commit -q -m "$MSG" 2>/dev/null || echo "(nothing new to commit)"

for attempt in 1 2 3; do
  git fetch -q origin main
  if ! git rebase -q origin/main > /tmp/rb.log 2>&1; then
    # تعارض: لو كله في content/index.json نعيد بناءه من الشجرة؛ أي تعارض تاني = وقوف
    other="$(git status --porcelain | awk '/^(UU|AA|DU|UD|AU|UA)/ {print $2}' | grep -v '^content/index.json$' | head -5)"
    if [ -n "$other" ]; then
      echo "CONFLICT IN CONTENT FILES — STOPPING:"
      echo "$other"
      exit 2
    fi
    git checkout --theirs content/index.json 2>/dev/null || true
    build_index || { git rebase --abort; exit 1; }
    git add content/index.json
    GIT_EDITOR=true git -c user.name="Instinct" -c user.email="agent@instinct.local" rebase --continue > /tmp/rb2.log 2>&1 || { echo "REBASE CONTINUE FAILED"; git rebase --abort; exit 1; }
  fi
  build_index || exit 1
  gate_content || { git rebase --abort 2>/dev/null || true; exit 1; }
  git add -A
  git -c user.name="Instinct" -c user.email="agent@instinct.local" commit -q --amend --no-edit 2>/dev/null || true
  git push "https://x-access-token:$T@github.com/menasafwataa/Lessons.git" HEAD:main > /tmp/push.log 2>&1
  if [ "$(git ls-remote origin main 2>/dev/null | cut -f1)" = "$(git rev-parse HEAD)" ]; then
    echo "PUSHED $(git rev-parse --short HEAD)"
    exit 0
  fi
  echo "attempt $attempt: retry"
done
echo "PUSH FAILED"; sed 's/x-access-token:[^@]*@/x-access-token:***@/' /tmp/push.log | tail -5
exit 1
