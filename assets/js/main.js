(function () {
  var root = document.documentElement;
  // theme
  var tt = document.querySelector('.theme-toggle');
  if (tt) tt.addEventListener('click', function () {
    var t = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', t); localStorage.setItem('theme', t);
  });
  // mobile nav
  var nt = document.querySelector('.nav-toggle'), nav = document.querySelector('.site-nav');
  if (nt) nt.addEventListener('click', function () {
    var o = nav.classList.toggle('open'); nt.setAttribute('aria-expanded', o);
  });
  // reading progress
  var bar = document.querySelector('.progress');
  if (bar) {
    var upd = function () {
      var h = document.documentElement.scrollHeight - innerHeight;
      bar.style.width = (h > 0 ? scrollY / h * 100 : 0) + '%';
    };
    addEventListener('scroll', upd, { passive: true }); upd();
  }
  // copy link
  var cl = document.querySelector('.copy-link');
  if (cl) cl.addEventListener('click', function () {
    navigator.clipboard.writeText(location.href).then(function () { cl.textContent = 'Copied!'; setTimeout(function () { cl.textContent = 'Copy link'; }, 1800); });
  });
  // archive filters
  var ft = document.getElementById('filter-text');
  if (ft) {
    var author = new URLSearchParams(location.search).get('author') || '';
    var btns = document.querySelectorAll('.seg button');
    var apply = function () {
      var q = ft.value.trim().toLowerCase(), shown = 0;
      document.querySelectorAll('.filter-item').forEach(function (el) {
        var ok = (!author || el.dataset.author === author) && (!q || el.dataset.text.indexOf(q) > -1);
        el.hidden = !ok; if (ok) shown++;
      });
      document.querySelectorAll('[data-year]').forEach(function (y) {
        y.hidden = !y.querySelector('.filter-item:not([hidden])');
      });
      document.querySelector('.empty').hidden = shown > 0;
      btns.forEach(function (b) { b.classList.toggle('on', b.dataset.author === author); });
    };
    btns.forEach(function (b) { b.addEventListener('click', function () {
      author = b.dataset.author;
      var u = new URL(location); author ? u.searchParams.set('author', author) : u.searchParams.delete('author');
      history.replaceState(null, '', u); apply();
    }); });
    ft.addEventListener('input', apply); apply();
  }
  // search
  var ov = document.querySelector('.search-overlay'), si = document.getElementById('search-input'),
      sr = document.getElementById('search-results'), idx = null, sel = -1;
  function openS() { ov.hidden = false; si.focus(); if (!idx) fetch(window.SEARCH_URL).then(function (r) { return r.json(); }).then(function (d) { idx = d; run(); }); }
  function closeS() { ov.hidden = true; }
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function run() {
    if (!idx) return;
    var q = si.value.trim().toLowerCase(); sel = -1;
    if (!q) { sr.innerHTML = ''; return; }
    var terms = q.split(/\s+/);
    var res = idx.map(function (p) {
      var t = p.title.toLowerCase(), body = (p.text + ' ' + p.tags.join(' ')).toLowerCase(), s = 0;
      for (var i = 0; i < terms.length; i++) {
        var w = terms[i], inT = t.indexOf(w) > -1, inB = body.indexOf(w) > -1;
        if (!inT && !inB) return null; s += (inT ? 10 : 0) + (inB ? 1 : 0);
      }
      return { p: p, s: s };
    }).filter(Boolean).sort(function (a, b) { return b.s - a.s; }).slice(0, 8);
    sr.innerHTML = res.length ? res.map(function (r) {
      return '<li><a href="' + r.p.url + '"><b>' + esc(r.p.title) + '</b><small>' + esc(r.p.author) + ' · ' + r.p.date + '</small></a></li>';
    }).join('') : '<li class="muted" style="padding:12px">No matches.</li>';
  }
  document.querySelectorAll('.search-open').forEach(function (b) { b.addEventListener('click', openS); });
  if (ov) {
    ov.addEventListener('click', function (e) { if (e.target === ov) closeS(); });
    si.addEventListener('input', run);
    document.addEventListener('keydown', function (e) {
      if (e.key === '/' && ov.hidden && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); openS(); }
      else if (e.key === 'Escape' && !ov.hidden) closeS();
      else if (!ov.hidden && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) {
        var as = sr.querySelectorAll('a'); if (!as.length) return; e.preventDefault();
        sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + as.length) % as.length;
        as.forEach(function (a, i) { a.classList.toggle('sel', i === sel); });
      } else if (!ov.hidden && e.key === 'Enter' && sel > -1) { sr.querySelectorAll('a')[sel].click(); }
    });
  }
})();
