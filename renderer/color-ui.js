/* YoungBooth — ⚙️ Cài đặt → Màu ảnh (màn của NHÂN VIÊN, spec 15.4).
   Chọn luồng → chọn mục đang chỉnh (Màu chuẩn hoặc một Bộ lọc) → kéo 15 thanh. Xem trước trên Ảnh mẫu hoặc Camera trực tiếp,
   dựng bằng cùng bộ máy WebGL với ảnh in (color-engine.js) nên "thấy sao in vậy". Lưu vào booth-settings.json → color[luồng].
   Dùng chung biến của app.js: state, CFG, $, esc, colorCfg, COLOR_FLOWS, FLOW_DEFS, grabRawFrame, startCamera, stopCamera… */
(function () {
  'use strict';
  if (!window.YBColor) return;
  const root = $('#color-admin');
  const PREVIEW_MAX = 1280, LIVE_MAX = 960;
  const CA = { flow: 'normal', target: 'base', drafts: {}, dirty: {}, src: 'sample', sample: null, hold: false,
    liveTimer: null, liveFaces: null, liveFaceAt: 0, startedCam: false, raf: 0, saved: false };

  const clone = (o) => JSON.parse(JSON.stringify(o || {}));
  const compact = (o) => { const r = {}; YBColor.KEYS.forEach((k) => { const v = Math.round(+((o || {})[k]) || 0); if (v) r[k] = v; }); return r; };
  const same = (a, b) => JSON.stringify(compact(a)) === JSON.stringify(compact(b));
  const flowName = (id) => (FLOW_DEFS.find((d) => d.id === id) || { name: id }).name;
  const filterDefs = (flow) => ((CFG.color && CFG.color.filters) || []).filter((f) => f.id !== 'original' && !(f.notIn || []).includes(flow));
  const preset = (id) => ((CFG.color && CFG.color.presets) || {})[id] || {};
  const draft = () => CA.drafts[CA.flow];
  const cur = () => (CA.target === 'base' ? draft().base : draft().filters[CA.target]);

  function loadDrafts() {
    COLOR_FLOWS.forEach((f) => { const c = colorCfg(f); CA.drafts[f] = { base: clone(c.base), filters: clone(c.filters), smoothDefault: c.smoothDefault, defaultFilter: c.defaultFilter }; });
    CA.dirty = {};
  }
  function shrink(src, max) {
    const k = Math.min(1, max / Math.max(src.width, src.height));
    const c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(src.width * k)); c.height = Math.max(1, Math.round(src.height * k));
    const g = c.getContext('2d'); g.imageSmoothingQuality = 'high';
    g.drawImage(src, 0, 0, c.width, c.height);
    return c;
  }
  const camOn = () => !!(state.stream || state.usingCanon);
  function grab(max) {
    try { const f = grabRawFrame(); return f && f.width && f.height ? shrink(f, max) : null; } catch (_e) { return null; }
  }
  async function ensureCam() {
    if (camOn()) return true;
    try { await startCamera(); CA.startedCam = true; } catch (_e) {}
    for (let i = 0; i < 20 && !grab(64); i++) await wait(150);   // chờ khung hình đầu
    return camOn();
  }

  // Kiểu màu đang xem: Màu chuẩn (+ bộ lọc đang chỉnh) + mịn da mặc định của luồng.
  function look() {
    const d = draft();
    return { stages: [d.base, CA.target === 'base' ? {} : d.filters[CA.target] || {}, {}], smooth: d.smoothDefault };
  }
  function paint() {
    CA.raf = 0;
    const cv = $('#ca-canvas'), src = CA.src === 'live' ? CA.liveFrame : CA.sample;
    $('#ca-empty').textContent = src ? '' : (CA.src === 'live' ? 'Chưa có hình từ camera. Kiểm tra nguồn ảnh ở Cài đặt.' : 'Chưa có ảnh mẫu. Đứng vào vị trí chụp rồi bấm "Chụp ảnh mẫu".');
    cv.style.visibility = src ? 'visible' : 'hidden';
    $('#ca-ptag').textContent = CA.hold ? 'Ảnh gốc' : (CA.src === 'live' ? 'Camera trực tiếp · đã chỉnh' : 'Ảnh mẫu · đã chỉnh');
    if (!src) return;
    let lk = look();
    if (CA.src === 'live') {   // camera trực tiếp: không chạy khử nhiễu (spec 15.3), mặt nạ da dò lại mỗi giây
      lk = { stages: lk.stages.map((s) => Object.assign({}, s, { noise: 0 })), smooth: lk.smooth };
    }
    const faces = CA.src === 'live' ? CA.liveFaces : YBColor.facesCached(src);
    const out = CA.hold ? src : YBColor.process(src, lk, faces);
    if (cv.width !== out.width || cv.height !== out.height) { cv.width = out.width; cv.height = out.height; }
    cv.getContext('2d').drawImage(out, 0, 0);
  }
  const repaint = () => { if (!CA.raf) CA.raf = requestAnimationFrame(paint); };

  function stopLive() { if (CA.liveTimer) { clearInterval(CA.liveTimer); CA.liveTimer = null; } }
  async function startLive() {
    stopLive();
    await ensureCam();
    if (CA.src !== 'live' || !root.classList.contains('show')) return;
    CA.liveTimer = setInterval(() => {
      const f = grab(LIVE_MAX);
      if (!f) return;
      CA.liveFrame = f;
      if (draft().smoothDefault && Date.now() - CA.liveFaceAt > 1000) {
        CA.liveFaceAt = Date.now();
        YBColor.faces(f).then((fc) => { CA.liveFaces = fc; });
      }
      repaint();
    }, 120);
  }
  async function snapSample() {
    if (!(await ensureCam())) { repaint(); return; }
    const f = grab(PREVIEW_MAX);
    if (!f) return;
    setSample(f);
  }
  function setSample(c) {
    CA.sample = c;
    if (c) YBColor.faces(c).then(repaint);
    repaint();
  }

  function renderTabs() {
    $('#ca-flows').innerHTML = COLOR_FLOWS.map((id) => `<button type="button" role="tab" data-flow="${id}" aria-selected="${id === CA.flow}">${esc(flowName(id))}${CA.dirty[id] ? ' •' : ''}</button>`).join('');
    $('#ca-src').innerHTML = [['sample', 'Ảnh mẫu'], ['live', 'Camera trực tiếp']].map(([id, label]) => `<button type="button" data-src="${id}" aria-selected="${id === CA.src}">${label}</button>`).join('');
    $('#ca-snap').hidden = CA.src !== 'sample';
  }
  function renderTargets() {
    const list = [['base', 'Màu chuẩn']].concat(filterDefs(CA.flow).map((f) => [f.id, 'Bộ lọc · ' + f.name]));
    if (!list.some((t) => t[0] === CA.target)) CA.target = 'base';
    const d = draft();
    $('#ca-targets').innerHTML = list.map(([id, label]) => {
      const edited = id === 'base' ? !same(d.base, {}) : !same(d.filters[id], preset(id));
      return `<button type="button" data-target="${id}" class="${id === CA.target ? 'on' : ''}">${esc(label)}${edited ? '<span class="dot"></span>' : ''}</button>`;
    }).join('');
    const label = list.find((t) => t[0] === CA.target)[1];
    $('#ca-editing').innerHTML = `Đang chỉnh: <strong>${esc(label)}</strong> · luồng ${esc(flowName(CA.flow))}`;
    $('#ca-hint').textContent = CA.target === 'base'
      ? 'Màu chuẩn áp cho mọi ảnh của luồng này, trước bộ lọc khách chọn. Dùng để bù ánh đèn của địa điểm.'
      : 'Bộ lọc này cộng thêm lên Màu chuẩn khi khách chọn nó ở tab Bộ lọc.';
    $('#ca-smooth').innerHTML = ['Tắt', 'Nhẹ', 'Vừa'].map((n, i) => `<button type="button" data-smooth="${i}" class="${i === d.smoothDefault ? 'on' : ''}">${n}</button>`).join('');
    // Bộ lọc chọn sẵn đầu lượt (Gốc + các bộ lọc khách thấy ở luồng này)
    const dfs = [['original', 'Gốc']].concat(filterDefs(CA.flow).map((f) => [f.id, f.name]));
    const dfOn = dfs.some((x) => x[0] === d.defaultFilter) ? d.defaultFilter : 'original';
    $('#ca-deffilter').innerHTML = dfs.map(([id, n]) => `<button type="button" data-deffilter="${id}" class="${id === dfOn ? 'on' : ''}">${esc(n)}</button>`).join('');
    $('#ca-save .lbl').textContent = CA.saved && !CA.dirty[CA.flow] ? 'Đã lưu' : 'Lưu cho ' + flowName(CA.flow);
  }
  function renderSliders() {
    const v = cur() || {};
    $('#ca-sliders').innerHTML = YBColor.GROUPS.map(([title, items]) =>
      `<section class="ca-group"><div class="overline">${title}</div>` + items.map(([k, label, min, max]) => {
        const x = Math.round(+v[k] || 0);
        return `<label class="ca-sl"><span class="top"><span>${label}</span><span class="val${x ? ' set' : ''}" data-val="${k}">${(x > 0 ? '+' : '') + x}</span></span>` +
          `<input type="range" min="${min}" max="${max}" step="1" value="${x}" data-key="${k}" aria-label="${label}"></label>`;
      }).join('') + '</section>').join('');
  }
  function renderAll() { renderTabs(); renderTargets(); renderSliders(); repaint(); }
  function touch() { CA.dirty[CA.flow] = true; CA.saved = false; renderTabs(); renderTargets(); repaint(); }
  function setVal(k, x) {
    const v = cur();
    if (x) v[k] = x; else delete v[k];
    const el = root.querySelector(`[data-val="${k}"]`);
    if (el) { el.textContent = (x > 0 ? '+' : '') + x; el.classList.toggle('set', !!x); }
    touch();
  }

  // ---- sự kiện ----
  $('#ca-flows').addEventListener('click', (e) => { const b = e.target.closest('[data-flow]'); if (!b) return; CA.flow = b.dataset.flow; CA.saved = false; renderAll(); });
  $('#ca-src').addEventListener('click', (e) => {
    const b = e.target.closest('[data-src]');
    if (!b || b.dataset.src === CA.src) return;
    CA.src = b.dataset.src;
    renderTabs();
    if (CA.src === 'live') startLive(); else { stopLive(); if (!CA.sample) snapSample(); }
    repaint();
  });
  $('#ca-targets').addEventListener('click', (e) => { const b = e.target.closest('[data-target]'); if (!b) return; CA.target = b.dataset.target; renderTargets(); renderSliders(); repaint(); });
  $('#ca-smooth').addEventListener('click', (e) => { const b = e.target.closest('[data-smooth]'); if (!b) return; draft().smoothDefault = +b.dataset.smooth; touch(); });
  $('#ca-deffilter').addEventListener('click', (e) => { const b = e.target.closest('[data-deffilter]'); if (!b) return; draft().defaultFilter = b.dataset.deffilter; touch(); });
  $('#ca-sliders').addEventListener('input', (e) => { const k = e.target.dataset && e.target.dataset.key; if (k) setVal(k, +e.target.value); });
  $('#ca-sliders').addEventListener('dblclick', (e) => { const k = e.target.dataset && e.target.dataset.key; if (!k) return; e.target.value = 0; setVal(k, 0); });
  $('#ca-snap').addEventListener('click', snapSample);
  const hold = (on) => { if (CA.hold !== on) { CA.hold = on; repaint(); } };
  $('#ca-hold').addEventListener('pointerdown', (e) => { try { e.currentTarget.setPointerCapture(e.pointerId); } catch (_e) {} hold(true); });
  ['pointerup', 'pointercancel', 'pointerleave'].forEach((t) => $('#ca-hold').addEventListener(t, () => hold(false)));
  $('#ca-reset').addEventListener('click', () => {   // Về gốc: xoá mục đang chỉnh (Màu chuẩn → 0; bộ lọc → giá trị gốc của bộ lọc)
    if (CA.target === 'base') draft().base = {}; else draft().filters[CA.target] = clone(preset(CA.target));
    renderSliders(); touch();
  });
  $('#ca-save').addEventListener('click', async () => {
    const d = draft(), filters = {};
    // chỉ lưu bộ lọc đã chỉnh khác giá trị gốc → bộ lọc chưa đụng tới vẫn theo config.js
    Object.keys(d.filters).forEach((id) => { if (!same(d.filters[id], preset(id))) filters[id] = compact(d.filters[id]); });
    try {
      const r = await window.booth.setColor(CA.flow, { base: compact(d.base), filters, smoothDefault: d.smoothDefault, defaultFilter: d.defaultFilter || 'original' });
      if (!r || !r.ok) throw new Error((r && r.reason) || 'không lưu được');
      state.settings = r.settings;
      CA.dirty[CA.flow] = false; CA.saved = true;
      state.framePreviews = {}; state.sessionAnim = null;
      renderTabs(); renderTargets();
    } catch (err) { alert('Chưa lưu được màu ảnh: ' + err.message); }
  });
  async function close() {
    if (Object.values(CA.dirty).some(Boolean) && !(await askConfirm('Có thay đổi chưa lưu. Đóng và bỏ các thay đổi này?'))) return;
    stopLive();
    root.classList.remove('show');
    if (CA.startedCam && _screen === 'home') { try { await stopCamera(); } catch (_e) {} }
    CA.startedCam = false; CA.liveFrame = null;
    if (_screen === 'decor') { renderDecorFilters(); renderDecorPreview(); renderDecorFrames(); }
  }
  $('#ca-close').addEventListener('click', close);

  async function open() {
    try { state.settings = await window.booth.getSettings(); } catch (_e) {}
    loadDrafts();
    CA.flow = colorFlowId(); CA.target = 'base'; CA.src = 'sample'; CA.saved = false; CA.hold = false;
    $('#settings-modal').classList.remove('show');
    root.classList.add('show');
    renderAll();
    // Ảnh mẫu: ảnh khách vừa chụp (nếu đang giữa lượt) → không thì chụp 1 tấm từ camera.
    const last = (state.rawFrames && state.rawFrames[0]) || (state.captured && state.captured[state.captured.length - 1]);
    if (last && last.width) setSample(shrink(last, PREVIEW_MAX)); else if (!CA.sample) snapSample();
  }
  $('#btn-color-admin').addEventListener('click', open);

  // Nạp sẵn bộ dò khuôn mặt (mịn da) sau khi app lên hình — lần dò đầu không phải chờ.
  if (state.beauty) setTimeout(() => { YBColor.preload(); }, 2500);
})();
