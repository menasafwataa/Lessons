#!/bin/bash
# نشر ببوابات صريحة: لو أي بوابة فشلت، مفيش كوميت ومفيش بوش.
# الاستخدام: tools/ship-gated.sh "رسالة الكوميت"
set -u
cd /tmp/lessons || exit 1
MSG="${1:-content: update}"

if git status --porcelain | grep -q 'content/index.json'; then
  echo "FAIL: content/index.json متغير — مش هينشر (وكيل الابتدائي هو اللي بيبنيه)"
  exit 1
fi

if ! python3 tools/check-lesson-gates.py --changed; then
  echo "FAIL: بوابات الدرس فشلت — مفيش نشر"
  exit 1
fi

bash tools/ship-prep2-noindex.sh "$MSG" || { echo "FAIL: النشر فشل"; exit 1; }
