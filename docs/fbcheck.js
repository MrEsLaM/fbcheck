/* fbcheck web engine: JS port of the Python text checks (fbcheck/checks_text.py, suggest.py).
   Runs fully in the browser. Text only. Advisory, not Meta's decision.
   Keep in sync with Python: tests/test_web_parity.py compares both engines. */
(function (root) {
  var D = (typeof FBDATA !== 'undefined') ? FBDATA : require('./data.js');
  var LEX = D.lexicon, PACK = D.pack, TOPICS = D.topics.topics, HOOKS = D.hooks, CAPS = D.captions;
  var GREEN = 'green', YELLOW = 'yellow', RED = 'red';

  var TASHKEEL = /[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g;
  var AR_DIG = {'٠':'0','١':'1','٢':'2','٣':'3','٤':'4','٥':'5','٦':'6','٧':'7','٨':'8','٩':'9','۰':'0','۱':'1','۲':'2','۳':'3','۴':'4','۵':'5','۶':'6','۷':'7','۸':'8','۹':'9'};
  function arDigits(s) { return s.replace(/[٠-٩۰-۹]/g, function (c) { return AR_DIG[c]; }); }
  function normalize(s) {
    s = arDigits(s).replace(TASHKEEL, '');
    s = s.replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي');
    s = s.toLowerCase();
    return s.replace(/([^\n])\1{2,}/gu, '$1$1');
  }
  function hasArabic(s) { return /[\u0600-\u06FF]/.test(s); }
  function esc(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
  function containsTerm(norm, term) {
    var t = normalize(term);
    return new RegExp('(?<![\\p{L}\\p{N}_\\u0600-\\u06FF])' + esc(t) + '(?![\\p{L}\\p{N}_\\u0600-\\u06FF])', 'u').test(norm);
  }
  function hits(norm, group) {
    var out = [];
    ['ar', 'en'].forEach(function (lang) {
      (LEX[group][lang] || []).forEach(function (t) { if (containsTerm(norm, t)) out.push(t); });
    });
    return out;
  }
  function luhn(num) {
    var d = num.split('').reverse().map(Number), s = 0;
    for (var i = 0; i < d.length; i++) {
      if (i % 2 === 1) { var x = d[i] * 2; s += Math.floor(x / 10) + (x % 10); } else s += d[i];
    }
    return s % 10 === 0;
  }
  function F(o) {
    o.detail_ar = o.detail_ar || ''; o.detail_en = o.detail_en || '';
    o.fix_ar = o.fix_ar || ''; o.fix_en = o.fix_en || '';
    o.where = o.where || ''; o.evidence = o.evidence || '';
    return o;
  }

  function policyTextChecks(text, where) {
    where = where || 'caption';
    var out = [], norm = normalize(text);
    function add(o) { o.where = where; o.category = 'policy'; out.push(F(o)); }
    var h = hits(norm, 'slur_red');
    if (h.length) add({id:'hate.slur', level:RED, policy:'hate', title_ar:'كلمة مسيئة لفئة أو جماعة', title_en:'Possible slur',
      detail_ar:'لقينا كلمة ممكن تتصنف خطاب كراهية.', detail_en:'A term that may count as hateful conduct.',
      fix_ar:'شيل الكلمة أو اعد الصياغة من غير استهداف فئة.', fix_en:'Remove it or rephrase without targeting a group.', evidence:h.join(', ')});
    h = hits(norm, 'violence_red');
    if (h.length) add({id:'violence.threat', level:RED, policy:'violence', title_ar:'تهديد أو تحريض على العنف', title_en:'Possible threat or incitement',
      detail_ar:'العبارة دي ممكن تتفهم تهديد حتى لو كانت هزار.', detail_en:'This phrase can read as a threat, even as a joke.',
      fix_ar:'لو هزار، وضّح ده بشكل واضح أو غيّر الصياغة.', fix_en:'If it is a joke, make that unmistakable or rephrase.', evidence:h.join(', ')});
    h = hits(norm, 'sexual_red');
    if (h.length) add({id:'nudity.sexual_term', level:RED, policy:'nudity', title_ar:'ألفاظ جنسية صريحة', title_en:'Explicit sexual terms',
      detail_ar:'ممكن يتقيّد أو يتشال.', detail_en:'May be restricted or removed.',
      fix_ar:'استبدلها بصياغة غير صريحة.', fix_en:'Use non-explicit wording.', evidence:h.join(', ')});
    h = hits(norm, 'profanity_red');
    if (h.length) add({id:'bullying.profanity', level:RED, policy:'bullying', title_ar:'شتائم صريحة', title_en:'Strong profanity',
      detail_ar:'الشتيمة الصريحة بتقلل الوصول وممكن تخلي الفيديو يتشال، خصوصا لو موجهة لشخص.',
      detail_en:'Strong profanity can reduce reach and get content removed, especially aimed at a person.',
      fix_ar:'استبدلها بتعبير كوميدي من غير شتيمة.', fix_en:'Replace it with a clean comedic line.', evidence:h.join(', ')});
    h = hits(norm, 'insult_yellow');
    if (h.length) add({id:'bullying.insult', level:YELLOW, policy:'bullying', title_ar:'إهانة محتملة', title_en:'Possible insult',
      detail_ar:'لو الكلمة موجهة لشخص حقيقي ممكن تتحسب تنمر. لو لشخصية خيالية، غالبا مفيش مشكلة.',
      detail_en:'If aimed at a real person it may count as bullying. For a fictional character it is usually fine.',
      fix_ar:'اتأكد إنها على شخصية خيالية أو خفّف اللفظ.', fix_en:'Make sure it targets a fictional character, or soften it.', evidence:h.join(', ')});
    h = hits(norm, 'engagement_bait');
    if (h.length) add({id:'spam.engagement_bait', level:YELLOW, policy:'engagement_bait', title_ar:'طلب تفاعل مباشر (Engagement bait)', title_en:'Engagement bait',
      detail_ar:'فيسبوك بيقلل توزيع المنشورات اللي بتطلب لايك/شير/كومنت بشكل مباشر علشان تزود التفاعل.',
      detail_en:'Facebook lowers distribution of posts that ask for likes, shares or comments to boost engagement.',
      fix_ar:'اسأل سؤال حقيقي يخلي الناس تتفاعل بطبيعتها بدل ما تطلب منهم.',
      fix_en:'Ask a real question that invites natural replies instead of demanding a reaction.', evidence:h.join(', ')});
    h = hits(norm, 'scam_phrases').concat(hits(norm, 'money_claims'));
    if (h.length) add({id:'fraud.claims', level:YELLOW, policy:'fraud', title_ar:'وعود ربح أو جوايز ممكن تتفهم نصب', title_en:'Money or prize claims that look like a scam',
      detail_ar:'وعود الربح المضمون والجوايز من غير شروط من أكتر اللي بيتعمله مراجعة.',
      detail_en:'Guaranteed-profit and no-strings prize claims are heavily reviewed.',
      fix_ar:'شيل الضمان والأرقام الكبيرة، واذكر الشروط والمصدر.', fix_en:'Remove guarantees and big numbers; state terms and source.', evidence:h.join(', ')});
    h = hits(norm, 'health_claims');
    if (h.length) add({id:'misinfo.health', level:YELLOW, policy:'misinfo', title_ar:'ادعاء صحي قاطع', title_en:'Absolute health claim',
      detail_ar:'الادعاءات الصحية القاطعة أو نصايح ترك الدوا ممكن تتصنف معلومات مضللة ضارة.',
      detail_en:'Absolute health claims or advice to stop medication can count as harmful misinformation.',
      fix_ar:'اكتب إنه رأي أو تجربة شخصية، واذكر مصدر طبي.', fix_en:'Frame it as opinion or personal experience and cite a medical source.', evidence:h.join(', ')});

    var t = arDigits(text), compact = t.replace(/ /g, '').replace(/-/g, '');
    (compact.match(/(?<!\d)\d{13,19}(?!\d)/g) || []).forEach(function (run) {
      if (run.length === 14 && (run[0] === '2' || run[0] === '3'))
        add({id:'privacy.national_id', level:RED, policy:'privacy', title_ar:'شكله رقم قومي مصري', title_en:'Looks like an Egyptian national ID',
          detail_ar:'نشر رقم قومي بيعرّض صاحبه لخطر.', detail_en:'Publishing a national ID endangers its owner.',
          fix_ar:'امسح الرقم.', fix_en:'Remove the number.', evidence:run.slice(0, 4) + '…'});
      else if (run.length >= 13 && run.length <= 19 && luhn(run))
        add({id:'privacy.card', level:RED, policy:'privacy', title_ar:'شكله رقم بطاقة بنكية', title_en:'Looks like a payment card number',
          detail_ar:'مينفعش ينشر.', detail_en:'Must not be published.', fix_ar:'امسح الرقم.', fix_en:'Remove the number.', evidence:run.slice(0, 4) + '…'});
    });
    var phones = compact.match(/(?<!\d)(?:\+?20|0)?1[0125]\d{8}(?!\d)/g);
    if (phones) add({id:'privacy.phone', level:YELLOW, policy:'privacy', title_ar:'رقم موبايل ظاهر', title_en:'Phone number present',
      detail_ar:'لو الرقم بتاعك للشغل تمام. لو رقم شخص تاني فده انتهاك خصوصية.',
      detail_en:"Fine if it is your business number. A third party's number is a privacy violation.",
      fix_ar:'اتأكد إن الرقم بتاعك ومسموح تنشره.', fix_en:'Confirm it is yours to share.', evidence:phones[0].slice(0, 5) + '…'});
    if (/[\w.+-]+@[\w-]+\.[\w.]+/.test(text))
      add({id:'privacy.email', level:YELLOW, policy:'privacy', title_ar:'إيميل ظاهر', title_en:'Email address present',
        detail_ar:'اتأكد إنه إيميل شغلك.', detail_en:'Make sure it is a business address.', fix_ar:'امسحه لو مش بتاعك.', fix_en:'Remove it if it is not yours.'});
    return out;
  }

  var HOOK_RE = /^(?:\S*[?؟]|.*[?؟]$)|\d|مراتي|جوزي|لما|امبارح|اخر مرة|تخيل|هل|ليه|ازاي|اكتشفت|مش هتصدق|what|why|how|when|imagine|never|you/;
  function looksLikeHook(first) { return HOOK_RE.test(normalize(first)); }
  function len(s) { return Array.from(s).length; }

  function bestPracticeChecks(caption, kind, requireHashtags) {
    var out = [], cap = caption.trim();
    function add(o) { o.category = 'best_practice'; o.policy = 'best_practice'; o.where = 'caption'; out.push(F(o)); }
    if (!cap) {
      add({id:'bp.no_caption', level:YELLOW, title_ar:'مفيش كابشن', title_en:'No caption',
        detail_ar:'الكابشن بيساعد الفيسبوك يفهم المنشور ويوصله للناس المناسبة.', detail_en:'A caption helps Facebook understand the post and reach the right people.',
        fix_ar:'اكتب هوك في أول سطر + سطر أو اتنين.', fix_en:'Write a hook in the first line plus one or two lines.'});
      return out;
    }
    var first = cap.split(/\r?\n/)[0], n = len(cap);
    var hashtags = cap.match(/#[\w\u0600-\u06FF]+/g) || [];
    if (len(first) > 125) add({id:'bp.hook_long', level:YELLOW, title_ar:'أول سطر طويل', title_en:'First line is long',
      detail_ar:'أول سطر ' + len(first) + ' حرف. الناس بتشوف أول جزء بس قبل \'شاهد المزيد\'.',
      detail_en:'The first line is ' + len(first) + " characters. People see only the start before 'See more'.",
      fix_ar:'خلي الهوك في أول 90 حرف.', fix_en:'Keep the hook inside the first ~90 characters.'});
    else if (!looksLikeHook(first)) add({id:'bp.hook_weak', level:YELLOW, title_ar:'مفيش هوك واضح في أول سطر', title_en:'No clear hook in the first line',
      detail_ar:'الهوك الجيد غالبا بيبدأ بسؤال أو رقم أو موقف بيشد الانتباه. ده مجرد تلميح.', detail_en:'A good hook often opens with a question, a number or a gripping situation. This is only a hint.',
      fix_ar:"ابدأ بأول سطر يشد الانتباه: سؤال أو رقم أو لحظة محددة من موضوع المنشور.", fix_en:'Open with a first line that grabs attention: a question, a number or a specific moment from your post.'});
    else out.push(F({id:'bp.hook_ok', level:GREEN, category:'best_practice', policy:'best_practice', where:'caption', title_ar:'الهوك موجود', title_en:'Hook present'}));
    if (n > 1000) add({id:'bp.caption_long', level:YELLOW, title_ar:'الكابشن طويل جدا', title_en:'Caption very long',
      detail_ar:n + ' حرف.', detail_en:n + ' characters.', fix_ar:'اختصره لـ 100-400 حرف (قاعدة صفحتك).', fix_en:'Trim to roughly 100-400 characters.'});
    else if (n < 20) add({id:'bp.caption_short', level:YELLOW, title_ar:'الكابشن قصير جدا', title_en:'Caption very short',
      fix_ar:'زوّد جملة بتوصف الفكرة.', fix_en:'Add a line that describes the idea.'});
    if (hashtags.length > 5) add({id:'bp.hashtags_many', level:YELLOW, title_ar:'هاشتاجات كتير', title_en:'Too many hashtags',
      detail_ar:hashtags.length + ' هاشتاج. الكتير بيبان سبام.', detail_en:hashtags.length + ' hashtags can look spammy.', fix_ar:'خلّيها من 1 لـ 5.', fix_en:'Keep 1 to 5.'});
    else if (hashtags.length === 0) add({id:'bp.hashtags_none', level:YELLOW, title_ar:'مفيش هاشتاجات', title_en:'No hashtags',
      fix_ar:'ضيف 1 لـ 5 هاشتاجات مرتبطة.', fix_en:'Add 1 to 5 relevant hashtags.'});
    (requireHashtags || []).forEach(function (req) {
      if (cap.indexOf(req) < 0) add({id:'bp.hashtag_required', level:YELLOW, title_ar:'ناقص الهاشتاج الثابت ' + req, title_en:'Missing signature hashtag ' + req,
        fix_ar:'ضيف ' + req + '.', fix_en:'Add ' + req + '.', evidence:req});
    });
    var letters = Array.from(cap).filter(function (c) { return /[A-Za-z]/.test(c); });
    if (letters.length > 20 && letters.filter(function (c) { return c === c.toUpperCase(); }).length / letters.length > 0.6)
      add({id:'bp.caps', level:YELLOW, title_ar:'حروف إنجليزي كلها كابيتال', title_en:'Mostly ALL CAPS', fix_ar:'استخدم كتابة عادية.', fix_en:'Use normal case.'});
    if (/[!！]{4,}|[?؟]{4,}/.test(cap)) add({id:'bp.punct', level:YELLOW, title_ar:'علامات تعجب/استفهام زيادة', title_en:'Excess punctuation', fix_ar:'علامة واحدة تكفي.', fix_en:'One mark is enough.'});
    if ((cap.match(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF]/gu) || []).length > 8)
      add({id:'bp.emoji', level:YELLOW, title_ar:'إيموجي كتير', title_en:'Many emoji', fix_ar:'خليها أقل من 8.', fix_en:'Keep it under 8.'});
    if ((cap.match(/https?:\/\//g) || []).length > 1) add({id:'bp.links', level:YELLOW, title_ar:'أكتر من لينك في الكابشن', title_en:'Several links in the caption',
      fix_ar:'لينك واحد بس، والأفضل في أول كومنت.', fix_en:'Use one link, ideally in the first comment.'});
    if (!/[?؟]|ايه|إيه|رأيك|رايك|تفتكر|what|how|why|do you|would you/.test(normalize(cap)) && !/[?؟]/.test(cap))
      add({id:'bp.no_question', level:YELLOW, title_ar:'مفيش سؤال يفتح نقاش', title_en:'No discussion question',
        detail_ar:'سؤال حقيقي ممكن يزود الكومنتات الطبيعية (من غير طلب مباشر). اختياري.', detail_en:'A genuine question can raise organic comments (without begging for them). Optional.',
        fix_ar:'لو مناسب، ختّم بسؤال مرتبط بموضوع المنشور.', fix_en:'If it fits, end with a question related to the topic of the post.'});
    return out;
  }

  function aiTextCheck(declared, caption) {
    if (!declared) return [];
    var disclosed = /ذكاء اصطناعي|الذكاء الاصطناعي|ai[- ]generated|made with ai|#ai|بالذكاء/.test(caption.toLowerCase());
    if (!disclosed) return [F({id:'ai.undisclosed', level:YELLOW, category:'ai_label', policy:'ai_label', where:'caption/file',
      title_ar:'المحتوى متولّد بالذكاء الاصطناعي ومفيش إفصاح', title_en:'AI-generated but no disclosure',
      detail_ar:'ميتا بتطلب الإفصاح عن الفيديو الواقعي والصوت الواقعي المصنوع بالذكاء الاصطناعي.',
      detail_en:'Meta asks creators to disclose photorealistic AI video and realistic AI audio.',
      fix_ar:"فعّل علامة 'AI info' عند النشر، وممكن تذكر ده في الكابشن.", fix_en:'Turn on the AI info label when posting; optionally say so in the caption.'})];
    return [F({id:'ai.disclosed', level:GREEN, category:'ai_label', policy:'ai_label', title_ar:'إفصاح الذكاء الاصطناعي متغطي', title_en:'AI disclosure covered'})];
  }

  // ---- suggestions (port of suggest.py) ----
  function detectTopics(text, top) {
    var norm = normalize(text), scores = [];
    Object.keys(TOPICS).forEach(function (k) {
      var s = 0;
      TOPICS[k].keywords_ar.concat(TOPICS[k].keywords_en).forEach(function (kw) { if (norm.indexOf(normalize(kw)) >= 0) s++; });
      if (s) scores.push([k, s]);
    });
    scores.sort(function (a, b) { return b[1] - a[1]; });
    return scores.slice(0, top || 3);
  }
  function cleanTag(t) { t = t.trim(); if (t[0] !== '#') t = '#' + t; return t.replace(/\s+/g, '_'); }
  function suggestHashtags(text, main, total, lang) {
    total = Math.max(1, Math.min(5, total || 4));
    lang = lang || (hasArabic(text) ? 'ar' : 'en');
    var other = lang === 'ar' ? 'en' : 'ar', out = [];
    if (main) out.push(cleanTag(main));
    detectTopics(text).forEach(function (tp) {
      var pool = TOPICS[tp[0]]['hashtags_' + lang].concat(TOPICS[tp[0]]['hashtags_' + other].slice(0, 1));
      pool.forEach(function (t) { if (out.indexOf(t) < 0 && out.length < total) out.push(t); });
    });
    if (out.length < Math.min(2, total)) {
      (lang === 'ar' ? ['#مصر', '#ترند'] : ['#egypt', '#trending']).forEach(function (t) { if (out.indexOf(t) < 0 && out.length < 2) out.push(t); });
    }
    return out.slice(0, total);
  }
  function suggestHooks(text, n) {
    var x = Array.from(text.trim()).slice(0, 40).join('') || 'الموضوع', pool = [];
    detectTopics(text).slice(0, 1).forEach(function (tp) { pool = pool.concat(TOPICS[tp[0]].hooks); });
    HOOKS.generic.forEach(function (h) { pool.push({ar: h.ar.split('{x}').join(x), en: h.en.split('{x}').join(x)}); });
    return pool.slice(0, n || 5);
  }
  function firstSeconds(n) { return HOOKS.first_seconds_video.slice(0, n || 3); }

  // ---- main ----
  var ORDER = {red: 0, yellow: 1, green: 2};
  function check(caption, opts) {
    opts = opts || {};
    var req = opts.signature ? [opts.signature] : [];
    var items = policyTextChecks(caption || '', 'caption').concat(bestPracticeChecks(caption || '', opts.placement || 'reel', req), aiTextCheck(!!opts.ai, caption || ''));
    var seen = {}, uniq = [];
    items.forEach(function (f) { var k = f.id + '|' + f.where + '|' + f.evidence; if (!seen[k]) { seen[k] = 1; uniq.push(f); } });
    // The traffic light and counts reflect policy / AI-label findings only. Best-practice tips are shown separately.
    var core = uniq.filter(function (f) { return f.category !== 'best_practice'; });
    var bad = core.filter(function (f) { return f.level !== GREEN; });
    var level = bad.some(function (f) { return f.level === RED; }) ? RED : bad.length ? YELLOW : GREEN;
    var counts = {red: 0, yellow: 0, green: 0};
    core.forEach(function (f) { counts[f.level]++; });
    // Suggestions only when the caption clearly matches a topic (2+ keyword hits). No generic padding.
    var sg = null, tp = detectTopics(caption || '');
    if (tp.length && tp[0][1] >= 2) {
      var tags = suggestHashtags(caption || '', opts.signature, 4);
      sg = {topic: tp[0][0], hashtags: tags};
    }
    uniq.sort(function (a, b) { return ORDER[a.level] - ORDER[b.level]; });
    return {level: level, counts: counts, items: uniq, suggestions: sg, pinned_on: PACK.pinned_on};
  }
  // Build a ready-to-paste prompt for ChatGPT / Claude / Gemini (text only; nothing is sent by this page).
  function buildPrompt(caption, opts, result, lang) {
    opts = opts || {};
    var ar = lang === 'ar', Q = '"""';
    var place = opts.placement === 'feed' ? (ar ? 'منشور على الفيد' : 'feed post') : (ar ? 'ريلز / فيديو' : 'Reel / video');
    var core = result.items.filter(function (f) { return f.level !== GREEN && f.category !== 'best_practice'; });
    var tipsL = result.items.filter(function (f) { return f.level !== GREEN && f.category === 'best_practice'; });
    function line(f) {
      return '- [' + (f.level === RED ? (ar ? 'خطر' : 'RISK') : (ar ? 'انتبه' : 'CAUTION')) + '] ' + f['title_' + lang] +
        (f.evidence ? ' (' + f.evidence + ')' : '') + (f['fix_' + lang] ? ' | ' + (ar ? 'التعديل المقترح: ' : 'Suggested fix: ') + f['fix_' + lang] : '');
    }
    var found = core.length ? core.map(line).join('\n') : (ar ? '- مفيش مخالفات واضحة طلعت من الفحص التلقائي.' : '- The automatic check found no clear policy problems.');
    var hints = tipsL.length ? tipsL.map(function (f) { return '- ' + f['title_' + lang]; }).join('\n') : (ar ? '- مفيش.' : '- None.');
    var L = [];
    if (ar) {
      L.push('انت خبير مراجعة محتوى فيسبوك وكاتب محتوى عربي. راجع الكابشن ده قبل النشر.', '', 'نوع المنشور: ' + place);
      if (opts.signature) L.push('الهاشتاج الثابت: ' + opts.signature);
      if (opts.ai) L.push('ملحوظة: المحتوى اتعمل بمساعدة الذكاء الاصطناعي.');
      L.push('', 'الكابشن:', Q, caption, Q, '', 'نتيجة فحص تلقائي بسيط للسياسات (قواعد كلمات وأنماط، مش فهم للمعنى، ممكن يكون غلط أو ناقص):', found, '', 'تلميحات ضعيفة من قواعد عامة (مش مخالفات، تجاهلها لو مش مناسبة لموضوع الكابشن أو نوع المنشور):', hints, '', 'المطلوب:',
        '1. قول لي بصراحة لو في أي حاجة في الكابشن ممكن تخالف معايير مجتمع فيسبوك (مع ذكر اسم السياسة)، وقول لو الفحص التلقائي غلط في حاجة.',
        '2. قيّم الهوك في أول سطر والطول والوضوح والنبرة بالنسبة للجمهور.',
        '3. اكتب لي 3 نسخ محسّنة من الكابشن بنفس صوتي ولهجتي، من غير طلب لايك أو شير أو منشن.',
        '4. اقترح من 1 لـ 5 هاشتاجات مرتبطة فعلا بموضوع الكابشن (مش هاشتاجات عامة).',
        '5. لو مش متأكد من قاعدة في سياسات فيسبوك قول إنك مش متأكد، وماتألفش قواعد. ده تقدير مش قرار من فيسبوك.');
    } else {
      L.push('You are a Facebook content reviewer and a copywriter. Review this caption before I publish it.', '', 'Post type: ' + place);
      if (opts.signature) L.push('Signature hashtag: ' + opts.signature);
      if (opts.ai) L.push('Note: AI tools were used to make this content.');
      L.push('', 'Caption:', Q, caption, Q, '', 'Result of a simple automatic policy check (word and pattern rules, not real understanding; it can be wrong or incomplete):', found, '', 'Weak hints from generic rules of thumb (not violations; ignore them if they do not fit the caption topic or post type):', hints, '', 'What I need:',
        '1. Tell me honestly if anything could break Facebook Community Standards (name the policy), and say if the automatic check got anything wrong.',
        '2. Judge the first-line hook, length, clarity and tone for the audience.',
        '3. Write 3 improved versions in my own voice and dialect, with no requests for likes, shares or tags.',
        '4. Suggest 1 to 5 hashtags that actually match what the caption is about (nothing generic).',
        '5. If you are unsure about a Facebook rule, say so and do not invent rules. This is an estimate, not a Facebook decision.');
    }
    return L.join('\n');
  }
  function sourceUrl(f) { return PACK.policies[f.policy].source_url; }
  function policyName(f, lang) { return PACK.policies[f.policy]['name_' + lang]; }

  var api = {buildPrompt: buildPrompt, check: check, normalize: normalize, suggestHashtags: suggestHashtags, suggestHooks: suggestHooks, detectTopics: detectTopics, sourceUrl: sourceUrl, policyName: policyName, PACK: PACK};
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.FBCheck = api;
})(typeof window !== 'undefined' ? window : globalThis);
