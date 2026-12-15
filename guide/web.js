(function () {
  var body = document.body;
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

  // ---- copy buttons on code blocks
  document.querySelectorAll("pre").forEach(function (pre) {
    var b = document.createElement("button");
    b.className = "copy"; b.type = "button"; b.textContent = "نسخ";
    b.addEventListener("click", function () {
      var text = pre.innerText.replace(/^نسخ\s*|^تم النسخ\s*/, "");
      function done() { b.textContent = "تم النسخ"; setTimeout(function () { b.textContent = "نسخ"; }, 1500); }
      if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(text).then(done, fallback); } else { fallback(); }
      function fallback() {
        var ta = document.createElement("textarea"); ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
        document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); done(); } catch (e) {} document.body.removeChild(ta);
      }
    });
    pre.insertBefore(b, pre.firstChild);
  });

  // ---- scroll progress, back-to-top, active chapter
  var prog = document.querySelector(".progress"), top = document.querySelector(".totop");
  var links = {}; document.querySelectorAll(".toc a").forEach(function (a) { links[a.getAttribute("href").slice(1)] = a; });
  var chapters = Array.prototype.slice.call(document.querySelectorAll("section.chapter"));
  function onScroll() {
    var h = document.documentElement, max = h.scrollHeight - h.clientHeight;
    prog.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + "%";
    top.classList.toggle("on", h.scrollTop > 600);
    var cur = null, y = window.innerHeight * 0.3;
    chapters.forEach(function (c) { if (c.getBoundingClientRect().top <= y) cur = c.id; });
    Object.keys(links).forEach(function (k) { links[k].classList.toggle("active", k === cur); });
  }
  window.addEventListener("scroll", onScroll, { passive: true }); onScroll();
  top.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });

  // ---- search (Arabic-aware: ignores diacritics and alef/ya/ta-marbuta variants)
  function norm(s) {
    return s.toLowerCase().replace(/[ً-ٰٟـ]/g, "").replace(/[إأآٱ]/g, "ا")
            .replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/[٠-٩]/g, function (d) { return "٠١٢٣٤٥٦٧٨٩".indexOf(d); });
  }
  var index = [];
  chapters.forEach(function (c) {
    var title = c.querySelector(".chapter-head h1").textContent;
    c.querySelectorAll("p, li, td, h2, h3, h4, .callout, pre, .gate div").forEach(function (el) {
      if (el.closest(".chapter-head")) return;
      if (el.tagName === "LI" && el.querySelector("p, ul, ol")) return;
      var t = el.innerText.replace(/^نسخ\s*/, "").trim();
      if (t) index.push({ el: el, chapter: c.id, title: title, text: t, n: norm(t) });
    });
  });
  var input = document.getElementById("q"), res = document.querySelector(".results");
  function esc(s) { return s.replace(/[&<>]/g, function (m) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;" }[m]; }); }
  function clearHits() { document.querySelectorAll("mark.hit").forEach(function (m) { m.outerHTML = m.innerHTML; }); }
  input.addEventListener("input", function () {
    var q = norm(input.value.trim());
    clearHits();
    if (q.length < 2) { res.classList.remove("on"); res.innerHTML = ""; return; }
    var found = index.filter(function (x) { return x.n.indexOf(q) !== -1; });
    var html = '<div class="count">' + (found.length ? found.length + " نتيجة" : "لا نتائج") + "</div>";
    found.slice(0, 30).forEach(function (x, i) {
      var pos = x.n.indexOf(q), start = Math.max(0, pos - 40);
      var snip = x.text.slice(start, pos + q.length + 60);
      html += '<a href="#' + x.chapter + '" data-i="' + i + '"><b>' + esc(x.title) + "</b>" + (start > 0 ? "…" : "") + esc(snip) + "…</a>";
    });
    res.innerHTML = html; res.classList.add("on");
    res.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function (ev) {
        ev.preventDefault(); closeMenu();
        var el = found[+a.getAttribute("data-i")].el;
        el.scrollIntoView({ behavior: "smooth", block: "center" });
        el.style.transition = "background .3s"; var old = el.style.background;
        el.style.background = "#FFE58A55"; setTimeout(function () { el.style.background = old; }, 1600);
      });
    });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement !== input) { e.preventDefault(); input.focus(); }
    if (e.key === "Escape") { input.value = ""; input.dispatchEvent(new Event("input")); closeMenu(); }
  });
})();
