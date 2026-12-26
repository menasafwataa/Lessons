/* ============================================================
   برنامج الدروس — النواة: تنقل، شاشات، أدوات مشتركة
   ============================================================ */
(function () {
  'use strict';

  const DR = window.DR = {
    C: window.CURRICULUM,
    S: window.Store,
    QE: window.QuizEngine,
    screens: {},
    after: {},
    actions: {},
    tabbed: { home: 1, progress: 1, review: 1, settings: 1 }
  };

  const app = document.getElementById('app');
  const toastEl = document.getElementById('toast');

  /* ---------------- أدوات ---------------- */
  DR.esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };

  /* ---------------- اتجاه الرياضة داخل نص عربي ----------------
     التعبير الرياضي جوه فقرة RTL بيتقلب ترتيبه (2 + (p²−3) ÷ 9 بتظهر 9 + (p²−3) ÷ 2).
     الحل: نلف التعبير نفسه في <bdi dir="ltr">، من غير أي محارف عزل في المحتوى،
     ومن غير ما نلمس اتجاه الفقرة العربية. */
  const M_DIGIT = '0-9\u0660-\u0669\u06F0-\u06F9';
  const M_OPCH = '\\+\\-\u2212\u00D7\u00F7\\/=\\^\u2260\u2264\u2265<>';
  // كلمة رياضية: تبدأ (اختياريًا بقوس) بحرف أو رقم، وكل حروفها من محارف الرياضة
  const M_WORD = new RegExp('^[\\u0028\\u005B]?[0-9A-Za-z\\u0621-\\u064A' + M_DIGIT + ']' +
    '[0-9A-Za-z\\u0621-\\u064A' + M_DIGIT + '.,\u066B\u066C\\+\\-\u2212\u00D7\u00F7\\/=\\^' +
    '\u00B2\u00B3\u2070-\u207F\u2080-\u2089\\u0028\\u0029\\u005B\\u005D\\u007B\\u007D\u221A\u03C0%\u007C<>' +
    '\u2260\u2264\u2265]*$');
  const M_OPONLY = new RegExp('^[' + M_OPCH + ']+$');
  const M_HASOP = new RegExp('[' + M_OPCH + ']');
  const M_NUMSTART = new RegExp('^[\\u0028\\u005B]?[' + M_DIGIT + ']');
  const M_PURE = new RegExp('^[' + M_DIGIT + '.,\u066B\u066C]+$');

  /* يقسّم النص لمقاطع [{t:'txt'|'math', v}] — التعبير الرياضي بس، مش الجملة.
     «2 + (p²−3) ÷ 9» تطلع تعبير واحد؛ «٤ على ٢» تفضل جملة عربية عادية. */
  DR.splitMath = function (text) {
    const src = String(text == null ? '' : text);
    const words = src.split(/(\s+)/).filter(function (w) { return w !== ''; });
    function nextWord(i) {
      for (let j = i + 1; j < words.length; j++) { if (!/^\s+$/.test(words[j])) return words[j]; }
      return '';
    }
    // كلمة رياضية = فيها رقم أو عامل (كلمة عربية عادية زي «من» مش رياضة)
    function mathish(w) { return M_WORD.test(w) && (M_HASOP.test(w) || new RegExp('[' + M_DIGIT + ']').test(w)); }
    // متغيّر لاتيني قصير (y, x, z, dy, dx) — يبدأ تعبير لو بعده عامل
    function latinVar(w) { return /^[A-Za-z][A-Za-z0-9\u00B2\u00B3]{0,2}$/.test(w); }
    // كلمة لاتينية بحتة (c, dx, dy) بيكمّل التعبير من غير ما يجرّ وراه كلام عربي
    function latinOnly(w) { return /^[A-Za-z][A-Za-z.]*$/.test(w); }
    const out = [];
    let buf = '', gap = '';
    function flush() {
      if (buf) { out.push({ t: 'math', v: buf }); buf = ''; }
      if (gap) { out.push({ t: 'txt', v: gap }); gap = ''; }
    }
    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      if (/^\s+$/.test(w)) { if (buf) gap += w; else out.push({ t: 'txt', v: w }); continue; }
      const nxt = nextWord(i);
      const isMath = mathish(w);
      const isNum = M_NUMSTART.test(w) && M_WORD.test(w);
      const isOp = M_OPONLY.test(w);
      if (!buf) {
        // تعبير: بيبدأ برقم، أو بمتغيّر لاتيني وبعده عامل (= ÷ × ^ +)، أو فيه عامل ورقم
        const starts = (isNum && (M_HASOP.test(w) || M_OPONLY.test(nxt) || mathish(nxt) || (M_NUMSTART.test(nxt) && M_WORD.test(nxt))))
          || (latinVar(w) && M_OPONLY.test(nxt));
        if (starts) { buf = w; gap = ''; } else out.push({ t: 'txt', v: w });
      } else if (isOp && (mathish(nxt) || latinOnly(nxt) || latinVar(nxt) || (M_NUMSTART.test(nxt) && M_WORD.test(nxt)))) {
        buf += gap + w; gap = '';
      } else if (isMath || latinOnly(w) || latinVar(w) || (isNum && M_WORD.test(w))) {
        buf += gap + w; gap = '';
      } else {
        flush(); out.push({ t: 'txt', v: w });
      }
    }
    flush();
    return out;
  };

  // نص عادي: يهرّب ثم يلف التعبير في <bdi dir="ltr">
  DR.mathHtml = function (text) {
    return DR.splitMath(text).map(function (p) {
      return p.t === 'math'
        ? '<bdi dir="ltr" class="m">' + DR.esc(p.v) + '</bdi>'
        : DR.esc(p.v);
    }).join('');
  };

  // نص مختلط (عربي + رياضة): العربي يتعزل RTL والتعبير يتعزل LTR
  const AR_RUN = /[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF][\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF\s\u060C\u061B\u061F\u00AB\u00BB\u2026\u0660-\u0669.,!?():;'"\/\-\u2013\u2014]*[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]|[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]/g;
  DR.bidiHtml = function (text) {
    return DR.splitMath(text).map(function (p) {
      if (p.t === 'math') return '<bdi dir="ltr" class="m">' + DR.esc(p.v) + '</bdi>';
      return DR.esc(p.v).replace(AR_RUN, function (m) { return '<bdi dir="rtl">' + m + '</bdi>'; });
    }).join('');
  };

  DR.toast = function (msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.hidden = false;
    toastEl.classList.add('show');
    clearTimeout(DR._toastT);
    DR._toastT = setTimeout(function () {
      toastEl.classList.remove('show');
      setTimeout(function () { toastEl.hidden = true; }, 250);
    }, 2600);
  };

  DR.ago = function (ts) {
    if (!ts) return 'لا يوجد نشاط بعد';
    const diff = Date.now() - ts;
    const m = Math.round(diff / 60000);
    if (m < 1) return 'الآن';
    if (m < 60) return 'من ' + m + ' دقيقة';
    const h = Math.round(m / 60);
    if (h < 24) return 'من ' + h + ' ساعة';
    const d = Math.round(h / 24);
    if (d === 1) return 'امبارح';
    if (d < 30) return 'من ' + DR.plural(d,'يوم واحد','يومين','أيام','يومًا');
    return 'من ' + Math.round(d / 30) + ' شهر';
  };

  DR.until = function (ts) {
    const diff = ts - Date.now();
    if (diff <= 0) return 'دلوقتي';
    const m = Math.round(diff / 60000);
    if (m < 60) return 'بعد ' + m + ' دقيقة';
    const h = Math.round(m / 60);
    if (h < 24) return 'بعد ' + h + ' ساعة';
    return 'بعد ' + DR.plural(Math.round(h / 24),'يوم واحد','يومين','أيام','يومًا');
  };

  DR.hello = function () {
    const h = new Date().getHours();
    if (h < 12) return 'صباح الخير';
    if (h < 18) return 'مساء الخير';
    return 'مساء الخير';
  };

  /* ---------------- أيقونات ---------------- */
  const ICONS = {
    back: '<path d="M9 6l6 6-6 6"/>',
    home: '<path d="M3 10.5L12 3l9 7.5"/><path d="M5.5 9.5V21h13V9.5"/>',
    chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    review: '<path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v5h5"/>',
    gear: '<circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-2.9 1.2V21a2 2 0 1 1-4 0v-.1A1.7 1.7 0 0 0 7 19.4l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1A1.7 1.7 0 0 0 3 13.7H3a2 2 0 1 1 0-4h.1A1.7 1.7 0 0 0 4.6 7l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1A1.7 1.7 0 0 0 10 3.1V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 2.9 1.2l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1A1.7 1.7 0 0 0 20.9 10H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
    lock: '<rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V7a4 4 0 0 1 8 0v3.5"/>',
    check: '<path d="M4 12.5l5 5L20 6.5"/>',
    play: '<path d="M7 4.5v15l13-7.5z"/>',
    download: '<path d="M12 3v12"/><path d="M7 11l5 5 5-5"/><path d="M4 20h16"/>',
    trash: '<path d="M4 7h16"/><path d="M9 7V4.5h6V7"/><path d="M6 7l1 13h10l1-13"/>',
    book: '<path d="M4 4.5h6a2.5 2.5 0 0 1 2 1 2.5 2.5 0 0 1 2-1h6v13h-6a2.5 2.5 0 0 0-2 1 2.5 2.5 0 0 0-2-1H4z"/>',
    star: '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1.1 5.8L12 16.9 6.7 19.6l1.1-5.8L3.5 9.7l5.9-.8z"/>',
    x: '<path d="M6 6l12 12M18 6L6 18"/>',
    users: '<circle cx="9" cy="8" r="3.4"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16.5 5.2a3.4 3.4 0 0 1 0 6.6"/><path d="M18 20a6 6 0 0 0-2-4.5"/>',
    parent: '<circle cx="12" cy="7" r="3.4"/><path d="M5 21a7 7 0 0 1 14 0"/>',
    flame: '<path d="M12 3s5 4.5 5 9a5 5 0 0 1-10 0c0-1.6.7-3 1.6-4.2C9.6 9.4 12 8 12 3z"/>',
    zoom: '<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.3-4.3"/><path d="M11 8.4v5.2M8.4 11h5.2"/>',
    wifi: '<path d="M3 9a15 15 0 0 1 18 0"/><path d="M6.5 12.5a10 10 0 0 1 11 0"/><path d="M10 16a5 5 0 0 1 4 0"/><circle cx="12" cy="19.5" r="1"/>'
  };

  DR.icon = function (name, cls) {
    return '<svg class="ic ' + (cls || '') + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      (ICONS[name] || '') + '</svg>';
  };

  DR.ring = function (pct, size, opts) {
    size = size || 88;
    const r = (size / 2) - 7;
    const c = 2 * Math.PI * r;
    const off = c * (1 - Math.max(0, Math.min(100, pct)) / 100);
    const cls = (opts && opts.cls) || '';
    return '<div class="ring ' + cls + '" style="width:' + size + 'px;height:' + size + 'px">' +
      '<svg viewBox="0 0 ' + size + ' ' + size + '">' +
      '<circle class="ring-bg" cx="' + size / 2 + '" cy="' + size / 2 + '" r="' + r + '"/>' +
      '<circle class="ring-fg" cx="' + size / 2 + '" cy="' + size / 2 + '" r="' + r + '" ' +
      'stroke-dasharray="' + c.toFixed(1) + '" stroke-dashoffset="' + off.toFixed(1) + '" ' +
      'transform="rotate(-90 ' + size / 2 + ' ' + size / 2 + ')"/>' +
      '</svg>' +
      '<div class="ring-txt" dir="ltr"><b>' + pct + '<span>%</span></b></div>' +
      '</div>';
  };

  DR.dots = function (lessonId, total, max) {
    const S = DR.S;
    total = total || 5;
    // max = أقصى عدد نقط يترسم (الباقي يتحسب في «+N») — عشان صف الأرقام ما يمدّش الصفحة
    const shown = (max && total > max) ? Math.max(1, max - 1) : total;
    let out = '<div class="dots">';
    for (let i = 1; i <= shown; i++) {
      const lv = S.level(lessonId, i);
      const cls = lv.passed ? 'on' : (S.isLevelUnlocked(lessonId, i) ? 'open' : '');
      out += '<span class="dot ' + cls + '" title="المستوى ' + i + '">' + (lv.passed ? '✓' : i) + '</span>';
    }
    if (shown < total) {
      out += '<span class="dot more" title="' + total + ' مستوى">+' + (total - shown) + '</span>';
    }
    return out + '</div>';
  };

  /* ---------------- مطابقة السؤال مع أقسام الشرح ----------------
     بندوّر على القسم اللي بيشرح السؤال: كلمة من عنوان القسم موجودة في السؤال،
     وتطابق واضح مع قسم واحد. لو الثقة مش عالية، بنرجّع null (يفتح الشرح من أوله).
  */
  const STOP_WORDS = {};
  ('من في على عن الى إلى ال هو هي ما لا مع كل ده دي التي الذي ان أن إن او أو ثم قد كان كانت بين عند لكن حتى اي أي ايه إيه ليه كيف كم اين أين متى هل ولا و ب ل ف اللي عشان زي بس مش هذا هذه ذلك تلك عندما حيث كما بعد قبل فوق تحت امام أمام خلف ' +
   'the and for with that this from are was were what which how why when where who you your its does did has have can will would should about into they them their there here not but all any some one two three more most than then also only very much many each other such same own too out up down off over under again').split(' ').forEach(function (w) { STOP_WORDS[w] = 1; });

  function arNorm(str) {
    return String(str == null ? '' : str)
      .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
      .replace(/[\u0623\u0625\u0622\u0627]/g, '\u0627')
      .replace(/\u0649/g, '\u064A')
      .replace(/\u0629/g, '\u0647')
      .replace(/[^\u0621-\u064Aa-zA-Z0-9\s]/g, ' ')
      .toLowerCase();
  }

  // كلمات إنجليزية شائعة في المنهج → مرادفها العربي، عشان المواد الإنجليزية تتطابق
  // مع عناوين الشرح العربي من غير ما نوسّع العتبة (المرادف لازم يطابق حرفيًا).
  const EN_AR = {
    sum: 'جمع', addition: 'جمع', add: 'جمع', subtract: 'طرح', subtraction: 'طرح',
    multiply: 'ضرب', multiplication: 'ضرب', divide: 'قسمة', division: 'قسمة',
    product: 'حاصل', quotient: 'خارج', remainder: 'باقي', perimeter: 'محيط', area: 'مساحة',
    rectangle: 'مستطيل', square: 'مربع', triangle: 'مثلث', circle: 'دايرة', angle: 'زاوية',
    length: 'طول', width: 'عرض', height: 'ارتفاع', number: 'عدد', numbers: 'اعداد',
    digit: 'رقم', digits: 'ارقام', value: 'قيمه', place: 'خانه', millions: 'ملايين',
    thousands: 'الاف', hundred: 'مئات', fraction: 'كسر', decimal: 'عشري', equation: 'معادله',
    property: 'خاصيه', identity: 'محايد', zero: 'صفر', pattern: 'نمط', sequence: 'متتابعه',
    order: 'ترتيب', greater: 'اكبر', less: 'اصغر', equal: 'يساوي', estimate: 'تقدير',
    round: 'تقريب', rounding: 'تقريب', data: 'بيانات', graph: 'رسم', table: 'جدول',
    time: 'وقت', hour: 'ساعه', minute: 'دقيقه', money: 'فلوس', measure: 'قياس', units: 'وحدات',
    weight: 'وزن', mass: 'كتله', volume: 'حجم', temperature: 'حراره', thermometer: 'ترمومتر',
    light: 'ضوء', sound: 'صوت', heat: 'حراره', energy: 'طاقه', force: 'قوه', motion: 'حركه',
    plant: 'نبات', plants: 'نباتات', animal: 'حيوان', animals: 'حيوانات', living: 'حي',
    organisms: 'كائنات', habitat: 'بيئه', desert: 'صحرا', river: 'نهر', water: 'مياه',
    soil: 'تربه', air: 'هوا', senses: 'حواس', sense: 'حاسه', sight: 'نظر', hearing: 'سمع',
    smell: 'شم', taste: 'تذوق', touch: 'لمس', body: 'جسم', food: 'غذاء', grow: 'نمو',
    growth: 'نمو', life: 'حياه', cycle: 'دوره', egg: 'بيضه', eggs: 'بيض', larva: 'يرقه',
    butterfly: 'فراشه', frog: 'ضفدع', root: 'جذر', roots: 'جذور', stem: 'ساق', leaf: 'ورقه',
    leaves: 'ورق', flower: 'زهره', seed: 'بذره', seeds: 'بذور', mirror: 'مرايا', shadow: 'ظل',
    sun: 'شمس', moon: 'قمر', stars: 'نجوم', magnet: 'مغناطيس', electricity: 'كهربا',
    battery: 'بطاريه', circuit: 'دايره', computer: 'كمبيوتر', safety: 'امان', healthy: 'صحه',
    exercise: 'رياضه', family: 'اسره', friend: 'صديق', friends: 'اصدقاء', school: 'مدرسه',
    teacher: 'مدرس', diary: 'مذكرات', story: 'قصه', sentence: 'جمله', word: 'كلمه',
    words: 'كلمات', letter: 'حرف', write: 'كتابه', read: 'قراءه', listen: 'استماع',
    speak: 'تحدث', question: 'سؤال', answer: 'اجابه', true: 'صح', false: 'غلط',
    paragraph: 'فقره', text: 'نص', character: 'شخصيه', hero: 'بطل', map: 'خريطه',
    direction: 'اتجاه', directions: 'اتجاهات', north: 'شمال', south: 'جنوب', east: 'شرق',
    west: 'غرب', weather: 'طقس', season: 'فصل', seasons: 'فصول', rain: 'مطر', wind: 'رياح',
    delta: 'دلتا', valley: 'وادي', mountain: 'جبل', sea: 'بحر', lake: 'بحيره', city: 'مدينه',
    village: 'قريه', street: 'شارع', house: 'بيت', home: 'بيت', work: 'عمل', job: 'وظيفه',
    doctor: 'طبيب', farmer: 'فلاح', engineer: 'مهندس', buy: 'شراء', sell: 'بيع',
    price: 'سعر', cheap: 'رخيص', expensive: 'غالي', heavy: 'ثقيل', fast: 'سريع', slow: 'بطيء',
    hot: 'ساخن', cold: 'بارد', big: 'كبير', small: 'صغير', long: 'طويل', short: 'قصير',
    many: 'كثير', few: 'قليل', first: 'اول', last: 'اخير', next: 'التالي', before: 'قبل',
    after: 'بعد', inside: 'داخل', outside: 'خارج'
  };
  const EN_SUFFIX = ['ing', 'ed', 'es', 's'];

  function arTokens(str, bridge) {
    const out = [];
    arNorm(str).split(/\s+/).forEach(function (t) {
      if (t.length < 3 || STOP_WORDS[t]) return;
      // كلمة إنجليزية: نجيب مرادفها العربي (بالجذر البسيط كمان) ونضيفه للتطابق
      if (bridge && /^[a-z]+$/.test(t)) {
        let base = t;
        if (!EN_AR[base]) {
          for (let i = 0; i < EN_SUFFIX.length; i++) {
            const suf = EN_SUFFIX[i];
            if (base.length - suf.length >= 3 && base.slice(-suf.length) === suf) { base = base.slice(0, -suf.length); break; }
          }
        }
        const ar = EN_AR[t] || EN_AR[base];
        if (ar) out.push(ar);
      }
      if (t.length > 4 && t.indexOf('ال') === 0) t = t.slice(2);
      if (t.length < 3 || STOP_WORDS[t]) return;
      out.push(t);
    });
    return out;
  }

  // بيرجع {index, heading, page} لو المطابقة واضحة، وإلا null
  DR.matchSection = function (lesson, q) {
    if (!lesson || !Array.isArray(lesson.explanation) || !lesson.explanation.length) return null;
    const qt = arTokens(((q && q.text) || '') + ' ' + ((q && q.explain) || ''), true);
    if (qt.length < 4) return null;
    const qset = {};
    qt.forEach(function (t) { qset[t] = 1; });
    const keys = Object.keys(qset);
    if (keys.length < 4) return null;

    const scored = lesson.explanation.map(function (sec, i) {
      const head = {};
      arTokens(sec.heading || '').forEach(function (t) { head[t] = 1; });
      const body = {};
      arTokens((sec.body || []).join(' ')).forEach(function (t) { body[t] = 1; });
      let overlap = 0, headHits = 0;
      keys.forEach(function (t) {
        if (head[t]) { headHits++; overlap++; }
        else if (body[t]) overlap++;
      });
      return { index: i, heading: sec.heading, page: sec.page || null, overlap: overlap, headHits: headHits };
    }).sort(function (a, b) { return (b.overlap - a.overlap) || (b.headHits - a.headHits); });

    const best = scored[0];
    if (!best) return null;
    const second = scored[1];
    const margin = best.overlap - (second ? second.overlap : 0);
    // عتبة ثقة عالية: كلمة من العنوان + تطابق كافٍ + فرق واضح عن أقرب قسم تاني
    if (best.headHits < 1 || best.overlap < 2 || margin < 2) return null;
    return { index: best.index, heading: best.heading, page: best.page };
  };

  /* ---------------- أيقونات SVG محلية (بدل الإيموجي) ----------------
     الإيموجي مش مضمون على كل جهاز/خط، فبنرسم الأيقونات هنا جوّه الملفات.
     كلها stroke بـ currentColor عشان تاخد لون المادة.
  */
  const SUBJECT_ICONS = {
    book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H19v15H6.5A2.5 2.5 0 0 0 4 20.5V5.5Z"/><path d="M4 20.5A2.5 2.5 0 0 1 6.5 18H19v3H6.5A2.5 2.5 0 0 1 4 20.5Z"/><path d="M8 7h7M8 10.5h5"/>',
    calc: '<rect x="4.5" y="3" width="15" height="18" rx="2.5"/><rect x="7.5" y="6" width="9" height="3.4" rx="1"/><path d="M8.2 13.2h.01M12 13.2h.01M15.8 13.2h.01M8.2 17h.01M12 17h.01M15.8 17h.01"/>',
    flask: '<path d="M9.5 3h5"/><path d="M10.5 3v5.2L5.6 17A3 3 0 0 0 8.2 21h7.6a3 3 0 0 0 2.6-4.5L13.5 8.2V3"/><path d="M7.6 14.5h8.8"/>',
    map: '<path d="M9 4.5 4 6.5v13l5-2 6 2 5-2v-13l-5 2-6-2Z"/><path d="M9 4.5v13M15 6.5v13"/>',
    lang: '<path d="M4 6.5h9M8.5 4.5v2c0 4-2 7-4.5 9"/><path d="M6 11c1.5 2.5 3.5 4 6 5"/><path d="M12.5 20l3.8-9 3.7 9M14 17h4.6"/>',
    faith: '<path d="M12 3.5 13.8 9l5.7 1.8-5.7 1.8L12 20l-1.8-7.4L4.5 10.8 10.2 9 12 3.5Z"/>',
    tech: '<rect x="3.5" y="5" width="17" height="11" rx="2"/><path d="M2.5 19.5h19"/><path d="M9.5 9.5 11 12l-1.5 2.5M14.5 9.5 13 12l1.5 2.5"/>',
    school: '<path d="M12 3 3 7.5l9 4.5 9-4.5L12 3Z"/><path d="M6 10v5.5c0 1.7 2.7 3 6 3s6-1.3 6-3V10"/><path d="M21 8v6"/>'
  };

  function svgIcon(key, size) {
    const body = SUBJECT_ICONS[key] || SUBJECT_ICONS.book;
    const s = size || 24;
    return '<svg class="ic" viewBox="0 0 24 24" width="' + s + '" height="' + s + '" fill="none" ' +
      'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" ' +
      'aria-hidden="true" focusable="false">' + body + '</svg>';
  }

  const SLUG_ICON = {
    ar: 'book', arabic: 'book', 'language-ar': 'book',
    math: 'calc', 'math-en': 'calc', pure: 'calc', applied: 'calc',
    sci: 'flask', 'science-en': 'flask', science: 'flask',
    social: 'map', 'social-studies': 'map', geog: 'map', hist: 'map',
    en: 'lang', english: 'lang', 'math-en-lang': 'lang', lang1: 'lang',
    rel: 'faith', 'islamic-religion': 'faith', islamic: 'faith',
    ict: 'tech', computer: 'tech'
  };

  function slugOf(subject) {
    if (!subject) return '';
    if (subject.slug) return String(subject.slug);
    const id = String(subject.id || '');
    return id.split('/').filter(Boolean).pop() || '';
  }

  // أيقونة مادة: SVG محلي، ومعاه fallback للون المادة
  DR.subjectIcon = function (subject, size) {
    const slug = slugOf(subject);
    return svgIcon(SLUG_ICON[slug] || 'book', size);
  };

  DR.gradeIcon = function (size) { return svgIcon('school', size); };

  /* ---------------- التنقل ---------------- */

  // أرقام عربية-هندية في الواجهة: مفيش أرقام لاتينية وسط نص عربي
  DR.arNum = function (v) {
    return String(v == null ? '' : v).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'.charAt(Number(d)); });
  };

  // جمع عربي صح: ١ / ٢ / ٣-١٠ / ١١+
  // رقم صحيح للعرض: من غير كسور ولا فواصل عشرية
  DR.num = function (v) {
    var n = Number(v);
    if (!isFinite(n)) return DR.arNum(String(v == null ? '' : v));
    return DR.arNum(String(Math.round(n)));
  };

  /* تصنيف الصعوبة بالعربي دايمًا: المحتوى الإنجليزي/الفرنسي بيجي medium/facile/moyen، والواجهة عربية */
  const DIFF_AR = { 1: 'سهل جدًا', 2: 'سهل', 3: 'متوسط', 4: 'صعب', 5: 'صعب جدًا' };
  DR.diffLabel = function (n, raw) {
    const t = String(raw == null ? '' : raw).trim();
    if (t && /[\u0600-\u06FF]/.test(t)) return t;
    return DIFF_AR[Number(n) || 0] || 'متوسط';
  };

  DR.plural = function (n, one, two, few, many) {
    n = Number(n) || 0;
    if (n === 1) return one;
    if (n === 2) return two;
    if (n >= 3 && n <= 10) return DR.arNum(n) + ' ' + few;
    return DR.arNum(n) + ' ' + many;
  };


  /* كل أرقام الواجهة عربي-هندي. بنسيب محتوى الشرح والأسئلة والنص الإنجليزي زي ما هو. */
  const KEEP_LATIN = '.ex-body,.ex-sec,.ex-table,.q,.qtext,.q-opt,.qt,.opt,.essay-explain,.essay-block,.essay-result,.pe-a,.pe-t,.pe-x,.m,bdi,[dir="ltr"],.lat-num,input,textarea,code,.code';
  // عنوان إنجليزي بحت؟ سيب أرقامه لاتينية: تحويلها عربي-هندي بيقلب ترتيب الأرقام جوه سطر لاتيني
  DR.isLatinText = function (t) {
    const s = String(t == null ? '' : t);
    return !!s.trim() && !/[\u0600-\u06FF]/.test(s);
  };

  DR.fixDigits = function (root) {
    if (!root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        if (!/[0-9]/.test(node.nodeValue)) return NodeFilter.FILTER_REJECT;
        let el = node.parentElement;
        while (el) {
          if (el.matches && el.matches(KEEP_LATIN)) return NodeFilter.FILTER_REJECT;
          el = el.parentElement;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    const list = [];
    while (walker.nextNode()) list.push(walker.currentNode);
    list.forEach(function (n) { n.nodeValue = DR.arNum(n.nodeValue); });
  };

  /* جدول السؤال: {headers:[...], rows:[[...]]} — بيتحول لجدول HTML حقيقي.
     الاتجاه: لو الخلايا لاتينية بحتة → LTR، وإلا RTL. الخلايا الناقصة بتتكمّل فاضية. */
  DR.tableHtml = function (t) {
    if (!t || typeof t !== 'object') return '';
    const headers = Array.isArray(t.headers) ? t.headers : [];
    const rows = Array.isArray(t.rows) ? t.rows : [];
    if (!headers.length && !rows.length) return '';
    const flat = headers.concat([].concat.apply([], rows.map(function (r) { return Array.isArray(r) ? r : [r]; })));
    const latin = flat.some(function (c) { return DR.isLatinText(c); }) && !flat.some(function (c) { return /[\u0600-\u06FF]/.test(String(c == null ? '' : c)); });
    const cols = Math.max(headers.length, rows.reduce(function (m, r) { return Math.max(m, Array.isArray(r) ? r.length : 1); }, 0));
    const wide = cols >= 5 ? ' q-table--wide' : '';
    let html = '<div class="q-table-wrap' + (wide ? ' q-table-wrap--wide' : '') + '"><table class="q-table' + wide + '" dir="' + (latin ? 'ltr' : 'rtl') + '">';
    if (headers.length) {
      html += '<thead><tr>';
      for (let i = 0; i < cols; i++) html += '<th>' + DR.mathHtml(String(headers[i] == null ? '' : headers[i])) + '</th>';
      html += '</tr></thead>';
    }
    html += '<tbody>';
    rows.forEach(function (r) {
      const cells = Array.isArray(r) ? r : [r];
      html += '<tr>';
      for (let i = 0; i < cols; i++) html += '<td>' + DR.mathHtml(String(cells[i] == null ? '' : cells[i])) + '</td>';
      html += '</tr>';
    });
    html += '</tbody></table></div>';
    return html;
  };

  /* جدول المفردات — مكوّن واحد لكل الدروس.
     rows: [{word, meaning, pronunciation, antonym, singular, plural}]
     الأعمدة بتظهر لو فيها بيانات فعلية بس؛ مفيش خانة بتتألف. */
  DR.vocabTable = function (rows, opts) {
    if (!Array.isArray(rows) || !rows.length) return '';
    const o = opts || {};
    const cols = [
      { key: 'word', label: o.wordLabel || 'الكلمة' },
      { key: 'meaning', label: o.meaningLabel || 'المعنى' },
      { key: 'pronunciation', label: 'النطق' },
      { key: 'antonym', label: 'المضاد' },
      { key: 'singular', label: 'المفرد' },
      { key: 'plural', label: 'الجمع' }
    ].filter(function (c) {
      if (c.key === 'word' || c.key === 'meaning') return true;
      return rows.some(function (r) { return r && r[c.key]; });
    });
    let html = '<div class="vocab-wrap"><table class="vocab-table" dir="rtl"><thead><tr>';
    cols.forEach(function (c) { html += '<th>' + DR.esc(c.label) + '</th>'; });
    html += '</tr></thead><tbody>';
    rows.forEach(function (r) {
      if (!r || !r.word) return;
      html += '<tr>';
      cols.forEach(function (c) {
        const v = r[c.key];
        const latin = c.key === 'word' || c.key === 'pronunciation' || c.key === 'plural' && DR.isLatinText(v);
        html += '<td' + (latin ? ' dir="ltr" class="lat"' : ' dir="auto"') + '>' + (v ? DR.esc(String(v)) : '—') + '</td>';
      });
      html += '</tr>';
    });
    html += '</tbody></table></div>';
    return html;
  };

  DR.route = function () {
    const raw = (location.hash || '').replace(/^#/, '').replace(/\?.*$/, '');
    const parts = raw.split('/').filter(Boolean);
    if (!parts.length) return { name: '', arg: '' };
    return { name: parts[0], arg: parts.slice(1).join('/') };
  };

  // أسماء بديلة للمواد: اللينك يشتغل لو مكتوب بالاسم الكامل بدل الكود
  const SUBJ_ALIAS = {
    french: 'fr', fre: 'fr', english: 'en', eng: 'en', arabic: 'ar', math: 'math',
    maths: 'math', mathematics: 'math', religion: 'rel', religious: 'rel',
    science: 'sci', social: 'social', studies: 'social', skills: 'skills',
    it: 'it', ict: 'it', values: 'values', discover: 'discover'
  };

  // بترجّع المادة من أي شكل للينك (eg/p2/fr أو eg/p2/french أو eg/p2/fr/)
  DR.resolveSubject = function (arg) {
    const C = DR.C;
    if (!arg) return null;
    const key = String(arg).replace(/\/+$/, '');
    if (C.subjectsById[key]) return C.subjectsById[key];
    const parts = key.split('/');
    const last = (parts[parts.length - 1] || '').toLowerCase();
    const slug = SUBJ_ALIAS[last] || last;
    const guess = parts.slice(0, -1).concat([slug]).join('/');
    if (C.subjectsById[guess]) return C.subjectsById[guess];
    const gradeKey = parts.slice(0, 2).join('/') + '/';
    const ids = Object.keys(C.subjectsById);
    for (let i = 0; i < ids.length; i++) {
      if (ids[i].indexOf(gradeKey) === 0 && ids[i].split('/').pop() === slug) return C.subjectsById[ids[i]];
    }
    return null;
  };

  DR.go = function (path) {
    const h = '#' + (path.charAt(0) === '/' ? path : '/' + path);
    if (location.hash === h) DR.render();
    else location.hash = h;
  };

  // الترتيب: دولة → صف → مادة. لو فيه دولة واحدة فيها محتوى بنعديها على طول.

  // ترامات الصف: بنجمعها من مواد الصف نفسه
  DR.gradeTerms = function (grade) {
    const out = [], seen = {};
    (grade.subjects || []).forEach(function (sub) {
      (sub.terms || []).forEach(function (t) {
        if (!seen[t.id]) {
          seen[t.id] = { id: t.id, name: t.name || t.id, ready: false, subjects: 0, lessons: 0, questions: 0, subjectsReady: 0 };
          out.push(seen[t.id]);
        }
        const e = seen[t.id];
        const st = t.stats || {};
        if (t.ready) { e.ready = true; e.subjectsReady += 1; }
        e.subjects += 1;
        e.lessons += (st.ready || 0);
        e.questions += (st.questions || 0);
      });
    });
    out.sort(function (a, b) { return (a.id === 'term-2' ? 1 : 0) - (b.id === 'term-2' ? 1 : 0); });
    return out;
  };

  DR.defaultRoute = function () {
    const st = DR.S.state;
    const sel = DR.C.selectableCountries || [];
    if (!st.countryId) {
      if (sel.length === 1) DR.S.setCountry(sel[0].id);
      else return '/countries';
    }
    if (!DR.S.state.gradeId) return '/grades';
    const g = DR.C.gradeById[DR.S.state.gradeId];
    const terms = g ? DR.gradeTerms(g).filter(function (t) { return t.ready; }) : [];
    // الصفوف اللي فيها ترم واحد بتدخل على المواد على طول
    if (terms.length > 1 && !DR.S.state.termId) return '/terms';
    return '/home';
  };

  DR.navItems = function () {
    return [
      { path: '/home', label: 'الرئيسية', icon: 'home' },
      { path: '/progress', label: 'تقدمي', icon: 'chart' },
      { path: '/review', label: 'المراجعة', icon: 'review' },
      { path: '/settings', label: 'الإعدادات', icon: 'gear' }
    ];
  };

  function navHTML(active) {
    const items = DR.navItems();
    const cur = DR.route().name;
    return '<nav class="tabbar">' + items.map(function (it) {
      const on = ('/' + cur) === it.path || (it.path === '/grades' && ['grades', 'subject', 'lesson'].indexOf(cur) >= 0);
      return '<a class="tab ' + (on ? 'on' : '') + '" href="#' + it.path + '">' +
        DR.icon(it.icon) + '<span>' + it.label + '</span></a>';
    }).join('') + '</nav>';
  }

  DR.topbar = function (opts) {
    const back = opts.back !== false;
    return '<header class="topbar">' +
      (back ? '<button class="icon-btn" data-act="back" aria-label="رجوع">' + DR.icon('back') + '</button>' : '<span class="icon-btn ghost"></span>') +
      '<div class="topbar-t"><b dir="auto"' + (DR.isLatinText(opts.title) ? ' class="lat-num"' : '') + '>' + DR.esc(opts.title || '') + '</b>' +
      (opts.sub ? '<span dir="auto">' + DR.esc(opts.sub) + '</span>' : '') + '</div>' +
      (opts.action || '<span class="icon-btn ghost"></span>') +
      '</header>';
  };

  DR.offlineChip = function () {
    return navigator.onLine ? '' : '<div class="offline-chip">' + DR.icon('wifi') + ' أوفلاين — كل شيء يعمل</div>';
  };

  /* ---------------- مودال تأكيد ---------------- */
  DR.ask = function (opts) {
    return new Promise(function (resolve) {
      const wrap = document.createElement('div');
      wrap.className = 'sheet-wrap';
      wrap.innerHTML = '<div class="sheet-bg" data-ask="0"></div>' +
        '<div class="sheet" role="dialog" aria-modal="true">' +
        '<h3>' + DR.esc(opts.title || '') + '</h3>' +
        '<p>' + DR.esc(opts.text || '') + '</p>' +
        '<div class="sheet-btns">' +
        '<button class="btn btn-ghost" data-ask="0">' + DR.esc(opts.cancel || 'إلغاء') + '</button>' +
        '<button class="btn ' + (opts.danger ? 'btn-danger' : 'btn-primary') + '" data-ask="1">' + DR.esc(opts.ok || 'تمام') + '</button>' +
        '</div></div>';
      document.body.appendChild(wrap);
      requestAnimationFrame(function () { wrap.classList.add('in'); });
      function done(v) {
        wrap.classList.remove('in');
        setTimeout(function () { wrap.remove(); }, 200);
        resolve(v);
      }
      wrap.addEventListener('click', function (e) {
        const b = e.target.closest('[data-ask]');
        if (!b) return;
        done(b.getAttribute('data-ask') === '1');
      });
    });
  };

  /* ---------------- الرسم ---------------- */
  DR.render = function () {
    if (!DR.C.loaded) { DR.showBoot(); return; }
    let r = DR.route();
    if (!r.name) {
      DR.go(DR.defaultRoute());
      return;
    }
    if (r.name === 'home' && !DR.S.state.gradeId) { DR.go('/grades'); return; }
    if (r.name === 'subject') {
      const sub = DR.resolveSubject(r.arg);
      if (!sub) {
        // يمكن الفهرس اللي في الكاش قديم ومفيهوش المادة: بنجيب الفهرس تاني مرة واحدة بس
        if (!DR.freshTried && DR.C.loaded) {
          DR.freshTried = true;
          DR.showBoot();
          Promise.resolve(DR.C.load()).then(function () { DR.render(); }).catch(function () { DR.go('/grades'); });
          return;
        }
        DR.go('/grades');
        return;
      }
      if (sub.id !== r.arg) { DR.go('/subject/' + sub.id); return; }
      // مادة فاضية (مش جاهزة ومش خطة أزهر): مفيش شاشة تعرضها — نرجّع للصفوف
      if (!sub.ready && !sub.plan) { DR.go('/grades'); return; }
    }
    // الدرس ممكن يكون محتواه لسه ما نزلش — شاشة الدرس بتنزّله بنفسها

    const scr = DR.screens[r.name] || DR.screens.grades;
    const html = scr(r.arg);
    app.innerHTML = html + (DR.tabbed[r.name] ? navHTML(r.name) : '');
    document.body.setAttribute('data-screen', r.name);
    if (DR.after[r.name]) DR.after[r.name](r.arg);
    DR.fixDigits(app);
    window.scrollTo(0, 0);
    app.scrollTop = 0;
  };

  /* ---------------- الأحداث ---------------- */
  app.addEventListener('click', function (e) {
    const el = e.target.closest('[data-act]');
    if (!el) return;
    const fn = DR.actions[el.getAttribute('data-act')];
    if (!fn) return;
    e.preventDefault();
    fn(el, e);
  });

  app.addEventListener('input', function (e) {
    const el = e.target.closest('[data-input]');
    if (!el) return;
    const fn = DR.actions[el.getAttribute('data-input')];
    if (fn) fn(el, e);
  });

  app.addEventListener('change', function (e) {
    const el = e.target.closest('[data-change]');
    if (!el) return;
    const fn = DR.actions[el.getAttribute('data-change')];
    if (fn) fn(el, e);
  });

  DR.actions.back = function () {
    if (history.length > 1) history.back();
    else DR.go(DR.defaultRoute());
  };

  window.addEventListener('hashchange', DR.render);
  window.addEventListener('online', function () { DR.render(); });
  window.addEventListener('offline', function () { DR.render(); });

  DR.app = app;
})();
