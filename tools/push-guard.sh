#!/usr/bin/env bash
# بوابة الفاصل: بترفض الرفع قبل ٧:٣٠ من آخر رفع على origin/main.
# الاستخدام: tools/push-guard.sh [main]      (بترجع 0 لو الرفع حصل، 3 لو الفاصل لسه ما عدّاش)
set -u
BRANCH="${1:-main}"
MIN=450          # 7:30 بالثواني
last=$(git ls-remote --heads origin "$BRANCH" | awk '{print $1}')
if [ -z "$last" ]; then echo "مش قادر أقرا origin/$BRANCH"; exit 2; fi
last_ts=$(git log -1 --format=%ct "$last" 2>/dev/null || echo 0)
# وقت الرفع الفعلي بيتسجل في .git/last-push بعد كل رفع ناجح — أدق من وقت الكوميت
STAMP="$(git rev-parse --git-dir)/last-push"
if [ -f "$STAMP" ]; then
  pushed_ts=$(cat "$STAMP" 2>/dev/null || echo 0)
  [ "${pushed_ts:-0}" -gt "$last_ts" ] && last_ts=$pushed_ts
fi
now=$(date +%s)
elapsed=$((now - last_ts))
if [ "$last_ts" -eq 0 ]; then
  echo "الكوميت $last مش موجود محليًا — اعمل fetch الأول"; exit 2
fi
printf 'آخر رفع: %s (منذ %d:%02d) — المطلوب 7:30\n' "$(date -d @$last_ts '+%H:%M:%S')" $((elapsed/60)) $((elapsed%60))
if [ "$elapsed" -lt "$MIN" ]; then
  wait_s=$((MIN - elapsed))
  printf 'ممنوع الرفع دلوقتي — استنى %d:%02d (يعني بعد %s)\n' $((wait_s/60)) $((wait_s%60)) "$(date -d @$((last_ts+MIN)) '+%H:%M:%S')"
  exit 3
fi
git push origin "$BRANCH" || exit 1
date +%s > "$STAMP"
echo "اترفع $(date '+%H:%M:%S') — origin/$BRANCH = $(git rev-parse --short origin/$BRANCH)"
