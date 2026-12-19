#!/usr/bin/env node
/* ============================================================
   أداة واحدة للفهرس: tools/build-index.mjs
   الملف ده بقى واجهة بسيطة عشان أي أمر قديم (node tools/regen-index.mjs)
   يشتغل بنفس السلوك — بيكتشف المواد الجديدة ويحسب الأرقام ويطبع العدد.
   ============================================================ */
import { spawnSync } from 'node:child_process';
const r = spawnSync(process.execPath, ['tools/build-index.mjs', ...process.argv.slice(2)], { stdio: 'inherit' });
process.exit(r.status ?? 1);
