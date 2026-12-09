// In-page crawler for moon.vn (paste into the moon.vn tab's JS context; needs crawler/receiver.py running).
// Reads lesson text via Flutter's accessibility (semantics) tree, scrolls to load lazy content,
// logs question images, and POSTs each lesson to http://127.0.0.1:8765/save.
// Start: window.__crawl()            (all exercise + vocabulary lessons, skips ones already saved)
//        window.__crawl([id, ...])   (only these lesson ids)
// Stop:  window.__state.stop = true   Progress: window.__state
(async () => {
  const COURSES = [20834107, 23805920];
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));

  // --- auth token (FlutterSecureStorage: AES-GCM, key in localStorage) ---
  if (!window.__tok) {
    const [iv, ct] = localStorage.getItem('FlutterSecureStorage.access_token').split('.');
    const key = await crypto.subtle.importKey('raw', b64(localStorage.getItem('FlutterSecureStorage')), { name: 'AES-GCM' }, false, ['decrypt']);
    window.__tok = new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(iv) }, key, b64(ct))).replace(/^"|"$/g, '');
  }
  const api = async u => JSON.parse(await (await fetch(u, { headers: { Authorization: 'Bearer ' + window.__tok } })).text());

  // --- outline ---
  if (!window.__outline) {
    window.__outline = {};
    for (const C of COURSES) {
      const cd = await api('https://courseapi.moon.vn/api/Course/CourseDetail/' + C);
      const items = [];
      for (const g of cd.groupList) {
        await sleep(800);
        for (const x of await api('https://courseapi.moon.vn/api/Course/LessonInGroup/' + g.id)) {
          if (x.moduleName === 'panel') for (const y of x.lessonsInPanel || []) items.push({ id: y.id, name: y.name, mod: y.moduleName, view: y.contentViewTypeLMS, group_id: g.id, group_name: g.name, panel_id: x.id, panel_name: x.name });
          else items.push({ id: x.id, name: x.name, mod: x.moduleName, view: x.contentViewTypeLMS, group_id: g.id, group_name: g.name, panel_id: null, panel_name: null });
        }
      }
      window.__outline[C] = { name: cd.name, items };
    }
  }

  let userName = '';
  try { userName = JSON.parse(localStorage.getItem('flutter.nameUser')); } catch (e) { userName = (localStorage.getItem('flutter.nameUser') || '').replace(/^"|"$/g, ''); }

  // --- image log (the app clears the resource buffer, so observe live) ---
  window.__imgLog = [];
  if (window.__imgObs) window.__imgObs.disconnect();
  window.__imgObs = new PerformanceObserver(l => { for (const e of l.getEntries()) if (/asset\.moon\.vn\/.*\.(png|jpe?g|gif|webp|svg)/i.test(e.name) && !/avatar|\/small\//i.test(e.name)) window.__imgLog.push(e.name); });
  window.__imgObs.observe({ type: 'resource', buffered: false });

  const host = () => document.querySelector('flt-semantics-host');
  const hostText = () => { const h = host(); return h ? h.innerText : ''; };
  const isLeaf = n => ![...n.children].some(c => c.tagName === 'FLT-SEMANTICS-CONTAINER' || c.tagName === 'FLT-SEMANTICS');
  const own = n => { const l = n.getAttribute('aria-label'); if (l) return l; let s = ''; for (const c of n.childNodes) if (c.nodeType === 3 || c.tagName === 'SPAN') s += c.textContent; return s.trim(); };
  const mainScroller = () => { const h = host(); if (!h) return null; return [...h.querySelectorAll('flt-semantics')].filter(n => /(auto|scroll)/.test(getComputedStyle(n).overflowY) && n.scrollHeight > n.clientHeight + 5).sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0] || null; };
  const visibleQ = () => { const nums = []; for (const n of host().querySelectorAll('flt-semantics')) { if (!isLeaf(n) || n.getAttribute('role') === 'button') continue; const m = (n.innerText || '').trim().match(/^(\d{1,3})\.(\s|$)/); if (m) { const r = n.getBoundingClientRect(); if (r.bottom > 0 && r.top < innerHeight) nums.push(+m[1]); } } return nums.length ? [Math.min(...nums), Math.max(...nums)] : null; };

  async function scrollCollect(mode) {
    const seen = new Map(); const images = []; const seenImg = new Set();
    const collect = () => {
      for (const n of host().querySelectorAll('flt-semantics')) {
        let t; if (mode === 'own') t = own(n); else { if (!isLeaf(n)) continue; t = (n.innerText || n.getAttribute('aria-label') || '').trim(); }
        if (!t || t === userName) continue;
        const k = (mode === 'own' ? '' : n.id + '|') + t;
        if (!seen.has(k)) { const o = { t }; const r = n.getAttribute('role'); if (r) o.r = r; seen.set(k, o); }
      }
      const vq = mode === 'own' ? null : visibleQ();
      for (const u of window.__imgLog.splice(0)) if (!seenImg.has(u)) { seenImg.add(u); images.push({ url: u, visibleQ: vq, afterNode: seen.size }); }
    };
    const m0 = mainScroller(); if (m0) { m0.scrollTop = 0; await sleep(800); }
    collect();
    for (let i = 0; i < 400; i++) { await whileHidden(); const m = mainScroller(); if (!m) break; const b = m.scrollTop; m.scrollTop = b + m.clientHeight * 0.8; await sleep(700); collect(); const m2 = mainScroller(); if (!m2 || m2.scrollTop <= b + 2) break; }
    await sleep(500); collect();
    return { nodes: [...seen.values()], images };
  }
  const go = path => { history.pushState({}, '', path); window.dispatchEvent(new PopStateEvent('popstate', { state: history.state })); };
  // after a page reload the semantics host exists but stays empty until the placeholder is clicked
  async function ensureSemantics() { const p = document.querySelector('flt-semantics-placeholder'); const h = host(); if (p && (!h || !h.childElementCount)) { p.click(); await sleep(1500); } }
  // Flutter only repaints (and refreshes the semantics tree) while the tab is visible.
  async function whileHidden() {
    if (!document.hidden) return 0;
    const t0 = Date.now(); window.__state.paused = true;
    while (document.hidden) await sleep(1000);
    window.__state.paused = false; window.__state.pausedMs = (window.__state.pausedMs || 0) + Date.now() - t0;
    await sleep(2000);
    return Date.now() - t0;
  }
  async function waitStable(prev, timeout = 40000) {
    let t0 = Date.now(); let last = '', since = Date.now();
    while (Date.now() - t0 < timeout) {
      const paused = await whileHidden(); if (paused) { t0 += paused; since = Date.now(); }
      await ensureSemantics(); const t = hostText();
      if (t !== last) { last = t; since = Date.now(); } else if (t.length > 40 && t !== prev && Date.now() - since > 2000) return t;
      await sleep(500);
    }
    return null;
  }

  window.__state = { running: false, done: 0, skipped: 0, failed: [], warnings: [], current: null, total: 0, stop: false };
  window.__crawl = async function (onlyIds) {
    const S = window.__state = { running: true, done: 0, skipped: 0, failed: [], warnings: [], current: null, total: 0, stop: false, startedAt: new Date().toISOString() };
    const queue = [];
    for (const C of COURSES) for (const it of window.__outline[C].items)
      if ((it.view === 'test-block-key' || it.view === 'vocabulary') && (!onlyIds || onlyIds.includes(it.id))) queue.push({ C, cname: window.__outline[C].name, ...it });
    S.total = queue.length;
    for (const it of queue) {
      if (S.stop) break; S.current = it.id + ' ' + it.name;
      await whileHidden();
      try {
        const ex = await (await fetch(`http://127.0.0.1:8765/exists?course=${it.C}&lesson=${it.id}`)).json();
        if (ex.exists) { S.skipped++; continue; }
        const isVocab = it.view === 'vocabulary';
        const path = `/khoa-hoc/${it.C}/${isVocab ? 'tu-vung' : 'block-key'}/${it.id}`;
        // vocab -> vocab navigation doesn't rebuild the page, so pass through the course page first
        if (location.pathname === path || isVocab) { go(`/khoa-hoc/${it.C}`); await sleep(5000); }
        const prev = hostText();
        window.__imgLog.length = 0;
        go(path);
        let txt = await waitStable(prev);
        // exercise pages render the passage first and the questions a bit later: wait for answers
        if (txt && !isVocab && !/Đáp án|Vị trí|không tìm thấy nội dung|Bài thi chưa mở/.test(txt)) {
          for (let w = 0; w < 30 && !/Đáp án|Vị trí/.test(hostText()); w++) { await whileHidden(); await sleep(1000); }
          txt = await waitStable('', 15000) || hostText();
        }
        if (!txt || location.pathname !== path) { S.failed.push({ id: it.id, name: it.name, why: txt ? 'redirected to ' + location.pathname : 'timeout' }); await sleep(3000); continue; }
        let status = 'ok', res;
        if (/không tìm thấy nội dung|Bài thi chưa mở/.test(txt)) status = 'unavailable';
        if (isVocab && status === 'ok') {
          const btn = [...host().querySelectorAll('flt-semantics[role=button]')].find(n => own(n) === 'Bảng từ');
          if (btn) { btn.click(); await waitStable(txt, 15000); }
          res = await scrollCollect('own');
        } else res = status === 'ok' ? await scrollCollect('leaf') : { nodes: [{ t: txt }], images: [] };
        const nodes = res.nodes;
        let keyCount = 0, qCount = 0;
        if (!isVocab) { keyCount = nodes.filter(n => n.r === 'button' && /^\d+\.\s*[A-H]$/.test(n.t)).length; qCount = nodes.filter(n => /^Đáp án\b/.test(n.t)).length; }
        else { qCount = nodes.filter(n => /^\d+\.\s/.test(n.t)).length; const m = (nodes.map(n => n.t).join('\n').match(/Đang học \((\d+)\)/) || [])[1]; keyCount = m ? +m : 0; }
        if (status === 'ok' && !qCount) S.warnings.push({ id: it.id, name: it.name, note: 'no items found' });
        if (status !== 'ok') S.warnings.push({ id: it.id, name: it.name, note: status });
        const payload = { course_id: it.C, course_name: it.cname, lesson_id: it.id, lesson_name: it.name, lesson_module: it.mod || it.view, lesson_view: it.view,
          group_id: it.group_id, group_name: it.group_name, panel_id: it.panel_id, panel_name: it.panel_name, url: location.href,
          captured_at: new Date().toISOString(), capture_method: isVocab ? 'semantics-own-scroll' : 'semantics-leaf-scroll', status, qCount, keyCount, nodes, images: res.images };
        const r = await fetch('http://127.0.0.1:8765/save', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
        if (!r.ok) S.failed.push({ id: it.id, name: it.name, why: 'save ' + r.status }); else S.done++;
      } catch (e) { S.failed.push({ id: it.id, name: it.name, why: String(e) }); }
      await sleep(3000 + Math.random() * 2000);
    }
    S.running = false; S.finishedAt = new Date().toISOString();
  };
})();
