/* بيبني نسخة ملف واحد (HTML) فيها كل حاجة — تتفتح من الموبايل من غير سيرفر */
import fs from 'node:fs';
import path from 'node:path';

const root = new URL('..', import.meta.url).pathname;
const read = (p) => fs.readFileSync(path.join(root, p), 'utf8');
const b64 = (p, mime) => 'data:' + mime + ';base64,' + fs.readFileSync(path.join(root, p)).toString('base64');

const content = read('content/lessons-content.json').replace(/<\//g, '<\\/');

let html = read('index.html');

// الخطوط جوه الـCSS
let css = read('assets/css/app.css');
css = css.replace(/url\('\.\.\/fonts\/([^']+)'\)/g, (m, f) => 'url(' + b64('assets/fonts/' + f, 'font/woff2') + ')');
html = html.replace(/<link rel="stylesheet" href="assets\/css\/app\.css">/, '<style>\n' + css + '\n</style>');

// السكربتات
html = html.replace(/<script src="([^"]+)"><\/script>/g, (m, src) => {
  let js = read(src);
  const extra = src.endsWith('data.js') ? '<script>window.__CONTENT__ = ' + content + ';</script>' : '';
  return '<script>\n' + js + '\n</script>' + extra;
});

// المانيفست والأيقونات الخارجية مش محتاجين في النسخة دي
html = html.replace(/<link rel="manifest"[^>]*>\n?/, '');
html = html.replace(/<link rel="(icon|apple-touch-icon)"[^>]*>\n?/g, '');

fs.mkdirSync(path.join(root, 'dist'), { recursive: true });
fs.writeFileSync(path.join(root, 'dist/lessons-app.html'), html);
console.log('dist/lessons-app.html — ' + Math.round(fs.statSync(path.join(root, 'dist/lessons-app.html')).size / 1024) + ' كيلو');
