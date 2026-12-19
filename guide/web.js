(function () {
  var body = document.body;
  // ---- the words this script writes, in the page's language (the English guide is /guide/en/)
  var L = document.documentElement.lang === "en"
    ? { copy: "Copy", copied: "Copied", copyPrompt: "Copy the prompt", hub: "Update your kit", gloss: "Glossary: ",
        results: function (n) { return n + (n === 1 ? " result" : " results"); },
        none: "No results. Try a shorter word, or the skill's name in Arabic or English" }
    : { copy: "نسخ", copied: "تم النسخ", copyPrompt: "نسخ الطلب", hub: "حدّث حزمتك", gloss: "مسرد: ",
        results: function (n) { return n + " نتيجة"; },
        none: "لا نتائج. جرّب كلمة أقصر، أو اسم المهارة بالإنجليزية" };
  // ---- theme (light/dark), remembered when the browser allows it
  var root = document.documentElement;
  function setTheme(t) { root.setAttribute("data-theme", t); try { localStorage.setItem("phdkit-theme", t); } catch (e) {} }
  var saved = null; try { saved = localStorage.getItem("phdkit-theme"); } catch (e) {}
  setTheme(saved || (window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  document.getElementById("themeBtn").addEventListener("click", function () {
    setTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });

  // ---- save as PDF / print: the browser's own dialog, which offers "Save as PDF"
  document.querySelectorAll(".js-print").forEach(function (b) {
    b.addEventListener("click", function () { body.classList.remove("menu-open"); window.print(); });
  });

  // ---- mobile menu
  function closeMenu() { body.classList.remove("menu-open"); }
  document.getElementById("menuBtn").addEventListener("click", function () { body.classList.toggle("menu-open"); });
  document.querySelector(".scrim").addEventListener("click", closeMenu);
  document.querySelectorAll(".nav a").forEach(function (a) { a.addEventListener("click", closeMenu); });

  // ---- copy: code blocks, and the ready prompt cards (their text is in data-copy, written at build time)
  function copyText(text, b) {
    function done() { b.textContent = L.copied; b.classList.add("done"); setTimeout(function () { b.textContent = L.copy; b.classList.remove("done"); }, 1500); }
    function fallback() {
      var ta = document.createElement("textarea"); ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); done(); } catch (e) {} document.body.removeChild(ta);
    }
    if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(text).then(done, fallback); } else { fallback(); }
  }
  document.querySelectorAll("pre").forEach(function (pre) {
    var b = document.createElement("button");
    b.className = "copy"; b.type = "button"; b.textContent = L.copy;
    b.addEventListener("click", function () { copyText(pre.innerText.replace(new RegExp("^(" + L.copy + "|" + L.copied + ")\\s*"), ""), b); });
    pre.insertBefore(b, pre.firstChild);
  });
  document.querySelectorAll(".pcopy").forEach(function (b) {
    b.setAttribute("aria-label", L.copyPrompt);
    b.addEventListener("click", function () { copyText(b.getAttribute("data-copy"), b); });
  });

  // ---- the upgrade hub: on the site, confirm the latest version from version.json (only two checked values are used)
  var live = document.querySelector("[data-live]");
  if (live && window.fetch && location.protocol.indexOf("http") === 0) {
    fetch(live.getAttribute("data-live"), { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      if (!j) return;
      var v = live.querySelector('[data-v="version"]'), d = live.querySelector('[data-v="date_ar"]');
      if (typeof j.version === "string" && /^\d{1,4}\.\d{1,4}\.\d{1,4}$/.test(j.version)) v.textContent = j.version;
      if (d && typeof j.date_ar === "string" && /^[\u0600-\u06FF0-9 ]{4,30}$/.test(j.date_ar)) d.textContent = j.date_ar;
    }).catch(function () {});
  }

  // ---- scroll progress, back-to-top, active chapter
  var prog = document.querySelector(".progress"), top = document.querySelector(".totop");
  var links = {}; document.querySelectorAll(".toc a").forEach(function (a) { links[a.getAttribute("href").slice(1)] = a; });
  var chapters = Array.prototype.slice.call(document.querySelectorAll("section.chapter"));
  var lang = document.getElementById("langLink");
  function onScroll() {
    var h = document.documentElement, max = h.scrollHeight - h.clientHeight;
    prog.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + "%";
    top.classList.toggle("on", h.scrollTop > 600);
    var cur = null, y = window.innerHeight * 0.3;
    chapters.forEach(function (c) { if (c.getBoundingClientRect().top <= y) cur = c.id; });
    Object.keys(links).forEach(function (k) { links[k].classList.toggle("active", k === cur); });
    // the language link opens the other guide at the same chapter (both guides share their ids)
    if (lang) lang.href = lang.href.split("#")[0] + (cur ? "#" + cur : "");
  }
  window.addEventListener("scroll", onScroll, { passive: true }); onScroll();
  // the page can move with no scroll event (fonts loading, a jump to #chN on arrival): read the chapter afresh on click
  if (lang) lang.addEventListener("click", onScroll);
  top.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });

  // ---- instant search (فوري, not semantic): every word of the query must appear; Arabic-aware (no diacritics,
  // alef/ya/ta-marbuta variants, a leading «ال» or «وال» on a word is optional); English is case-insensitive.
  // Skill cards come first: their search words (Arabic and English) were written with them in prompts.yml.
  function norm(s) {
    return s.toLowerCase().replace(/[\u064B-\u0670\u065F\u0640]/g, "").replace(/[إأآٱ]/g, "ا")
            .replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/[٠-٩]/g, function (d) { return "٠١٢٣٤٥٦٧٨٩".indexOf(d); });
  }
  function words(q) {
    return norm(q).split(/[\s،,؛;:.?؟!«»"()\[\]\/\-]+/).filter(function (w) { return w.length > 1; }).map(function (w) {
      return w.length > 4 ? w.replace(/^(وال|بال|فال|لل|ال)/, "") : w;
    });
  }
  var index = [];
  document.querySelectorAll(".pcard").forEach(function (c) {
    var title = c.querySelector("h3").textContent, text = c.innerText.split(L.copy).join(" ");
    index.push({ el: c, card: true, title: title, text: c.querySelector(".pskill").textContent + " · " + c.querySelector(".flow").innerText.replace(/\s+/g, " "),
                 n: norm(text + " " + c.getAttribute("data-keys")) });
  });
  var hub = document.getElementById("update");
  if (hub) index.push({ el: hub, card: true, title: L.hub, text: hub.querySelector("h2").textContent,
                        n: norm(hub.innerText + " update upgrade version تحديث حدث اصدار نسخه جديده") });
  // Glossary terms (chapter 15, built from docs/guide/glossary.yml) come after the skill cards: one hit per term,
  // found from its English or its Arabic, and the hit goes to the term's own row.
  document.querySelectorAll("tr[id^='g-']").forEach(function (r) {
    var c = r.cells;
    index.push({ el: r, card: true, title: L.gloss + c[1].textContent + " · " + c[0].textContent, text: c[2].textContent,
                 n: norm(r.innerText) });
  });
  chapters.forEach(function (c) {
    var title = c.querySelector(".chapter-head h1").textContent;
    c.querySelectorAll("p, li, td, h2, h3, h4, .callout, pre, .gate div").forEach(function (el) {
      if (el.closest(".chapter-head") || el.closest("tr[id^='g-']")) return;
      if (el.tagName === "LI" && el.querySelector("p, ul, ol")) return;
      var t = el.innerText.replace(new RegExp("^" + L.copy + "\\s*"), "").trim();
      if (t) index.push({ el: el, chapter: c.id, title: title, text: t, n: norm(t) });
    });
  });
  var input = document.getElementById("q"), res = document.querySelector(".results");
  function esc(s) { return s.replace(/[&<>]/g, function (m) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;" }[m]; }); }
  function clearHits() { document.querySelectorAll("mark.hit").forEach(function (m) { m.outerHTML = m.innerHTML; }); }
  var timer = null;
  input.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(run, 60); });
  function run() {
    var ws = words(input.value.trim());
    clearHits();
    if (!ws.length) { res.classList.remove("on"); res.innerHTML = ""; return; }
    var found = index.filter(function (x) { return ws.every(function (w) { return x.n.indexOf(w) !== -1; }); });
    var cards = found.filter(function (x) { return x.card; }), rest = found.filter(function (x) { return !x.card; });
    found = cards.concat(rest);
    var html = '<div class="count">' + (found.length ? L.results(found.length) : L.none) + "</div>";
    found.slice(0, 30).forEach(function (x, i) {
      if (x.card) { html += '<a class="hitcard" href="#' + x.el.id + '" data-i="' + i + '"><b>' + esc(x.title) + "</b>" + esc(x.text.slice(0, 120)) + "</a>"; return; }
      var pos = x.n.indexOf(ws[0]), start = Math.max(0, pos - 40);
      var snip = x.text.slice(start, pos + ws[0].length + 60);
      html += '<a href="#' + x.chapter + '" data-i="' + i + '"><b>' + esc(x.title) + "</b>" + (start > 0 ? "…" : "") + esc(snip) + "…</a>";
    });
    res.innerHTML = html; res.classList.add("on");
    res.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function (ev) {
        ev.preventDefault(); closeMenu();
        var el = found[+a.getAttribute("data-i")].el;
        el.scrollIntoView({ behavior: "smooth", block: "center" });
        el.classList.add("flash"); setTimeout(function () { el.classList.remove("flash"); }, 1600);
      });
    });
  }
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement !== input) { e.preventDefault(); input.focus(); }
    if (e.key === "Escape") { input.value = ""; input.dispatchEvent(new Event("input")); closeMenu(); }
  });
})();
