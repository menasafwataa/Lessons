/* بيحدّث الاسم في المانيفست والـREADME من assets/js/brand.js — مكان الاسم الوحيد */
import fs from 'node:fs';

const root = new URL('..', import.meta.url).pathname;
const brandSrc = fs.readFileSync(root + 'assets/js/brand.js', 'utf8');
const name = (brandSrc.match(/name:\s*'([^']+)'/) || [])[1];
const short = (brandSrc.match(/short:\s*'([^']+)'/) || [])[1] || name;
const tagline = (brandSrc.match(/tagline:\s*'([^']+)'/) || [])[1] || '';
const description = (brandSrc.match(/description:\s*'([^']+)'/) || [])[1] || '';
if (!name) { console.error('مفيش name في brand.js'); process.exit(1); }

const manifestPath = root + 'manifest.webmanifest';
const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
manifest.name = name + ' — ' + tagline;
manifest.short_name = short;
manifest.description = description;
fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');

const readmePath = root + 'README.md';
let readme = fs.readFileSync(readmePath, 'utf8');
readme = readme.replace(/^# .*$/m, '# ' + name + ' — ' + tagline);
fs.writeFileSync(readmePath, readme);

console.log('الاسم بقى: ' + name + ' · تحت الأيقونة: ' + short);
