(function () {
  var S = {
    ar: {
      title: 'فاحص ما قبل النشر لفيسبوك', sub: 'الصق الكابشن واعرف المخاطر والتعديلات قبل ما تنشر.',
      priv: 'كل الفحص بيحصل جوه المتصفح بتاعك. مفيش حاجة بتتبعت لأي سيرفر.',
      cap: 'الكابشن (بالعربي أو الإنجليزي)', sig: 'الهاشتاج الثابت (اختياري)', place: 'نوع المنشور', reel: 'ريلز / فيديو', feed: 'منشور على الفيد',
      ai: 'استخدمت الذكاء الاصطناعي في المحتوى', go: 'افحص', chars: function (n) { return n + ' حرف'; },
      foot: 'تقدير مبدئي بالنص بس: مفيش فهم للصور أو الفيديو في الصفحة دي. مش قرار من فيسبوك، والأنظمة الحقيقية بتشوف حاجات مبنشوفهاش. السياسات مثبّتة بتاريخ ',
      foot2: ' فراجع رابط ميتا قبل ما تعتمد على أي قاعدة. الكود مفتوح المصدر (MIT).',
      lbl: {red: 'خطر', yellow: 'انتبه', green: 'سليم'},
      overall: {red: 'مش جاهز للنشر: في مخاطر عالية', yellow: 'تقريبا جاهز: في ملاحظات تتعدّل', green: 'جاهز للنشر من ناحية الفحوصات دي'},
      fix: 'التعديل', sugg: 'اقتراحات', tags: 'هاشتاجات (من 1 لـ 5)', hooks: 'أفكار هوك', first: 'أول ثانيتين في الفيديو', policy: 'السياسة',
      note: 'ده تقدير مبني على السياسات المنشورة وقواعد تقريبية. قرار فيسبوك الفعلي بيعتمد على أنظمة وتاريخ حسابك. الصور والفيديو مش بتتفحص هنا.',
      all_green: 'مفيش ملاحظات.', none_core: 'مفيش مخالفات واضحة لسياسات فيسبوك في النص ده (حسب القواعد الجاهزة بس).', tips: 'نصايح تحسين عامة (قواعد تقريبية، مش مخالفات)', topic: 'الموضوع اللي الكابشن بيتكلم عنه', prompt_h: 'عايز تحليل أذكى؟', prompt_p: 'الصفحة دي بقواعد جاهزة ومبتفهمش المعنى. انسخ الطلب الجاهز والصقه في ChatGPT أو Claude أو Gemini (بحسابك المجاني) علشان يراجع الكابشن بتاعك بالظبط ويكتبلك نسخ أحسن.', copy: 'انسخ الطلب', copied: 'اتنسخ ✓', warn_prompt: 'لما تلصقه هناك، النص بيتبعت للخدمة دي حسب سياستها.', open: 'افتح', empty: 'اكتب الكابشن الأول.'
    },
    en: {
      title: 'Facebook pre-publish checker', sub: 'Paste your caption and see the risks and fixes before you post.',
      priv: 'Everything runs inside your browser. Nothing is sent to any server.',
      cap: 'Caption (Arabic or English)', sig: 'Signature hashtag (optional)', place: 'Post type', reel: 'Reel / video', feed: 'Feed post',
      ai: 'I used AI to make this content', go: 'Check', chars: function (n) { return n + ' characters'; },
      foot: 'Advisory estimate from text only: this page does not look at images or video. It is not a Facebook decision, and the real systems see things we cannot. Policies pinned on ',
      foot2: '. Open the Meta link before relying on a rule. Open source (MIT).',
      lbl: {red: 'Risk', yellow: 'Caution', green: 'OK'},
      overall: {red: 'Not ready: high-risk items found', yellow: 'Almost ready: fix the notes', green: 'Ready as far as these checks go'},
      fix: 'Fix', sugg: 'Suggestions', tags: 'Hashtags (1 to 5)', hooks: 'Hook ideas', first: 'First seconds of the video', policy: 'Policy',
      note: "This is an estimate from published policy text and rules of thumb. Facebook's real decision uses systems and your account history. Images and video are not checked here.",
      all_green: 'No notes.', none_core: 'No obvious Facebook policy problems found in this text (fixed rules only).', tips: 'General improvement tips (rules of thumb, not violations)', topic: 'Topic the caption matches', prompt_h: 'Want a smarter review?', prompt_p: 'This page uses fixed rules and does not understand meaning. Copy the ready prompt and paste it into ChatGPT, Claude or Gemini (your free account) so it reviews your exact caption and writes better versions.', copy: 'Copy prompt', copied: 'Copied ✓', warn_prompt: 'When you paste it there, the text goes to that service under its own policy.', open: 'Open', empty: 'Write a caption first.'
    }
  };
  var COLOR = {red: '#e5484d', yellow: '#f5a623', green: '#30a46c'};
  var CAT = {policy: ['سياسات فيسبوك', 'Facebook policies'], ai_label: ['الذكاء الاصطناعي', 'AI label'], best_practice: ['أفضل الممارسات', 'Best practices']};
  var lang = (localStorage.getItem('fbcheck_lang') || ((navigator.language || 'ar').toLowerCase().indexOf('ar') === 0 ? 'ar' : 'en'));
  var $ = function (id) { return document.getElementById(id); };
  var last = null;

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function setText() {
    var t = S[lang];
    document.documentElement.lang = lang; document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
    $('t_title').textContent = t.title; $('t_sub').textContent = t.sub; $('t_priv').textContent = t.priv;
    $('t_cap').textContent = t.cap; $('t_sig').textContent = t.sig; $('t_place').textContent = t.place;
    $('o_reel').textContent = t.reel; $('o_feed').textContent = t.feed; $('t_ai').textContent = t.ai; $('go').textContent = t.go;
    $('langBtn').textContent = lang === 'ar' ? 'English' : 'العربية';
    $('t_foot').textContent = t.foot + FBCheck.PACK.pinned_on + t.foot2;
    $('sig').placeholder = '#MyPage'; document.title = t.title + ' | fbcheck';
    updateCount();
  }
  function updateCount() { $('count').textContent = S[lang].chars(Array.from($('cap').value).length); }
  function card(f) {
    var t = S[lang], d = f['detail_' + lang], fx = f['fix_' + lang], bad = f.level !== 'green';
    var meta = [f.where, f.evidence].filter(Boolean).map(esc).join(' · ');
    return '<div class="item" style="border-inline-start-color:' + COLOR[f.level] + '"><div class="top"><span class="pill" style="background:' + COLOR[f.level] + '">' + t.lbl[f.level] + '</span><span class="ttl">' + esc(f['title_' + lang]) + '</span></div>' +
      (bad && d ? '<div class="detail">' + esc(d) + '</div>' : '') + (bad && fx ? '<div class="fix">' + t.fix + ': ' + esc(fx) + '</div>' : '') +
      (meta ? '<div class="meta">' + meta + '</div>' : '') +
      (bad ? '<div class="src">' + t.policy + ': <a href="' + esc(FBCheck.sourceUrl(f)) + '" target="_blank" rel="noopener">' + esc(FBCheck.policyName(f, lang)) + '</a></div>' : '') + '</div>';
  }
  function render(r) {
    var t = S[lang], c = r.level, i = lang === 'ar' ? 0 : 1;
    var lights = ['red', 'yellow', 'green'].map(function (l) { return '<span class="light" style="background:' + COLOR[l] + ';opacity:' + (l === c ? 1 : 0.18) + '"></span>'; }).join('');
    var h = '<div class="hero"><div class="lights">' + lights + '</div><div><h2 style="color:' + COLOR[c] + '">' + t.overall[c] + '</h2><div class="counts">' +
      ['red', 'yellow', 'green'].map(function (l) { return '<b style="background:' + COLOR[l] + '">' + t.lbl[l] + ' ' + r.counts[l] + '</b>'; }).join('') + '</div></div></div>';
    if (!r.items.some(function (f) { return f.category !== 'best_practice'; })) h += '<p class="notes">' + t.none_core + '</p>';
    ['policy', 'ai_label'].forEach(function (k) {
      var fs = r.items.filter(function (f) { return f.category === k; });
      if (fs.length) h += '<h3>' + CAT[k][i] + '</h3>' + fs.map(card).join('');
    });
    var tips = r.items.filter(function (f) { return f.category === 'best_practice' && f.level !== 'green'; });
    var okTips = r.items.filter(function (f) { return f.category === 'best_practice' && f.level === 'green'; });
    if (tips.length || okTips.length) h += '<details class="tips"><summary>' + t.tips + ' (' + tips.length + ')</summary>' + tips.concat(okTips).map(card).join('') + '</details>';
    if (r.suggestions) {
      h += '<div class="item" style="border-inline-start-color:#6366f1"><div class="ttl">' + t.tags + '</div><div class="detail">' + t.topic + ': ' + esc(r.suggestions.topic) + '</div><div class="tags">' + esc(r.suggestions.hashtags.join(' ')) + '</div></div>';
    }
    var prompt = FBCheck.buildPrompt($('cap').value, curOpts(), r, lang);
    h += '<div class="box promptbox"><h3 style="margin-top:0">' + t.prompt_h + '</h3><p class="detail">' + t.prompt_p + '</p><textarea id="promptText" readonly dir="auto" style="min-height:180px">' + esc(prompt) + '</textarea>' +
      '<button class="go" id="copyBtn" type="button">' + t.copy + '</button> <span class="links"><a href="https://chatgpt.com/" target="_blank" rel="noopener">' + t.open + ' ChatGPT</a> · <a href="https://claude.ai/" target="_blank" rel="noopener">' + t.open + ' Claude</a> · <a href="https://gemini.google.com/" target="_blank" rel="noopener">' + t.open + ' Gemini</a></span><p class="notes">' + t.warn_prompt + '</p></div>';
    h += '<p class="notes">' + t.note + '</p>';
    $('result').innerHTML = h;
    var cb = $('copyBtn');
    if (cb) cb.addEventListener('click', function () {
      var ta = $('promptText'), done = function () { cb.textContent = S[lang].copied; setTimeout(function () { cb.textContent = S[lang].copy; }, 2000); };
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(ta.value).then(done, function () { ta.select(); document.execCommand('copy'); done(); });
      else { ta.select(); document.execCommand('copy'); done(); }
    });
  }
  function curOpts() { return {signature: $('sig').value.trim() || null, placement: $('place').value, ai: $('ai').checked}; }
  function run() {
    if (!$('cap').value.trim()) { $('result').innerHTML = '<p class="notes">' + S[lang].empty + '</p>'; return; }
    last = FBCheck.check($('cap').value, curOpts());
    render(last);
    $('result').scrollIntoView({behavior: 'smooth', block: 'start'});
  }
  $('go').addEventListener('click', run);
  $('cap').addEventListener('input', updateCount);
  $('langBtn').addEventListener('click', function () {
    lang = lang === 'ar' ? 'en' : 'ar'; localStorage.setItem('fbcheck_lang', lang); setText(); if (last) render(last);
  });
  setText();
})();
