/* ================= Young Booth — renderer logic ================= */
const CFG = window.BOOTH_CONFIG;

// ---- apply brand colors to CSS vars ----
document.documentElement.style.setProperty('--accent1', CFG.brand.accent1);
document.documentElement.style.setProperty('--accent2', CFG.brand.accent2);
if (CFG.brand.accent3) document.documentElement.style.setProperty('--accent3', CFG.brand.accent3);
// Logo thật ở màn chờ: ưu tiên C:\YoungBooth-Frames\logo-man-hinh.png (nền trong suốt, cắt sát chữ — lấp đầy khung trắng),
// thiếu → logo.png (bản dùng cho bản in, có sẵn nền be bo góc); thiếu cả 2 → ẩn ảnh. logo.png giữ nguyên vì bản in đặt theo tỉ lệ 354×113.
{ const lg = document.getElementById('home-logo');
  if (lg) lg.addEventListener('error', () => { if (!/\/logo\.png$/.test(lg.src)) lg.src = 'file:///C:/YoungBooth-Frames/logo.png'; else lg.style.display = 'none'; }); }

// Hộp thông báo theo giao diện app, thay cho alert() mặc định của Windows (không chặn luồng).
(function setupNotice() {
  const modal = document.getElementById('notice-modal'), text = document.getElementById('notice-text');
  if (!modal || !text) return;
  const queue = [];
  const next = () => { if (!queue.length) { modal.classList.remove('show'); return; } text.textContent = queue.shift(); modal.classList.add('show'); };
  document.getElementById('notice-ok').addEventListener('click', next);
  window.alert = (msg) => { queue.push(String(msg == null ? '' : msg)); if (!modal.classList.contains('show')) next(); };
})();

// Đổi chữ trên nút có icon: chỉ đổi phần .lbl, giữ nguyên icon.
function setLbl(btn, text) {
  if (!btn) return;
  const l = btn.querySelector('.lbl');
  if (l) l.textContent = text; else btn.textContent = text;
}

// ---- state ----
// Máy mới: nạp cài đặt riêng (máy in, khổ in, nguồn ảnh, chữ trên khung…) mang theo trong booth-settings.json.
// Chỉ nạp 1 lần cho mỗi bản cài đặt (id); sau đó chỉnh trên máy này được giữ nguyên.
const LOCAL_KEYS = ['booth.print', 'booth.source', 'booth.brand', 'booth.frameText', 'booth.frameTextV', 'booth.frameGroups', 'booth.frameHidden'];
(function seedLocalSettings() {
  try {
    const seed = window.booth.localSeed && window.booth.localSeed();
    if (!seed || !seed.id || !seed.data || localStorage.getItem('booth.localSeedId') === seed.id) return;
    for (const k of LOCAL_KEYS) if (typeof seed.data[k] === 'string') localStorage.setItem(k, seed.data[k]);
    localStorage.setItem('booth.localSeedId', seed.id);
  } catch (_e) {}
})();
// Sao cài đặt riêng của máy vào booth-settings.json (lúc mở app + mỗi lần Lưu Cài đặt).
function snapshotLocalSettings() {
  try {
    if (!window.booth.saveLocal) return;
    const data = {};
    for (const k of LOCAL_KEYS) { const v = localStorage.getItem(k); if (v != null) data[k] = v; }
    window.booth.saveLocal(data).then((r) => { if (r && r.id) localStorage.setItem('booth.localSeedId', r.id); }).catch(() => {});
  } catch (_e) {}
}
function loadSource() {
  try { return localStorage.getItem('booth.source') || (CFG.camera && CFG.camera.source) || 'webcam'; }
  catch { return (CFG.camera && CFG.camera.source) || 'webcam'; }
}
const state = {
  mode: null,          // current mode object
  filter: ((CFG.color && CFG.color.filters) || [])[0] || { id: 'original', name: 'Gốc' }, // chip bộ lọc đang chọn { id, name }
  adj: null,           // chỉnh nhanh của khách { b: Sáng, w: Ấm, m: Mịn da } (null = mặc định của luồng)
  rawFrames: [],       // array of raw (unfiltered) canvases
  stream: null,
  lastOutput: null,    // { dataUrl, kind }
  busy: false,
  source: loadSource(),// 'webcam' | 'canon' — chosen in the UI, remembered
  webcamDeviceId: null,// selected webcam (when several)
  usingCanon: false,   // true once a Canon camera is live
  canonUnsub: null,    // unsubscribe fn for live-view frames
  frameId: null,       // khung khách chọn ở màn Trang trí (null = khung mặc định của kiểu chụp)
  framePreviews: {},   // ô khung thu nhỏ theo khung + bộ lọc trong lượt hiện tại
  stickers: [],        // sticker đã dán: [{ src, x, y, w, rot }] theo tỉ lệ tờ in
};
try { state.webcamDeviceId = localStorage.getItem('booth.webcamId') || null; } catch {}

// Print settings: config defaults, overridden by what the user saved in the UI.
const PRINT_CFG_VERSION = 8; // tăng số này khi đổi mặc định in → xoá cài cũ của máy
function loadPrintCfg() {
  const def = Object.assign({ printerName: '', stripPrinterName: '', copies: 1, silent: true, stripDoubleOn4x6: true, paper: 'auto', rotate: false, __v: PRINT_CFG_VERSION }, CFG.print || {});
  try {
    const saved = JSON.parse(localStorage.getItem('booth.print') || '{}');
    if (saved.__v !== PRINT_CFG_VERSION) {
      // Cài cũ (khác phiên bản) → dựng lại theo mặc định mới, chỉ giữ tên máy in đã chọn.
      const fresh = Object.assign({}, def, {
        printerName: saved.printerName || '',
        stripPrinterName: saved.stripPrinterName || '',
        __v: PRINT_CFG_VERSION,
      });
      try { localStorage.setItem('booth.print', JSON.stringify(fresh)); } catch {}
      return fresh;
    }
    return Object.assign(def, saved);
  } catch { return def; }
}
state.printCfg = loadPrintCfg();
state.beauty = !!(CFG.beauty && CFG.beauty.enabled);
try { state.brandOverride = JSON.parse(localStorage.getItem('booth.brand') || '{}'); } catch { state.brandOverride = {}; }

// ---- element refs ----
const $ = (sel) => document.querySelector(sel);
const screens = {
  home: $('#screen-home'),
  mode: $('#screen-mode'),
  pay: $('#screen-pay'),
  capture: $('#screen-capture'),
  select: $('#screen-select'),
  decor: $('#screen-decor'),
  processing: $('#screen-processing'),
  print: $('#screen-print'),
};
const video = $('#video');
const liveImg = $('#live-img');
const videoWrap = $('#cam-frame');   // khung camera (spec mục 5) — dời qua lại giữa màn Chụp và hộp thoại Chụp lại
const countdownEl = $('#countdown');
const flashEl = $('#flash');
const shotProgress = $('#shot-progress');

// ---- navigation (spec mục 3) ----
// Màn hình → bước trên StepBar 5 bước (Chọn kiểu · Chụp · Chọn ảnh · Trang trí · In). 0 = ẩn thanh trên.
const STEP_OF = { home: 0, mode: 1, pay: 1, capture: 2, select: 3, decor: 4, print: 5 };
let _screen = 'home';
function setStep(n) {
  const bar = document.getElementById('stepbar');
  if (!bar) return;
  bar.querySelectorAll('.step').forEach((el) => {
    const k = +el.dataset.step;
    el.classList.toggle('done', k < n);
    el.classList.toggle('now', k === n);
    el.querySelector('.dot').innerHTML = k < n ? '<svg><use href="#i-check"/></svg>' : String(k);
  });
}
function show(name) {
  Object.values(screens).forEach((s) => s.classList.remove('active'));
  screens[name].classList.add('active');
  _screen = name;
  const tb = $('#topbar');
  if (name in STEP_OF) setStep(STEP_OF[name]);   // 'processing' giữ nguyên bước hiện tại
  tb.classList.toggle('show', name !== 'home');
  // Màn In: chỉ StepBar. Đang xử lý: ẩn Quay lại / Huỷ để không cắt ngang lúc ghép ảnh.
  $('#tb-back').hidden = name === 'print' || name === 'processing';
  $('#tb-cancel').hidden = name === 'print' || name === 'processing';
}
// Sự kiện chỉ có 1 kiểu → bỏ màn Chọn kiểu (Quay lại ở màn Chụp về thẳng màn chờ).
const skipModeScreen = () => !!state.flow && flowModes().length === 1;
function goBack() {
  if (state.retaking) return;
  switch (_screen) {
    case 'mode': if (state.flowId === 'photoid') photoIdBack(); else goHome(); break;
    case 'pay': stopPayPoll(); show('mode'); break;
    case 'capture':
      if (state.busy) abortRun();
      if (!skipModeScreen()) { buildModeGrid(); show('mode'); } else goHome();
      break;
    case 'select': openCaptureScreen(); break;
    case 'decor': openSelectScreen(); break;
    default: break;
  }
}
$('#tb-back').addEventListener('click', goBack);
$('#tb-cancel').addEventListener('click', () => goHome());
// Mã lượt đang chạy: Huỷ / Quay lại giữa lúc đếm ngược → loạt chụp đang chạy tự dừng, không bấm màn trập nữa.
state.runId = 0;
function abortRun() { state.runId++; state.busy = false; countdownEl.classList.remove('show'); countdownEl.textContent = ''; }

// ---- camera (source-aware: webcam OR Canon EDSDK) ----
async function startCamera() {
  if (state.source === 'canon') {
    const ok = await startCanon();
    if (ok) return;
    // fall back to webcam so the booth still works
  }
  await startWebcam();
}

async function startWebcam() {
  state.usingCanon = false;
  liveImg.style.display = 'none';
  video.style.display = 'block';
  if (state.stream) return;
  try {
    // Chưa chọn camera (hoặc đang trỏ vào camera ảo) → tự chọn camera thật; để Windows tự chọn hay ra camera ảo (hình đen).
    const cams = await listWebcams(true);
    const cur = cams.find((c) => c.deviceId === state.webcamDeviceId);
    if (cams.length && cams[0].label && (!cur || (isVirtualCam(cur.label) && cams.some((c) => !isVirtualCam(c.label))))) {
      state.webcamDeviceId = preferredWebcam(cams).deviceId;
    }
    const base = { width: { ideal: CFG.camera.width }, height: { ideal: CFG.camera.height } };
    // Thứ tự thử: camera đã chọn → camera thật khác → camera ảo (đường cùng) → mặc định của Windows.
    // "Đang bận" (NotReadableError): camera ảo Mirametrix của LG giữ camera thật thêm chốc lát sau khi đóng → chờ rồi thử lại.
    const order = [];
    const add = (c) => { if (c && !order.includes(c.deviceId)) order.push(c.deviceId); };
    add(cams.find((c) => c.deviceId === state.webcamDeviceId));
    cams.filter((c) => !isVirtualCam(c.label)).forEach(add);
    cams.forEach(add);
    let lastErr = null;
    for (const id of order.concat([null])) {
      for (let attempt = 0; attempt < (id ? 4 : 1); attempt++) {
        try {
          const vc = Object.assign({}, base, id ? { deviceId: { exact: id } } : { facingMode: 'user' });
          state.stream = await navigator.mediaDevices.getUserMedia({ video: vc, audio: false });
          if (id) state.webcamDeviceId = id;
          break;
        } catch (err) {
          lastErr = err;
          if (err.name !== 'NotReadableError' && err.name !== 'AbortError') break;   // rút / đổi tên / không hợp → thử camera kế
          await wait(700);
        }
      }
      if (state.stream) break;
    }
    if (!state.stream) throw lastErr || new Error('không có camera');
    video.srcObject = state.stream;
    videoWrap.classList.toggle('mirror', !!CFG.camera.mirror);
    await video.play().catch(() => {});
  } catch (err) {
    alert('Không mở được webcam.\n' + err.message +
      '\n\nKiểm tra: Windows > Cài đặt > Quyền riêng tư > Camera > cho phép ứng dụng máy tính dùng camera.');
  }
}

async function startCanon() {
  const provider = (CFG.camera.canon && CFG.camera.canon.provider) || 'dcc';
  if (provider === 'dcc') return startDcc();
  return startEdsdk();
}

// Canon qua digiCamControl (HTTP webserver) — full-res + liveview.
async function startDcc() {
  try {
    if (!(await window.booth.dcc.available())) {
      console.warn('[dcc] digiCamControl không sẵn sàng');
      alert('Chưa kết nối máy ảnh Canon qua digiCamControl.\n\nKiểm tra: digiCamControl đang MỞ, đã bật Webserver, máy ảnh bật + cắm cáp (đừng mở EOS Utility).\n\nTạm dùng webcam.');
      return false;
    }
    state.usingCanon = true; state.usingDcc = true;
    videoWrap.classList.remove('mirror');
    // ⚠ R50 + digiCamControl 2.1.7.0: bật Live View làm HỎNG lệnh chụp ("Invalid Handle")
    // cho tới khi khởi động lại dcc. Vì vậy KHÔNG bật live view — thay xem-trước trực tiếp
    // bằng màn hướng dẫn "Nhìn vào máy ảnh" + đếm ngược. Ảnh chụp full-res luôn chạy ổn.
    if (state.dccTimer) { clearInterval(state.dccTimer); state.dccTimer = null; }
    video.style.display = 'none';
    liveImg.style.display = 'none';
    const guide = document.getElementById('canon-guide');
    if (guide) guide.classList.add('show');
    return true;
  } catch (err) { console.error('[dcc] start error', err); return false; }
}

async function startEdsdk() {
  try {
    if (!(await window.booth.canon.available())) {
      console.warn('[canon] module not available');
      return false;
    }
    const res = await window.booth.canon.init();
    if (!res.ok) {
      alert('Không kết nối được máy ảnh Canon:\n' + res.reason + '\n\nTạm dùng webcam.');
      return false;
    }
    state.usingCanon = true;
    videoWrap.classList.remove('mirror'); // DSLR ảnh không lật gương
    if (!state.canonUnsub) {
      state.canonUnsub = window.booth.canon.onLiveViewFrame((dataUrl) => { liveImg.src = dataUrl; });
    }
    await window.booth.canon.startLiveView((CFG.camera.canon && CFG.camera.canon.liveViewFps) || 15);
    video.style.display = 'none';
    liveImg.style.display = 'block';
    return true;
  } catch (err) {
    console.error('[canon] start error', err);
    return false;
  }
}

async function stopCamera() {
  if (state.stream) {
    state.stream.getTracks().forEach((t) => t.stop());
    state.stream = null;
    video.srcObject = null;
  }
  if (state.dccTimer) { clearInterval(state.dccTimer); state.dccTimer = null; }
  { const guide = document.getElementById('canon-guide'); if (guide) guide.classList.remove('show'); }
  if (state.usingDcc) { state.usingDcc = false; state.usingCanon = false; return; }
  if (state.usingCanon) {
    try { await window.booth.canon.stopLiveView(); } catch (_e) {}
    try { await window.booth.canon.shutdown(); } catch (_e) {}
    state.usingCanon = false;
  }
}

// Chụp full-res từ Canon (digiCamControl hoặc EDSDK).
async function canonCapture() {
  if (state.usingDcc) return window.booth.dcc.capture();
  return window.booth.canon.capture();
}

// R7 (spec 16.2): ảnh chụp giữ ĐỘ PHÂN GIẢI GỐC của máy ảnh (0 = không giới hạn). Chỉ đặt giới hạn
// (CFG.camera.canon.maxDim, cạnh dài px) khi máy kiosk yếu / thiếu RAM — mỗi tấm 24 MP chiếm ~100 MB.
const FRAME_MAX_DIM = (CFG.camera && CFG.camera.canon && CFG.camera.canon.maxDim) || 0;

/** Turn a data URL into a canvas (used for full-res Canon photos), downscaled to maxDim. */
function dataUrlToCanvas(dataUrl, maxDim) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const s = maxDim ? Math.min(1, maxDim / Math.max(img.naturalWidth, img.naturalHeight)) : 1;
      const c = document.createElement('canvas');
      c.width = Math.round(img.naturalWidth * s); c.height = Math.round(img.naturalHeight * s);
      const ctx = c.getContext('2d');
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(img, 0, 0, c.width, c.height);
      resolve(c);
    };
    img.onerror = reject;
    img.src = dataUrl;
  });
}

// ---- filters ----
// Bộ lọc khách thấy ở tab Bộ lọc (spec 4.5 + 15): chip Gốc · Trắng sáng · Ấm · Film · Đen trắng (CFG.color.filters).
// Wedding / Event không có Đen trắng (notIn). Giá trị 15 thanh của từng bộ lọc: colorCfg().filters[id].
function decorFilters() {
  const flow = COLOR_FLOWS.includes(state.flowId) ? state.flowId : 'normal';
  return ((CFG.color && CFG.color.filters) || []).filter((f) => !(f.notIn || []).includes(flow));
}
// Camera trực tiếp ở màn Chụp luôn là hình gốc: bộ lọc do khách chọn SAU khi chụp (tab Bộ lọc) và dựng bằng WebGL.
function applyLivePreviewFilter() {
  video.style.filter = 'none';
  liveImg.style.filter = 'none';
  const tl = document.getElementById('live-tint');
  if (tl) { tl.style.background = 'transparent'; tl.style.opacity = 0; }
}

// ---- source selector (webcam vs Canon) ----
// Camera ảo / hồng ngoại (không cho hình chụp được): Mirametrix (LG Glance), OBS, ManyCam, XSplit, Snap, NVIDIA Broadcast,
// camera IR Windows Hello. Máy kiosk LG 14/11/2026: Windows đưa "Mirametrix Virtual Camera" lên đầu → màn Chụp đen.
const isVirtualCam = (label) => /virtual|mirametrix|\bobs\b|manycam|xsplit|snap camera|broadcast|\bIR\b|IR-|infrared|hồng ngoại/i.test(label || '');
// Ưu tiên: máy ảnh Canon/EOS (UVC) → camera thật đầu tiên → (không có) camera đầu danh sách.
const preferredWebcam = (cams) => cams.find((c) => /canon|eos/i.test(c.label) && !isVirtualCam(c.label))
  || cams.find((c) => c.label && !isVirtualCam(c.label)) || cams[0];
async function listWebcams(allowPrompt = true) {
  try {
    let devices = await navigator.mediaDevices.enumerateDevices();
    let cams = devices.filter((d) => d.kind === 'videoinput');
    // Labels are hidden until camera permission is granted once.
    if (allowPrompt && cams.length && !cams[0].label) {
      try {
        const s = await navigator.mediaDevices.getUserMedia({ video: true });
        s.getTracks().forEach((t) => t.stop());
        devices = await navigator.mediaDevices.enumerateDevices();
        cams = devices.filter((d) => d.kind === 'videoinput');
      } catch {}
    }
    return cams;
  } catch { return []; }
}

async function buildSourceBar(allowPrompt = true) {
  const bar = $('#source-bar');
  const canonProvider = (CFG.camera.canon && CFG.camera.canon.provider) || 'dcc';
  const canonAvailable = (canonProvider === 'dcc')
    ? await window.booth.dcc.available().catch(() => false)
    : await window.booth.canon.available().catch(() => false);
  const cams = await listWebcams(allowPrompt);

  // If the saved choice is Canon but it isn't available, keep the choice but flag it.
  bar.innerHTML = '';

  const label = document.createElement('span');
  label.className = 'lbl';
  label.textContent = 'Nguồn ảnh:';
  bar.appendChild(label);

  const mkChip = (src, icon, text, enabled, connected) => {
    const chip = document.createElement('button');
    chip.className = 'source-chip' + (state.source === src ? ' active' : '');
    if (!enabled) {
      chip.setAttribute('disabled', '');
      chip.title = canonProvider === 'dcc'
        ? 'Chưa kết nối Canon. Mở digiCamControl + bật Webserver + cắm máy ảnh (đừng mở EOS Utility).'
        : 'Chưa có module Canon EDSDK trong bản cài này.';
    }
    chip.innerHTML = `<span class="dot${connected ? ' ok' : ''}"></span>${icon} ${text}`;
    chip.addEventListener('click', () => {
      if (!enabled) return;
      state.source = src;
      try { localStorage.setItem('booth.source', src); } catch {}
      snapshotLocalSettings();
      buildSourceBar();
    });
    return chip;
  };

  bar.appendChild(mkChip('webcam', '', 'Webcam', true, cams.length > 0));
  bar.appendChild(mkChip('canon', '', 'Máy ảnh Canon', canonAvailable, canonAvailable));

  // No (valid) saved choice yet → prefer a Canon camera (e.g. EOS R50 via UVC) over the laptop cam,
  // so what the picker shows is what actually gets opened.
  // Chọn đã lưu là camera ẢO (vd Mirametrix của LG — chỉ ra hình đen) trong khi có camera thật → đổi sang camera thật.
  const saved = cams.find((c) => c.deviceId === state.webcamDeviceId);
  if (cams.length && cams[0].label && (!saved || (isVirtualCam(saved.label) && cams.some((c) => !isVirtualCam(c.label))))) {
    state.webcamDeviceId = preferredWebcam(cams).deviceId;
  }

  // Webcam device picker (only when webcam chosen and more than one exists)
  if (state.source === 'webcam' && cams.length > 1) {
    const sel = document.createElement('select');
    sel.className = 'webcam-select';
    cams.forEach((c, i) => {
      const opt = document.createElement('option');
      opt.value = c.deviceId;
      opt.textContent = c.label || `Webcam ${i + 1}`;
      if (state.webcamDeviceId === c.deviceId) opt.selected = true;
      sel.appendChild(opt);
    });
    sel.addEventListener('change', () => {
      state.webcamDeviceId = sel.value;
      try { localStorage.setItem('booth.webcamId', sel.value); } catch {}
    });
    bar.appendChild(sel);
  }

  // Status line
  const status = document.createElement('div');
  status.className = 'source-status';
  if (state.source === 'canon') {
    if (canonProvider === 'dcc') {
      status.textContent = canonAvailable
        ? '✅ Sẵn sàng dùng máy ảnh Canon (digiCamControl). Giữ digiCamControl mở + máy bật.'
        : '⚠️ Chưa kết nối Canon — sẽ tự dùng webcam. Mở digiCamControl + bật Webserver + cắm máy.';
    } else {
      status.textContent = canonAvailable
        ? '✅ Máy ảnh Canon (EDSDK). Cắm cáp USB + bật máy, TẮT EOS Utility / digiCamControl trước khi chụp.'
        : '⚠️ Bản cài thiếu module Canon EDSDK — sẽ tự dùng webcam.';
    }
  } else {
    status.textContent = cams.length
      ? `Đang dùng webcam${cams.length > 1 ? ' (chọn thiết bị bên trên)' : ''}.`
      : '⚠️ Không thấy webcam nào.';
  }
  bar.appendChild(status);
}

// ---- mode grid ----
function shotsLabel(m) {
  const cap = m.captureCount || m.select || 1, sel = m.select || cap;
  return cap > sel ? `Chụp ${cap} · chọn ${sel}` : `Chụp ${cap} ảnh`;
}
// Giá hiện trên thẻ: chỉ khi đang thu tiền (luồng thường: payment.enabled; sự kiện: event.payment.enabled). Cùng cách tính với main.js.
function modePrice(m) {
  const pay = (state.settings && state.settings.payment) || {};
  const on = state.flow ? !!(state.flow.payment && state.flow.payment.enabled) : !!pay.enabled;
  if (!on) return '';
  const v = Number(pay.priceMode === 'perMode' && pay.perMode && pay.perMode[m.id] != null ? pay.perMode[m.id] : pay.fixedPrice);
  return v > 0 ? v.toLocaleString('vi-VN') + (pay.currency || 'đ') : '';
}
const isPortrait = (m) => !!(m && m.canvas && m.canvas.h > m.canvas.w);
const MOTION_ICON = { gif: 'i-gif', boomerang: 'i-loop', video: 'i-video' };
const MOTION_DESC = { gif: 'Chuyển động vui', boomerang: 'Tới lui liên tục', video: 'Đoạn quay ngắn' };
function buildModeGrid() {
  const grid = $('#mode-grid'), motion = $('#mode-motion');
  grid.innerHTML = '';
  if (motion) motion.innerHTML = '';
  if (state.flowId === 'photoid') { buildPhotoIdGrid(); return; }
  let nPhoto = 0;
  flowModes().forEach((m) => {
    const price = modePrice(m);
    if (m.kind !== 'photo') {   // GIF / Boomerang → hàng thẻ ngang phía dưới
      if (!motion) return;
      const c = document.createElement('button');
      c.type = 'button';
      c.className = 'mcard';
      c.innerHTML = `<span class="ic"><svg><use href="#${MOTION_ICON[m.kind] || 'i-gif'}"/></svg></span>` +
        `<span class="tx"><span class="tt">${esc(m.name)}<span class="new">MỚI</span></span>` +
        `<span class="d">${esc(MOTION_DESC[m.kind] || '')} · nhận qua QR</span></span>` +
        (price ? `<span class="price">${esc(price)}</span>` : '') + '<svg class="arrow"><use href="#i-right"/></svg>';
      c.addEventListener('click', () => chooseMode(m));
      motion.appendChild(c);
      return;
    }
    nPhoto++;
    const card = document.createElement('button');
    card.type = 'button';
    // Thẻ khách vừa chọn (quay lại từ màn Chụp) có viền tím + dấu ✓ — thiết kế young-booth-modern-pastel-selection.html
    card.className = 'mode-card' + (state.mode && state.mode.id === m.id ? ' selected' : '');
    // Ô minh hoạ: bản in thu nhỏ đúng bố cục mục 6 (khung mặc định ghép ảnh minh hoạ — buildModeThumbs).
    const preview = (state.modeThumbs && state.modeThumbs[m.id]) || m.thumb || m.overlay;
    const em = applyFrame(m, defaultFrame(m));
    card.innerHTML = `<span class="check"><svg><use href="#i-check"/></svg></span>` +
      `<span class="ph">${preview ? `<img class="${isPortrait(em) ? 'portrait' : ''}" src="${preview}" alt="">` : ''}</span>` +
      `<span class="row"><span class="nm">${esc(m.name)}</span>${price ? `<span class="price">${esc(price)}</span>` : ''}</span>` +
      `<span class="badge"><svg><use href="#i-frame"/></svg>${shotsLabel(m)}</span>` +
      `<span class="go"><svg><use href="#i-right"/></svg></span>`;
    const im = card.querySelector('img');
    if (im) im.addEventListener('error', () => im.remove());
    card.addEventListener('click', () => chooseMode(m));
    grid.appendChild(card);
  });
  grid.className = 'mode-grid' + (nPhoto < 4 ? ' n' + Math.max(1, nPhoto) : '');
}

// ---- Luồng PhotoID: màn chọn kiểu dùng chung #screen-mode, 2 bước (Nam/Nữ → Trắng/Xanh) ----
// state.photoId = { gender, bg } của lượt đang chọn; gender trống = đang ở bước chọn kiểu.
state.photoId = null;
// Hình minh hoạ ảnh thẻ (SVG): bán thân nam (tóc ngắn, áo vest, cà vạt) / nữ (tóc dài) trên nền màu.
function photoIdArt(gender, bg) {
  const fill = bg === 'blue' ? '#3B7DD8' : '#FFFFFF', skin = '#F1D2BC', hair = '#2E2530', suit = gender === 'female' ? '#5B4A7A' : '#2F3445';
  const hairBack = gender === 'female'
    ? `<path d="M30 44c0-20 13-31 30-31s30 11 30 31v38c0 6-5 9-10 9H40c-5 0-10-3-10-9z" fill="${hair}"/>` : '';
  const hairTop = gender === 'female'
    ? `<path d="M37 42c2-15 11-22 23-22s21 7 23 22c-8-6-17-9-27-8-7 1-13 4-19 8z" fill="${hair}"/>`
    : `<path d="M38 43c-1-16 9-25 22-25s23 9 22 25c-3-6-6-9-9-10-8 3-18 3-27 0-4 2-6 5-8 10z" fill="${hair}"/>`;
  const collar = gender === 'female' ? '' : '<path d="M50 104l10 5 10-5-10 16z" fill="#fff"/><path d="M60 109l-5 22 5 8 5-8z" fill="#8A5BF0"/>';
  return `<svg class="pid-art" viewBox="0 0 120 150" role="img" aria-hidden="true">` +
    `<rect x=".75" y=".75" width="118.5" height="148.5" rx="6" fill="${fill}" stroke="#D9D2E6" stroke-width="${bg === 'white' ? 1.5 : 0}"/>` +
    hairBack + `<path d="M14 150c2-30 20-46 46-46s44 16 46 46z" fill="${suit}"/>` +
    `<rect x="52" y="70" width="16" height="38" rx="6" fill="${skin}"/>` +
    `<ellipse cx="60" cy="50" rx="21" ry="25" fill="${skin}"/>` + hairTop + collar + '</svg>';
}
function buildPhotoIdGrid() {
  const grid = $('#mode-grid'), cfg = photoIdCfg(), pid = state.photoId || {};
  const step = pid.gender ? 'bg' : 'gender';
  const title = document.querySelector('#screen-mode .screen-title');
  const gName = (PHOTO_ID.genders.find((g) => g.id === pid.gender) || {}).name || '';
  if (title) title.innerHTML = step === 'gender' ? 'Chụp <em>ảnh thẻ</em><span>Chọn kiểu chụp</span>'
    : `Chọn <em>màu nền</em><span>Ảnh thẻ ${esc(gName)}</span>`;
  const items = step === 'gender'
    ? cfg.genders.map((g) => ({ id: g.id, name: g.name, art: photoIdArt(g.id, cfg.backgrounds[0].id), badge: 'Ảnh thẻ' }))
    : cfg.backgrounds.map((b) => ({ id: b.id, name: b.name, art: photoIdArt(pid.gender, b.id), badge: 'Ảnh thẻ ' + gName }));
  items.forEach((it) => {
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'mode-card pid-card' + (step === 'bg' && pid.bg === it.id ? ' selected' : '');
    card.innerHTML = `<span class="check"><svg><use href="#i-check"/></svg></span><span class="ph">${it.art}</span>` +
      `<span class="row"><span class="nm">${esc(it.name)}</span></span>` +
      `<span class="badge"><svg><use href="#i-idcard"/></svg>${esc(it.badge)}</span>` +
      `<span class="go"><svg><use href="#i-right"/></svg></span>`;
    card.addEventListener('click', () => (step === 'gender' ? pickPhotoIdGender(it.id) : pickPhotoIdBg(it.id)));
    grid.appendChild(card);
  });
  grid.className = 'mode-grid' + (items.length < 4 ? ' n' + Math.max(1, items.length) : '');
}
// Vào luồng PhotoID: chỉ 1 kiểu / 1 nền đang mở → tự chọn, bỏ qua bước đó.
function enterPhotoId() {
  state.photoId = null;
  if (window.YBPhotoId) YBPhotoId.preload();   // nạp sẵn bộ tách nền trong lúc khách chọn
  const cfg = photoIdCfg();
  if (cfg.genders.length === 1) { pickPhotoIdGender(cfg.genders[0].id); return; }
  buildModeGrid(); show('mode');
}
function pickPhotoIdGender(g) {
  state.photoId = { gender: g, bg: null };
  const cfg = photoIdCfg();
  if (cfg.backgrounds.length === 1) { pickPhotoIdBg(cfg.backgrounds[0].id); return; }
  buildModeGrid(); show('mode');
}
async function pickPhotoIdBg(b) {
  state.photoId = Object.assign({}, state.photoId, { bg: b });
  const female = state.photoId.gender === 'female';
  await chooseMode(photoIdMode());
  if (female && state.adj) state.adj.m = Math.max(state.adj.m || 0, 2);   // Nữ: mịn da mức Vừa
}
// Kiểu chụp của lượt ảnh thẻ: chụp 3 tấm · chọn 1 · viền ngắm 2:3 dọc · in 4 ảnh 4 × 6 cm trên tờ 4 × 6 inch dọc.
// Toạ độ ô ở đây theo tờ 1200 × 1800 (300 dpi) cho bản xem trước; bản in dựng lại theo cỡ trang máy in (composeForPrinter).
function photoIdMode(pid = state.photoId || {}) {
  const g = PHOTO_ID.genders.find((x) => x.id === pid.gender) || PHOTO_ID.genders[0];
  const b = PHOTO_ID.backgrounds.find((x) => x.id === pid.bg) || PHOTO_ID.backgrounds[0];
  const L = YBPhotoId.layout(1200, 1800, 300);
  return Object.assign({ id: 'PID', kind: 'photo', idPhoto: true, name: 'Ảnh thẻ ' + g.name + ' · ' + b.name,
    desc: '4 ảnh 4 × 6 cm', captureCount: 3, select: 1, guideRatio: YBPhotoId.PHOTO_MM.w / YBPhotoId.PHOTO_MM.h,
    background: '#FFFFFF', bgColor: b.color, bgName: b.name, qr: false, paper: '4x6', noRotate: true }, L);
}
function photoIdCaption(m) {
  return 'Ảnh thẻ 4 × 6 cm · ' + (m.bgName || '') + ' · ' + (CFG.brand.footer || 'YOUNG BOOTH') + ' · ' + dateStr();
}
// Ảnh đã chỉnh màu (+ mịn da) rồi thay nền. hq = bản in (ảnh gốc) · không hq = bản xem trước (nhỏ, giữ cache).
// Không tách được nền → null.
const _pidCache = new WeakMap();
async function pidFrame(src, hq) {
  const color = (state.mode && state.mode.bgColor) || '#FFFFFF';
  await ensureFaces([src]);
  const key = currentLook().key + '|' + color;
  const e = _pidCache.get(src) || {};
  if (!hq && e.key === key && e.lo) return e.lo;
  const out = await YBPhotoId.replaceBg(frameFor(src, hq), color, hq ? 2000 : 900);
  if (!out) return null;
  out._pidFinal = true;
  if (!hq) _pidCache.set(src, { key, lo: out });
  return out;
}
// Bấm "In ảnh thẻ": tách nền trên ảnh gốc → ghép 4 ảnh → màn In (tự in như các kiểu khác).
async function finishPhotoId() {
  const run = state.runId;
  const src = state.captured[state.selOrder[0]];
  show('processing');
  $('#proc-text').textContent = 'Đang tách nền và dựng ảnh thẻ…';
  await wait(40);
  try {
    const f = await pidFrame(src, true);
    if (run !== state.runId) return;
    if (!f) { alert('Chưa tách được nền ảnh. Nhờ nhân viên kiểm tra rồi thử lại.'); openSelectScreen(); return; }
    state.rawFrames = [f]; state.stickers = []; state.zoom = {};
    const out = await composeFinal();
    if (run !== state.runId) return;
    state.lastOutput = out; state._shareRes = null;
    openPrintScreen();
  } catch (e) {
    if (run !== state.runId) return;
    console.error('[ảnh thẻ] ' + (e && (e.stack || e.message)));
    alert('Lỗi khi dựng ảnh thẻ: ' + e.message);
    openSelectScreen();
  }
}
// Quay lại trong luồng PhotoID: bước chọn nền → bước chọn kiểu (nếu có hơn 1 kiểu), còn lại → màn chờ.
function photoIdBack() {
  if (state.photoId && state.photoId.gender && photoIdCfg().genders.length > 1) { state.photoId = null; buildModeGrid(); return; }
  goHome();
}

// Ảnh mẫu cho thẻ chọn kiểu + màn chờ: ghép KHUNG THẬT với ảnh minh hoạ, dựng 1 lần lúc mở app
// (đổi PNG khung → ảnh mẫu tự đúng theo). Không đụng lượt chụp của khách nếu khách bấm vào giữa chừng.
function placeholderFrame(w, h, i) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d');
  const tones = [['#E9E1F3', '#C9BBDD'], ['#F6E3EC', '#DDBFCF'], ['#E6E7F4', '#C2C5DE'], ['#F3E8E1', '#D9C6B8']][i % 4];
  const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, tones[0]); g.addColorStop(1, tones[1]);
  x.fillStyle = g; x.fillRect(0, 0, w, h);
  const u = Math.min(w, h);
  x.fillStyle = 'rgba(92, 78, 116, .55)';
  x.beginPath(); x.ellipse(w / 2, h * 1.02, u * 0.42, u * 0.30, 0, Math.PI, 0); x.fill();
  x.beginPath(); x.ellipse(w / 2, h * 0.55, u * 0.17, u * 0.21, 0, 0, Math.PI * 2); x.fill();
  return c;
}
// Ảnh mẫu THẬT cho ô ảnh của thẻ chọn kiểu + màn chờ (renderer/demo/, đóng gói theo app). Kiểu chụp nhiều ảnh: liệt kê
// theo thứ tự ô, thiếu thì lặp lại. Kiểu không có (hoặc file lỗi) → hình người vẽ sẵn (placeholderFrame).
const DEMO_PHOTOS = { A: ['demo/A.jpg'], B: ['demo/B-1.jpg', 'demo/B-2.jpg'], C: ['demo/C-1.jpg', 'demo/C-2.jpg', 'demo/C-3.jpg', 'demo/C-4.jpg'],
  F: ['demo/F-1.jpg', 'demo/F-2.jpg', 'demo/F-3.jpg', 'demo/F-4.jpg'] };
const _demoCache = {};
function loadDemoPhoto(src) {
  if (!_demoCache[src]) _demoCache[src] = new Promise((resolve) => {
    const im = new Image();
    im.onload = () => { const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; c.getContext('2d').drawImage(im, 0, 0); resolve(c); };
    im.onerror = () => resolve(null);
    im.src = src;
  });
  return _demoCache[src];
}
async function demoFrames(modeId, n) {
  const list = DEMO_PHOTOS[modeId] || [];
  return Promise.all(Array.from({ length: n }, async (_, i) =>
    (list.length && await loadDemoPhoto(list[i % list.length])) || placeholderFrame(900, 1100, i)));
}
async function buildModeThumbs() {
  state.modeThumbs = state.modeThumbs || {};
  const keep = { beauty: state.beauty, filter: state.filter };
  const prev = { mode: state.mode, qrUrl: state.qrUrl, rawFrames: state.rawFrames };
  let touched = false;
  try {
    state.beauty = false; state.filter = CFG.filters[0];
    state.qrUrl = ((CFG.galleryQR && CFG.galleryQR.galleryBase) || '') + '#/';
    for (const m of CFG.modes) {
      if (!(m.slots && m.canvas) || m.mergeInto) continue;
      state.mode = m;
      const n = framePhotos(m, defaultFrame(m));   // khung luồng có thể khác số ảnh (vd dải 3 ảnh của kiểu Nhật Ký)
      const frames = await demoFrames(m.id, n);
      if (state.mode !== m) { touched = true; break; }   // khách bấm chọn kiểu trong lúc tải ảnh mẫu
      state.rawFrames = frames;
      let c;
      try { c = await composeTemplate(applyFrame(m, defaultFrame(m)), { zoom: false }); } catch (e) { console.warn('[thumb]', m.id, e.message); continue; }
      if (state.mode !== m) { touched = true; break; }   // khách đã bấm chọn kiểu → dừng, không ghi đè
      const k = 560 / Math.max(c.width, c.height);
      const t = document.createElement('canvas'); t.width = Math.round(c.width * k); t.height = Math.round(c.height * k);
      t.getContext('2d').drawImage(c, 0, 0, t.width, t.height);
      state.modeThumbs[m.id] = t.toDataURL('image/jpeg', 0.86);
    }
    // Luồng sự kiện: ảnh mẫu xếp quạt ở màn chờ = tối đa 3 khung CỦA SỰ KIỆN (không lấy khung luồng thường).
    const ev = state.flow;
    state.flowFan = null;
    if (ev && !touched) {
      const fan = [];
      for (const m of ev._modes) {
        if (!(m.slots && m.canvas)) continue;
        for (const f of eventFramesFor(ev, m)) {
          if (fan.length >= 3) break;
          state.mode = m;
          state.rawFrames = Array.from({ length: framePhotos(m, f) }, (_, i) => placeholderFrame(900, 1100, i));
          let c;
          try { c = await composeTemplate(applyFrame(m, f), { zoom: false }); } catch (e) { console.warn('[thumb]', f.id, e.message); continue; }
          if (state.mode !== m || state.flow !== ev) { touched = true; break; }
          const k = 560 / Math.max(c.width, c.height);
          const t = document.createElement('canvas'); t.width = Math.round(c.width * k); t.height = Math.round(c.height * k);
          t.getContext('2d').drawImage(c, 0, 0, t.width, t.height);
          fan.push({ u: t.toDataURL('image/jpeg', 0.86), ar: c.height / c.width });
        }
        if (touched) break;
      }
      if (!touched) state.flowFan = fan;
    }
  } finally {
    state.beauty = keep.beauty; state.filter = keep.filter;
    if (!touched) { state.mode = prev.mode; state.qrUrl = prev.qrUrl; state.rawFrames = prev.rawFrames; }
  }
}

// Xoá toàn bộ lượt chụp (spec 7: state một lượt = kind, shots, selected, frameId, filter, stickers, copies).
function resetSession() {
  state.rawFrames = []; state.captured = []; state.selOrder = null; state.sessionAnim = null; state._shareRes = null;
  state.frameId = null; state.framePreviews = {}; state.stickers = []; state.stickerSel = null; state.decorTab = null;
  state.printCount = 0; state.lastOutput = null; state.pushedOutput = null;
  state.copies = 1; state.zoom = {}; state.zoomSlot = -1;   // số bản in (mặc định 1) · độ phóng từng ảnh theo thứ tự đã chọn
  state.filter = defaultDecorFilter(); state.adj = defaultAdj();   // bộ lọc mặc định của luồng (thường là Gốc) + Sáng/Ấm 0 + mịn da mặc định
  // Mã LƯỢT chụp + link QR (động): có ngay từ đầu lượt để bản xem trước / bản in vẽ đúng QR.
  const q = CFG.galleryQR || {};
  state.sessionId = Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  state.qrUrl = (q.mode === 'session') ? ((q.galleryBase || '') + '#/s/' + state.sessionId) : ((q.galleryBase || '') + '#/');
  clearBeautyCache();
}
async function chooseMode(m) {
  resetSession();
  state.mode = m;   // kiểu chụp chọn ở bước 1 — truyền xuyên suốt các bước sau
  // refresh settings (price may have changed on the webadmin)
  try { state.settings = await window.booth.getSettings(); } catch (_e) {}
  const pay = state.settings && state.settings.payment;
  // Luồng sự kiện: thu tiền CHỈ khi sự kiện bật payment (mặc định tắt). Luồng thường: theo cài đặt chung.
  const needPay = state.flow ? !!(state.flow.payment && state.flow.payment.enabled) : !!(pay && pay.enabled);
  if (needPay) { await openPayScreen(m); }
  else { await beginCapture(m); }
}

async function beginCapture(m) { await openCaptureScreen(); }
async function openCaptureScreen() {
  show('capture');
  $('#cam-hint-top').textContent = camHint();
  mountCam($('#cam-host'));
  renderCapPanel();
  await startCamera();
  applyLivePreviewFilter();
  layoutCam();
}

// ---- Khung camera + viền nét đứt (spec mục 5) ----
// Tỉ lệ chung R (3:2) của vùng in trong khung camera và mọi ô ảnh — đổi 1 số ở PRINT_STD.ratio.
const PRINT_RATIO = (CFG.printStd && CFG.printStd.ratio) || 1.5;
// Tỉ lệ viền nét đứt của lượt đang chụp: kiểu chụp có thể khai guideRatio riêng (ảnh thẻ 4 × 6 cm = 2:3 dọc).
// Khung của luồng cũng có thể khai guideRatio = tỉ lệ ô ảnh (vd Wedding 2 · Lover ô gần vuông như mẫu, chủ app 31/12/2026)
// → viền nét đứt theo KHUNG MẶC ĐỊNH của kiểu đó, ảnh in vẫn trọn vùng trong viền.
function frameGuideRatio(m) {
  if (!state.flow || !m || m.kind !== 'photo') return 0;
  const f = defaultFrame(m);
  return (f && Number(f.guideRatio)) || 0;
}
const guideRatio = () => (state.mode && (state.mode.guideRatio || frameGuideRatio(state.mode))) || PRINT_RATIO;
// Chữ nhắc trên khung camera theo kiểu chụp.
const camHint = () => (state.mode && state.mode.idPhoto ? 'Nhìn thẳng · đặt khuôn mặt vào khung oval' : 'Đứng trong khung sáng để vào ảnh in');
const uPx = () => Math.min(window.innerWidth / 100, window.innerHeight * 1.6 / 100);
// Dời khung camera vào host (màn Chụp hoặc hộp thoại Chụp lại) rồi tính lại kích thước.
function mountCam(host) {
  if (videoWrap.parentNode !== host) host.appendChild(videoWrap);
  const guide = !!(state.mode && state.mode.kind === 'photo' && CFG.showCaptureGuide !== false);
  videoWrap.classList.toggle('no-guide', !guide);
  videoWrap.classList.toggle('pid', !!(state.mode && state.mode.idPhoto));   // ảnh thẻ: thêm viền oval đặt mặt
  layoutCam();
  if (video.srcObject) video.play().catch(() => {});
}
// Khung đen lớn nhất vừa host, phần TRONG viền nét đứt (inset 10px) đúng R: H = (W − 2i)/R + 2i; vượt chiều cao thì tính ngược.
function layoutCam() {
  const host = videoWrap.parentNode;
  if (!host || !host.clientWidth || !host.clientHeight) return;
  const W = host.clientWidth, H = host.clientHeight, i = 0.78 * uPx();
  const R = guideRatio();
  document.documentElement.style.setProperty('--guide-ar', String(R));   // ô tiến trình chụp / ô chọn ảnh cùng hình viền
  let fw = W, fh = (W - 2 * i) / R + 2 * i;
  if (fh > H) { fh = H; fw = (H - 2 * i) * R + 2 * i; }
  videoWrap.style.width = Math.floor(fw) + 'px';
  videoWrap.style.height = Math.floor(fh) + 'px';
}
window.addEventListener('resize', layoutCam);
// Cắt ảnh gốc đúng vùng trong viền nét đứt (3:2). Ảnh hiện trong khung theo object-fit: cover → tính vùng đang thấy
// trên ảnh gốc rồi lấy phần tương ứng với viền. Ảnh full-res Canon cùng khung hình với live view nên dùng chung phép tính.
function cropToGuide(src) {
  const sw = src.width, sh = src.height, PRINT_RATIO = guideRatio();
  const fr = videoWrap.getBoundingClientRect(), g = $('#print-guide').getBoundingClientRect();
  let cw, ch, cx = sw / 2, cy = sh / 2;
  if (fr.width && fr.height && g.width && g.height) {
    const arF = fr.width / fr.height;
    const vw = sw / sh > arF ? sh * arF : sw, vh = vw / arF;   // phần ảnh gốc đang thấy trong khung đen
    const k = vw / fr.width;
    cw = g.width * k; ch = cw / PRINT_RATIO;
    cx = (sw - vw) / 2 + (g.left - fr.left + g.width / 2) * k;
    cy = (sh - vh) / 2 + (g.top - fr.top + g.height / 2) * k;
  } else {   // không đo được (khung đang ẩn) → vùng 3:2 lớn nhất ở giữa
    cw = Math.min(sw, sh * PRINT_RATIO); ch = cw / PRINT_RATIO;
  }
  if (ch > sh) { ch = sh; cw = ch * PRINT_RATIO; }
  if (cw > sw) { cw = sw; ch = cw / PRINT_RATIO; }
  const x = Math.max(0, Math.min(sw - cw, cx - cw / 2)), y = Math.max(0, Math.min(sh - ch, cy - ch / 2));
  const out = newCanvas(Math.round(cw), Math.round(ch)), g2 = out.getContext('2d');
  g2.imageSmoothingQuality = 'high';
  g2.drawImage(src, x, y, cw, ch, 0, 0, out.width, out.height);
  return out;
}

// ---- payment gate ----
function stopPayPoll() { if (state.payTimer) { clearInterval(state.payTimer); state.payTimer = null; } }
async function openPayScreen(m) {
  stopPayPoll();
  show('pay');
  state.paidHandled = false;
  $('#pay-status').textContent = '';
  $('#pay-qr').style.display = 'none';
  $('#pay-staff').style.display = 'none';
  $('#pay-pin').value = '';
  $('#pay-amount').textContent = 'Đang tạo đơn…';
  $('#pay-info').textContent = '';
  let order;
  try { order = await window.booth.pay.createOrder(m.id, eventIdOf()); } catch (_e) { order = { enabled: false }; }
  if (!order || !order.enabled) { await beginCapture(m); return; }
  state.payOrder = order;
  const cur = order.currency || 'đ';
  $('#pay-amount').textContent = 'Số tiền: ' + Number(order.amount).toLocaleString('vi-VN') + cur;
  if (order.qrUrl) {
    $('#pay-qr').src = order.qrUrl; $('#pay-qr').style.display = 'block';
    $('#pay-info').textContent = 'Quét QR để chuyển khoản • Nội dung: ' + order.code;
  } else {
    $('#pay-info').textContent = 'Chưa cấu hình VietQR (điền tài khoản trên webadmin).';
  }
  if (order.allowStaffOverride) $('#pay-staff').style.display = 'flex';
  if (order.method === 'sepay') {
    $('#pay-status').textContent = 'Đang chờ xác nhận chuyển khoản…';
    state.payTimer = setInterval(async () => {
      const r = await window.booth.pay.check(order.amount, order.code).catch(() => ({ paid: false }));
      if (r.paid) { $('#pay-status').textContent = '✅ Đã nhận thanh toán!'; onPaid(m); }
    }, 3000);
  }
}
async function onPaid(m) {
  if (state.paidHandled) return; // các lần poll SePay chồng nhau → chỉ vào chụp 1 lần
  state.paidHandled = true;
  stopPayPoll();
  await beginCapture(m);
}
$('#pay-confirm').addEventListener('click', async () => {
  const r = await window.booth.pay.verifyPin($('#pay-pin').value).catch(() => ({ ok: false }));
  $('#pay-pin').value = '';
  if (!r.ok) { $('#pay-status').textContent = '❌ Sai PIN nhân viên.'; return; }
  onPaid(state.mode);
});

// Ảnh thu nhỏ của 1 tấm đã chụp (cache theo tấm + cỡ).
const _shotThumbs = new WeakMap();
function shotThumb(cv, size = 240) {
  let m = _shotThumbs.get(cv);
  if (!m) { m = {}; _shotThumbs.set(cv, m); }
  if (!m[size]) {
    const k = Math.min(1, size / Math.max(cv.width, cv.height));
    const t = document.createElement('canvas'); t.width = Math.round(cv.width * k); t.height = Math.round(cv.height * k);
    const g = t.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(cv, 0, 0, t.width, t.height);
    m[size] = t.toDataURL('image/jpeg', 0.8);
  }
  return m[size];
}
const capTotal = (m = state.mode) => (m && m.kind === 'photo') ? (m.captureCount || m.select || 1) : 1;
// Panel phải màn Chụp (spec 4.3): tên kiểu · "Tấm X/Y" · lưới ô 3:2 · nút chụp · "Tiếp tục chọn ảnh" (bật khi chụp đủ).
function renderCapPanel() {
  const m = state.mode;
  if (!m) return;
  const photo = m.kind === 'photo', total = capTotal(m), shots = state.captured || [], done = photo ? shots.length : 0;
  $('#cap-kind').textContent = m.name;
  $('#shot-count').textContent = photo ? `Tấm ${Math.min(done + 1, total)}/${total}` : 'Ảnh động';
  shotProgress.innerHTML = '';
  shotProgress.hidden = !photo;
  for (let i = 0; photo && i < total; i++) {
    const d = document.createElement('div');
    d.className = 'shot-slot' + (i < done ? ' done' : i === done ? ' next' : '');
    d.textContent = String(i + 1);
    if (i < done) d.style.backgroundImage = `url(${shotThumb(shots[i])})`;
    shotProgress.appendChild(d);
  }
  $('#btn-capture').disabled = !!state.busy || (photo && done >= total);
  const next = $('#btn-cap-next');
  next.hidden = !photo;
  next.disabled = !!state.busy || done < total;
}

// ---- capture helpers ----
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// Grab one raw (unfiltered) frame from whichever preview is active.
// Used for webcam shots and for GIF/Boomerang bursts (incl. Canon live view).
function grabRawFrame() {
  const canon = state.usingCanon;
  const el = canon ? liveImg : video;
  const vw = canon ? (el.naturalWidth || CFG.camera.width) : el.videoWidth;
  const vh = canon ? (el.naturalHeight || CFG.camera.height) : el.videoHeight;
  const c = document.createElement('canvas');
  c.width = vw; c.height = vh;
  const ctx = c.getContext('2d');
  // Mirror only the webcam preview so selfies feel natural; DSLR stays true.
  if (!canon && CFG.camera.mirror) { ctx.translate(vw, 0); ctx.scale(-1, 1); }
  ctx.drawImage(el, 0, 0, vw, vh);
  return c;
}

// Đếm ngược (số 110px trong vòng tròn tối 180px) → flash 0.4s. Trả false nếu lượt bị huỷ giữa chừng.
async function runCountdown(seconds, run = state.runId) {
  const total = seconds || CFG.countdownSeconds || 3;
  for (let n = total; n >= 1; n--) {
    if (run !== state.runId) return false;
    countdownEl.textContent = n;
    countdownEl.classList.remove('show'); void countdownEl.offsetWidth; countdownEl.classList.add('show');
    await wait(1000);
  }
  // Đếm xong là chụp luôn — không hiện icon giữa khung (che mặt khách lúc tạo dáng).
  countdownEl.classList.remove('show');
  countdownEl.textContent = '';
  if (run !== state.runId) return false;
  flashEl.classList.add('fire');
  setTimeout(() => flashEl.classList.remove('fire'), 400);
  return true;
}

async function captureBurst(nFrames, delay) {
  // Canon qua dcc KHÔNG có live view → chụp full-res từng khung (chậm hơn, ít khung hơn).
  // EDSDK có live view → lấy khung từ live view như webcam (nhanh, không tốn màn trập).
  if (state.usingDcc) {
    const n = Math.min(nFrames, 5); // giới hạn cho đỡ lâu (mỗi khung ~1.5-2s)
    const frames = [];
    for (let i = 0; i < n; i++) {
      try { const shot = await canonCapture(); frames.push(await dataUrlToCanvas(shot.dataUrl, FRAME_MAX_DIM)); }
      catch (_e) { /* bỏ khung lỗi */ }
    }
    return frames;
  }
  const frames = [];
  for (let i = 0; i < nFrames; i++) {
    frames.push(grabRawFrame());
    await wait(delay);
  }
  return frames;
}

// ---- main capture flow (Ảnh / GIF / Boomerang / Video) ----
// Ảnh: chụp rồi CẮT đúng vùng trong viền nét đứt (3:2) → dùng nguyên cho ô in (spec mục 5).
async function captureOneShot() {
  const canonFullRes = state.usingCanon && CFG.camera.canon && CFG.camera.canon.fullResPhoto;
  const raw = canonFullRes ? await dataUrlToCanvas((await canonCapture()).dataUrl, FRAME_MAX_DIM) : grabRawFrame();
  const shot = cropToGuide(raw);
  if (state.beauty && window.YBColor) YBColor.faces(shot);   // dò khuôn mặt sẵn (mặt nạ mịn da) trong lúc khách chụp tiếp
  return shot;
}
const prepSecs = () => CFG.prepSeconds || CFG.countdownSeconds || 3;
// Bấm chụp = tự chạy cả loạt: đếm ngược → flash → chụp, lặp tới khi đủ tấm. Trong lúc chạy nút chụp bị khoá.
async function runCaptureFlow() {
  if (state.busy || (!state.stream && !state.usingCanon)) return;
  const m = state.mode, run = state.runId;
  state.busy = true;
  renderCapPanel();
  try {
    if (m.kind === 'photo') {
      const cap = capTotal(m);
      if (!state.captured || state.captured.length >= cap) state.captured = [];
      while (state.captured.length < cap) {
        if (!(await runCountdown(prepSecs(), run))) return;
        const shot = await captureOneShot();
        if (run !== state.runId) return;
        state.captured.push(shot);
        renderCapPanel();
        if (state.captured.length < cap) await wait(600); // xem nhanh ảnh vừa chụp rồi qua tấm sau
      }
      state.selOrder = null; state.sessionAnim = null; state.framePreviews = {};
      // Chụp đủ → nút "Tiếp tục chọn ảnh" bật (renderCapPanel ở finally); khách tự bấm.
    } else if (m.kind === 'video') {
      if (!(await runCountdown(CFG.countdownSeconds || 3, run))) return;
      const dataUrl = await recordVideo();
      if (run !== state.runId) return;
      state.lastOutput = { dataUrl, kind: 'video' };
      openPrintScreen();
    } else {
      // gif / boomerang: đếm ngược 1 lần rồi chụp loạt → ghép ảnh động → màn lấy ảnh (không có bản in)
      if (!(await runCountdown(CFG.countdownSeconds, run))) return;
      state.rawFrames = await captureBurst(m.frames, m.frameDelay);
      if (run !== state.runId) return;
      state.captured = []; state.sessionAnim = null;
      show('processing');
      $('#proc-text').textContent = 'Đang tạo ảnh động…';
      await wait(60);
      state.lastOutput = await composeOutput();
      if (run !== state.runId) return;
      openPrintScreen();
    }
  } catch (err) {
    console.error(err);
    if (run === state.runId) { alert('Có lỗi khi chụp: ' + err.message); show('capture'); }
  } finally {
    if (run === state.runId) { state.busy = false; renderCapPanel(); }
  }
}
$('#btn-capture').addEventListener('click', runCaptureFlow);
$('#btn-cap-next').addEventListener('click', () => { if (!state.busy) openSelectScreen(); });

// ---- Quay video ngắn (webcam hoặc liveview Canon) → WebM ----
async function recordVideo() {
  const m = state.mode;
  const secs = m.seconds || 6;
  const fps = m.fps || 15;
  const src = state.usingCanon ? liveImg : video;
  const sw = src.naturalWidth || src.videoWidth || 1280;
  const sh = src.naturalHeight || src.videoHeight || 720;
  const c = document.createElement('canvas');
  c.width = Math.min(sw, 1280);
  c.height = Math.round(c.width * sh / sw) || 720;
  const ctx = c.getContext('2d');
  const stream = c.captureStream(fps);
  let mime = 'video/webm;codecs=vp9'; if (!window.MediaRecorder || !MediaRecorder.isTypeSupported(mime)) mime = 'video/webm';
  const rec = new MediaRecorder(stream, { mimeType: mime });
  const chunks = [];
  rec.ondataavailable = (e) => { if (e.data && e.data.size) chunks.push(e.data); };
  const stopped = new Promise((res) => { rec.onstop = res; });
  // chỉ báo đang quay
  countdownEl.classList.add('show'); countdownEl.textContent = 'REC';
  rec.start();
  const t0 = Date.now();
  const mirror = !state.usingCanon && CFG.camera.mirror;
  await new Promise((resolve) => {
    const draw = () => {
      try {
        if (mirror) { ctx.save(); ctx.translate(c.width, 0); ctx.scale(-1, 1); ctx.drawImage(src, 0, 0, c.width, c.height); ctx.restore(); }
        else ctx.drawImage(src, 0, 0, c.width, c.height);
      } catch (_e) {}
      const left = Math.ceil((secs * 1000 - (Date.now() - t0)) / 1000);
      countdownEl.textContent = Math.max(0, left) + 's';
      if (Date.now() - t0 >= secs * 1000) { resolve(); return; }
      setTimeout(draw, 1000 / fps);
    };
    draw();
  });
  countdownEl.classList.remove('show');
  rec.stop();
  await stopped;
  const blob = new Blob(chunks, { type: 'video/webm' });
  return await new Promise((res) => { const r = new FileReader(); r.onload = () => res(r.result); r.readAsDataURL(blob); });
}

// ---- 4.4 Chọn ảnh ----
// Lưới 3 cột ô 3:2; mỗi ô = 2 nút anh em (chọn · Chụp lại), không lồng button trong button.
// Kiểu chụp = chọn → chọn sẵn tất cả (màn này để xem lại + chụp lại từng tấm).
function selNeed(m = state.mode) { return Math.min(m.select || capTotal(m), (state.captured || []).length || capTotal(m)); }
function openSelectScreen() {
  const m = state.mode;
  if (!m || !state.captured || !state.captured.length) { openCaptureScreen(); return; }
  const need = selNeed(m), cap = state.captured.length;
  if (!state.selOrder) state.selOrder = need >= cap ? state.captured.map((_, i) => i) : [];
  $('#select-sub').textContent = need < cap
    ? `Chạm để chọn ${need} ảnh · bấm Chụp lại nếu chưa ưng tấm nào`
    : 'Chưa ưng tấm nào thì bấm Chụp lại trên tấm đó';
  $('#sel-prev-title').textContent = 'Xem trước bản in · ' + m.name;
  setLbl($('#btn-select-continue'), m.idPhoto ? 'In ảnh thẻ' : 'Tiếp tục');
  const grid = $('#select-grid');
  grid.innerHTML = '';
  state.captured.forEach((cv, idx) => {
    const cell = document.createElement('div');
    cell.className = 'sel-cell';
    cell.innerHTML = `<button type="button" class="sel-pick" aria-label="Chọn ảnh ${idx + 1}"><img alt="" src="${shotThumb(cv, 520)}"></button>` +
      `<span class="sel-order"></span>` +
      `<button type="button" class="sel-retake" aria-label="Chụp lại ảnh ${idx + 1}"><svg><use href="#i-redo"/></svg>Chụp lại</button>`;
    cell.querySelector('.sel-pick').addEventListener('click', () => toggleSelect(idx));
    cell.querySelector('.sel-retake').addEventListener('click', () => retakeOne(idx));
    grid.appendChild(cell);
  });
  refreshSel();
  show('select');
}
function toggleSelect(idx) {
  state.zoom = {};   // đổi ảnh đã chọn → bỏ độ phóng cũ
  const pos = state.selOrder.indexOf(idx);
  if (pos >= 0) state.selOrder.splice(pos, 1);
  else { if (state.selOrder.length >= selNeed()) return; state.selOrder.push(idx); }
  refreshSel();
}
function refreshSel() {
  const need = selNeed();
  [...$('#select-grid').children].forEach((cell, idx) => {
    const pos = state.selOrder.indexOf(idx);
    cell.classList.toggle('picked', pos >= 0);
    cell.querySelector('.sel-order').textContent = pos >= 0 ? (pos + 1) : '';
    cell.querySelector('.sel-pick').setAttribute('aria-pressed', pos >= 0 ? 'true' : 'false');
  });
  $('#select-count').textContent = `${state.selOrder.length}/${need}`;
  $('#btn-select-continue').disabled = state.selOrder.length !== need;
  updateSelPreview();
}
// Ảnh đã chọn theo thứ tự (ô chưa chọn = null → vẽ ô trống trong bản xem trước).
const pickedFrames = () => Array.from({ length: selNeed() }, (_, i) => (state.selOrder[i] != null ? state.captured[state.selOrder[i]] : null));
// Bản in thu nhỏ cỡ hiển thị (×devicePixelRatio) — dùng chính composeTemplate như bản in thật.
async function renderMini(em, cssW, frames) {
  if (!em || !(em.slots && em.canvas)) return null;
  const scale = Math.min(1, (cssW * (window.devicePixelRatio || 1)) / em.canvas.w);
  const c = await composeTemplate(em, { scale, frames, placeholder: true });
  return c.toDataURL('image/jpeg', 0.88);
}
let _selPrevRun = 0;
async function updateSelPreview() {
  const run = ++_selPrevRun, em = effectiveMode(), img = $('#sel-preview');
  const portrait = isPortrait(em);
  img.classList.toggle('portrait', portrait);
  try {
    let frames = pickedFrames();
    if (em && em.idPhoto) frames = await Promise.all(frames.map((f) => (f ? pidFrame(f, false).then((x) => x || f) : null)));   // ảnh thẻ: xem trước đã thay nền
    if (run !== _selPrevRun) return;
    const url = await renderMini(em, (portrait ? 14.84 : 23.44) * uPx(), frames);
    if (run === _selPrevRun && url) img.src = url;
  } catch (e) { console.warn('[xem trước]', e.message); }
}
$('#btn-select-continue').addEventListener('click', () => {
  if (state.selOrder.length !== selNeed()) return;
  if (state.mode && state.mode.idPhoto) { finishPhotoId(); return; }
  state.rawFrames = state.selOrder.map((i) => state.captured[i]);
  openDecor();
});

// Chụp lại 1 tấm: hộp thoại camera ngay trên màn Chọn ảnh (vẫn có viền nét đứt), thay ĐÚNG tấm N, giữ thứ tự đã chọn.
async function retakeOne(idx) {
  if (state.busy) return;
  const run = state.runId;
  state.busy = true; state.retaking = true;
  $('#cam-hint-top').textContent = `Chụp lại ảnh ${idx + 1} · đứng trong khung sáng`;
  $('#retake-modal').classList.add('show');
  mountCam($('#retake-host'));
  try {
    if (!state.stream && !state.usingCanon) await startCamera();
    applyLivePreviewFilter();
    if (await runCountdown(prepSecs(), run)) {
      const shot = await captureOneShot();
      if (run === state.runId) {
        state.captured[idx] = shot;
        state.zoom = {};
        state.sessionAnim = null; state.framePreviews = {}; state._shareRes = null;   // GIF / Boomerang / ô khung dùng tấm mới
      }
    }
  } catch (e) { if (run === state.runId) alert('Lỗi chụp lại: ' + e.message); }
  finally {
    state.retaking = false;
    $('#retake-modal').classList.remove('show');
    $('#cam-hint-top').textContent = camHint();
    mountCam($('#cam-host'));
    if (run === state.runId) { state.busy = false; if (_screen === 'select') openSelectScreen(); }
  }
}
$('#retake-cancel').addEventListener('click', () => abortRun());

/* ================= beauty (mịn da + làm nét) ================= */
const _beautyCache = new Map();
function clearBeautyCache() { _beautyCache.clear(); }

const newCanvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

// Làm nét cho BẢN IN (unsharp mask Gauss 3×3, ~0.8px ở 300dpi) — chạy SAU khi ảnh đã về đúng kích thước ô in,
// nên độ nét giữ nguyên tới giấy. threshold: chênh lệch nhỏ hơn ngưỡng (hạt nhiễu ISO, vùng da phẳng) không bị đẩy lên.
function printSharpen(g, w, h, amount, threshold = 4) {
  if (!(amount > 0) || w < 3 || h < 3) return;
  const img = g.getImageData(0, 0, w, h), d = img.data, s = new Uint8ClampedArray(d), row = w * 4;
  for (let y = 1; y < h - 1; y++) {
    for (let x = 1; x < w - 1; x++) {
      const i = (y * w + x) * 4;
      for (let c = 0; c < 3; c++) {
        const p = i + c;
        const blur = (4 * s[p] + 2 * (s[p - 4] + s[p + 4] + s[p - row] + s[p + row])
          + s[p - row - 4] + s[p - row + 4] + s[p + row - 4] + s[p + row + 4]) / 16;
        const diff = s[p] - blur, ad = diff < 0 ? -diff : diff;
        if (ad <= threshold) continue;
        d[p] = s[p] + amount * diff * (ad - threshold) / ad;
      }
    }
  }
  g.putImageData(img, 0, 0);
}

// Thu nhỏ chất lượng cao: giảm từng nấc ½ (mỗi nấc smoothing 'high') rồi về đúng W×H.
// Thu 1 lần từ ảnh 2400px xuống ô 600px làm mất chi tiết / răng cưa — đây là 1 nguyên nhân ảnh in bị bệt.
function resampleHQ(src, sx, sy, sw, sh, W, H) {
  let cur = src;
  while (sw / 2 >= W && sh / 2 >= H) {
    const nw = Math.round(sw / 2), nh = Math.round(sh / 2), c = newCanvas(nw, nh), g = c.getContext('2d');
    g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
    g.drawImage(cur, sx, sy, sw, sh, 0, 0, nw, nh);
    cur = c; sx = 0; sy = 0; sw = nw; sh = nh;
  }
  const out = newCanvas(W, H), g = out.getContext('2d');
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
  g.drawImage(cur, sx, sy, sw, sh, 0, 0, W, H);
  return out;
}

/* ---- Màu ảnh + mịn da (spec mục 15, quy tắc chất lượng R7 mục 16) — dựng bằng WebGL trong color-engine.js ----
   ảnh gốc → mịn da → Màu chuẩn của luồng → Bộ lọc khách chọn → Sáng/Ấm của khách → ảnh xuất.
   Cấu hình: CFG.color (giá trị gốc) + state.settings.color[luồng] (nhân viên chỉnh ở ⚙️ Cài đặt → Màu ảnh).
   state.filter = chip bộ lọc đang chọn { id, name } · state.adj = { b: Sáng −50…50, w: Ấm −50…50, m: Mịn da 0|1|2 }. */
const COLOR_FLOWS = ['normal', 'birthday', 'event', 'wedding', 'wedding2', 'students'];
const colorFlowId = () => (COLOR_FLOWS.includes(state.flowId) ? state.flowId : 'normal');
function colorCfg(flow = colorFlowId(), settings = state.settings) {
  const C = CFG.color || {}, saved = ((settings && settings.color) || {})[flow] || {};
  const filters = {};
  Object.keys(C.presets || {}).forEach((id) => { filters[id] = (saved.filters && saved.filters[id]) || C.presets[id] || {}; });
  const sd = saved.smoothDefault != null ? saved.smoothDefault : ((C.smoothDefault || {})[flow]);
  const df = saved.defaultFilter || (C.defaultFilter || {})[flow] || 'original';
  return { base: saved.base || {}, filters, smoothDefault: Math.max(0, Math.min(2, sd == null ? 1 : +sd || 0)), defaultFilter: df };
}
// Bộ lọc chọn sẵn đầu lượt: theo Cài đặt → Màu ảnh (hoặc config.js); bộ lọc đó không có ở luồng này → Gốc.
function defaultDecorFilter() {
  const list = decorFilters(), id = colorCfg().defaultFilter;
  return list.find((f) => f.id === id) || list[0];
}
const defaultAdj = () => ({ b: 0, w: 0, m: colorCfg().smoothDefault });
// Kiểu màu đang áp: 3 lớp chỉnh + mức mịn da. key = dấu vân tay để biết khi nào phải dựng lại ảnh.
function currentLook() {
  const cc = colorCfg(), a = state.adj || defaultAdj();
  const look = { stages: [cc.base, cc.filters[(state.filter && state.filter.id) || 'original'] || {}, { brightness: a.b || 0, warmth: a.w || 0 }], smooth: a.m || 0 };
  look.key = JSON.stringify(look);
  return look;
}
// Dò khuôn mặt (cho mặt nạ mịn da) của các ảnh sắp ghép — chạy 1 lần / ảnh, kết quả giữ theo ảnh.
async function ensureFaces(frames) {
  if (!state.beauty || !window.YBColor || !currentLook().smooth) return;
  await Promise.all((frames || []).filter(Boolean).map((f) => YBColor.faces(f)));
}
// Bản XEM TRƯỚC của một ảnh (cạnh dài ≤ CFG.color.previewMaxDim): chỉ để vẽ màn hình cho nhanh. Bản in không dùng bản này.
function previewProxy(src) {
  const max = (CFG.color && CFG.color.previewMaxDim) || 1600, k = max / Math.max(src.width, src.height);
  return k >= 1 ? src : resampleHQ(src, 0, 0, src.width, src.height, Math.round(src.width * k), Math.round(src.height * k));
}
// Ảnh để vẽ vào ô: đã chỉnh màu + mịn da (cache theo ảnh + kiểu màu). hq = true → dựng trên ẢNH GỐC (bản in, R7);
// hq = false → dựng trên bản xem trước. _fw/_fh = kích thước ảnh gốc (giới hạn phóng to tính theo ảnh gốc).
function frameFor(src, hq = true) {
  if (!src || src._pidFinal || !state.beauty || !window.YBColor) return src;   // ảnh thẻ đã tách nền: màu đã áp trước khi tách
  const look = currentLook();
  let e = _beautyCache.get(src);
  if (!e) { e = {}; _beautyCache.set(src, e); }
  if (!hq && !e.proxy) e.proxy = previewProxy(src);
  const base = hq ? src : e.proxy, slot = hq ? 'hi' : 'lo';
  const faces = look.smooth ? YBColor.facesCached(src) : null;
  const key = look.key + (faces ? '|f' : '');
  if (!e[slot] || e[slot].key !== key) {
    const out = YBColor.process(base, look, faces);
    out._fw = src.width; out._fh = src.height;
    e[slot] = { key, canvas: out };
  }
  return e[slot].canvas;
}
// Ghép bản in xong → bỏ bản đã chỉnh cỡ ảnh gốc (mỗi tấm ~100 MB với máy ảnh 24 MP); bản xem trước vẫn giữ.
function dropHiResCache() { _beautyCache.forEach((e) => { delete e.hi; }); }
/* ================= composition ================= */

function roundRectPath(ctx, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

// Draw a photo, cover-fit, with optional rounded corners + filter.
// filter = chuỗi CSS hoặc bộ lọc trong config { css, tint: { color, alpha, mode } } — tint = lớp ánh màu phủ lên ảnh
// (vd soft-light cam / xanh) để ấm / mát mà không đổi màu da như hue-rotate.
// Chất lượng: cắt đúng vùng cover từ ảnh gốc → thu nhỏ từng nấc (resampleHQ) về ĐÚNG kích thước ô → bộ lọc + ánh màu
// → làm nét cho bản in (printSharpen, CFG.output.sharpen) → dán vào khung. Ảnh nhỏ (thumb < 300×300) bỏ qua làm nét cho nhanh.
// zoom = { s, ox, oy } (phóng to bằng 2 ngón ở màn Trang trí): s = độ phóng 1–zMaxFor(), ox/oy = độ dời theo tỉ lệ ô ảnh.
function drawCover(ctx, src, dx, dy, dw, dh, filter, radius = 0, zoom = null) {
  const filterCss = filter && typeof filter === 'object' ? filter.css : filter;
  const tint = filter && typeof filter === 'object' ? filter.tint : null;
  const k = Math.abs(ctx.getTransform().a) || 1;   // bản thu nhỏ (composeTemplate scale) → dựng ô đúng số pixel thật
  const W = Math.max(1, Math.round(dw * k)), H = Math.max(1, Math.round(dh * k));
  const sw = src.width, sh = src.height;
  const scale = Math.max(W / sw, H / sh);
  const cw = W / scale, ch = H / scale;
  let cx0 = (sw - cw) / 2, cy0 = (sh - ch) / 2, cw2 = cw, ch2 = ch;
  if (zoom && (zoom.s > 1 || zoom.ox || zoom.oy)) {   // vùng cắt nhỏ lại theo độ phóng, tâm dời ngược hướng kéo
    // R7: chặn lần cuối theo px in thật của ô (dw×dh) — vd khách phóng xong rồi đổi sang khung có ô lớn hơn.
    const zs = Math.max(1, Math.min(zoom.s || 1, (src._fw || sw) / dw, (src._fh || sh) / dh));
    cw2 = cw / zs; ch2 = ch / zs;
    cx0 = Math.max(0, Math.min(sw - cw2, sw / 2 - (zoom.ox || 0) * cw / zs - cw2 / 2));
    cy0 = Math.max(0, Math.min(sh - ch2, sh / 2 - (zoom.oy || 0) * ch / zs - ch2 / 2));
  }
  const cell = resampleHQ(src, cx0, cy0, cw2, ch2, W, H);
  let out = cell;
  if (filterCss && filterCss !== 'none') {
    out = newCanvas(W, H);
    const fg = out.getContext('2d');
    fg.filter = filterCss; fg.drawImage(cell, 0, 0); fg.filter = 'none';
  }
  const og = out.getContext('2d');
  if (tint && tint.color && tint.alpha > 0) {
    og.save();
    og.globalCompositeOperation = tint.mode || 'soft-light';
    og.globalAlpha = tint.alpha;
    og.fillStyle = tint.color;
    og.fillRect(0, 0, W, H);
    og.restore();
  }
  const sharp = CFG.output && CFG.output.sharpen != null ? CFG.output.sharpen : 0.8;
  if ((k === 1 || ctx.canvas.__print) && W * H >= 90000) printSharpen(og, W, H, sharp);   // bản xem trước (thu nhỏ) bỏ làm nét cho nhanh
  ctx.save();
  if (radius > 0) roundRectPath(ctx, dx, dy, dw, dh, radius);
  else { ctx.beginPath(); ctx.rect(dx, dy, dw, dh); }
  ctx.clip();
  ctx.drawImage(out, dx, dy, dw, dh);
  ctx.restore();
}

// Vibrant diagonal gradient (tím → hồng → cam) for the print background.
function brandBgGradient(ctx, w, h) {
  const g = ctx.createLinearGradient(0, 0, w, h);
  g.addColorStop(0, CFG.brand.accent1);
  g.addColorStop(0.55, CFG.brand.accent2);
  g.addColorStop(1, CFG.brand.accent3 || CFG.brand.accent2);
  return g;
}

function fillBackground(ctx, w, h) {
  if (CFG.brand.frameStyle === 'white') { ctx.fillStyle = '#fff'; }
  else { ctx.fillStyle = brandBgGradient(ctx, w, h); }
  ctx.fillRect(0, 0, w, h);
}

function dateStr() {
  const d = new Date();
  return d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' });
}

// Tagline + dòng ngày/nội dung: ưu tiên cấu hình trong app (⚙️), rồi config, rồi ngày hôm nay.
function brandTagline() {
  const o = state.brandOverride;
  if (o && typeof o.tagline === 'string') return o.tagline;
  return CFG.brand.tagline || '';
}
function brandSub() {
  const o = state.brandOverride && state.brandOverride.subFooter;
  if (o != null && String(o).trim() !== '') return o;
  if (CFG.brand.subFooter) return CFG.brand.subFooter;
  return dateStr();
}

// Footer: brand name + gold divider + date + tagline. White text on gradient,
// accent text on white frames. `y` = vertical center of the footer band.
function drawBrand(ctx, cx, y, big) {
  const onGradient = CFG.brand.frameStyle !== 'white';
  const s = big ? 1 : 0.72; // scale for the narrow strip
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';

  const titleY = y - 48 * s;
  // Brand name in the brand blue.
  ctx.fillStyle = CFG.brand.brandTextColor || (onGradient ? '#ffffff' : CFG.brand.accent1);
  ctx.font = `800 ${Math.round(60 * s)}px "Segoe UI", sans-serif`;
  ctx.fillText(CFG.brand.footer, cx, titleY);

  // gold divider
  const lineW = 150 * s;
  ctx.strokeStyle = CFG.brand.gold || '#F7D774';
  ctx.lineWidth = Math.max(3 * s, 2);
  ctx.beginPath();
  ctx.moveTo(cx - lineW / 2, titleY + 34 * s);
  ctx.lineTo(cx + lineW / 2, titleY + 34 * s);
  ctx.stroke();

  // tagline (above the date)
  const tagline = brandTagline();
  if (tagline) {
    ctx.fillStyle = onGradient ? 'rgba(255,255,255,0.9)' : 'rgba(0,0,0,0.5)';
    ctx.font = `italic 500 ${Math.round(22 * s)}px "Segoe UI", sans-serif`;
    ctx.fillText(tagline, cx, titleY + 66 * s);
  }

  // date at the very bottom
  const sub = brandSub();
  ctx.fillStyle = onGradient ? 'rgba(255,255,255,0.92)' : 'rgba(0,0,0,0.55)';
  ctx.font = `600 ${Math.round(24 * s)}px "Segoe UI", sans-serif`;
  ctx.fillText(sub, cx, titleY + 100 * s);
}

// Load an image once and cache it (used for PNG frame overlays + logo).
const _imgCache = {};
function loadImage(src) {
  if (_imgCache[src]) return _imgCache[src];
  const p = (async () => {
    let realSrc = src;
    // Ảnh khung NGOÀI (file:// hoặc đường dẫn tuyệt đối Windows) → đọc qua tiến trình
    // chính thành dataURL để tránh "tainted canvas" làm hỏng xuất/in ảnh.
    if (/^file:/i.test(src) || /^[a-zA-Z]:[\\/]/.test(src)) {
      try {
        const r = await window.booth.readImage(src);
        if (r && r.ok && r.dataUrl) realSrc = r.dataUrl;
      } catch (_e) {}
    }
    return await new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error('Không nạp được ảnh: ' + src));
      img.src = realSrc;
    });
  })();
  _imgCache[src] = p;
  return p;
}

/* ================= nhiều khung cho một kiểu chụp (mode.frames[]) ================= */
// frames[0] = khung mặc định. Mỗi khung được ghi đè các trường dưới đây (KHÔNG ghi đè captureCount/select).
const FRAME_OVERRIDES = ['background', 'logo', 'texts', 'showBrand', 'canvas', 'slots', 'paper', 'noRotate', 'cut2inch', 'qr', 'textGroup', 'brand'];
function readJSON(key) { try { return JSON.parse(localStorage.getItem(key) || '{}') || {}; } catch (_e) { return {}; } }
const getFrameVis = () => readJSON('booth.frameHidden');      // { frameId: true(ẩn)/false(hiện) } — ghi đè riêng từng khung
const getFrameGroupsOn = () => readJSON('booth.frameGroups'); // { quockhanh: true, 'event:orientation': true, … }
function frameGroupKey(f) { return f.holiday || (f.event ? 'event:' + f.event : null); }
function isFrameHidden(f) {
  const own = getFrameVis();
  if (Object.prototype.hasOwnProperty.call(own, f.id)) return !!own[f.id];
  const g = frameGroupKey(f);
  if (g) return !getFrameGroupsOn()[g];   // khung dịp lễ / sự kiện: theo công tắc nhóm (mặc định tắt)
  return !!f.hidden;
}
// Khung đang hiện cho khách (khung mặc định luôn hiện). Luồng sự kiện → CHỈ khung sự kiện gán cho kiểu đó.
function modeFrames(m, includeHidden) {
  if (state.flow && m) {   // chỉ khung CÙNG SỐ ẢNH với lượt chụp (ảnh đã chụp xong trước khi chọn khung)
    const n = m.select || m.captureCount || 1, all = eventFramesFor(state.flow, m);
    let same = all.filter((f) => framePhotos(CFG.modes.find((x) => x.id === m.id) || m, f) === n);
    // chỉ khung CÙNG HÌNH ô ảnh với viền nét đứt lúc chụp (ảnh chụp ô gần vuông không đặt vào khung 3:2 → khỏi bị cắt)
    const R = m.guideRatio || frameGuideRatio(m) || PRINT_RATIO;
    const fit = same.filter((f) => Math.abs((Number(f.guideRatio) || PRINT_RATIO) / R - 1) < 0.02);
    if (fit.length) same = fit;
    return same.length ? same : all;
  }
  const list = ownAndMergedFrames(m);
  return includeHidden ? list : list.filter((f, i) => i === 0 || !isFrameHidden(f));
}
// Khung của kiểu chụp + khung của các kiểu gộp vào nó (mode.mergeInto, vd Chia Đôi → Ngọt Ngào).
// Khung gộp được "đóng gói" kèm giá trị gốc của kiểu nguồn (overlay, canvas, slots, chữ…) để áp lên kiểu đích
// vẫn ra đúng thiết kế cũ; chữ vẫn theo nhóm của kiểu nguồn (textGroup mặc định = id kiểu nguồn).
const _mergedFrame = new WeakMap();
function ownAndMergedFrames(m) {
  const own = Array.isArray(m && m.frames) ? m.frames : [];
  if (!m || m.kind !== 'photo') return own;
  const n = m.select || m.captureCount || 1;
  const extra = [];
  CFG.modes.forEach((src) => {
    if (src.mergeInto !== m.id || !Array.isArray(src.frames)) return;
    src.frames.forEach((f) => {
      if (framePhotos(src, f) === n) extra.push(mergedFrame(src, f));   // chỉ khung cùng số ảnh
    });
  });
  return extra.length ? own.concat(extra) : own;
}
// Trùng tên với khung của kiểu đích (vd 2 bản "Save The Date – Trắng") → thêm "· Cắt đôi" cho dễ phân biệt.
function mergedName(src, f) {
  const t = CFG.modes.find((x) => x.id === src.mergeInto);
  const dup = t && Array.isArray(t.frames) && t.frames.some((x) => x.name === f.name);
  return dup ? f.name + ' · Cắt đôi' : f.name;
}
function mergedFrame(src, f) {
  let mf = _mergedFrame.get(f);
  if (!mf) {
    mf = { textGroup: src.id };
    FRAME_OVERRIDES.forEach((k) => { if (src[k] !== undefined) mf[k] = src[k]; });
    mf = Object.assign(mf, f, { overlay: f.overlay || src.overlay, name: mergedName(src, f) });
    _mergedFrame.set(f, mf);
  }
  return mf;
}
// Khung mặc định: frames[0], hoặc khung sự kiện đang bật có defaultForEvent.
function defaultFrame(m) {
  if (state.flow && m) {   // luồng sự kiện: khung mặc định của sự kiện cho kiểu này
    const list = eventFramesFor(state.flow, m), id = frameAlias(state.flow.defaultFrame && state.flow.defaultFrame[m.id]);
    return list.find((f) => f.id === id) || list[0] || null;
  }
  const vis = modeFrames(m);
  return vis.find((f, i) => i > 0 && f.defaultForEvent) || vis[0] || null;
}
function currentFrame(m = state.mode) {
  const list = state.flow ? modeFrames(m) : ownAndMergedFrames(m);
  return list.find((f) => f.id === state.frameId) || defaultFrame(m);
}
// Mode đã áp 1 khung (không sửa object gốc trong config). Giữ nguyên m.id.
function applyFrame(m, fr) {
  if (!m || !fr) return m;
  const out = Object.assign({}, m, { overlay: fr.overlay || m.overlay, frameId: fr.id, frameName: fr.name });
  FRAME_OVERRIDES.forEach((k) => { if (fr[k] !== undefined) out[k] = fr[k]; });
  if (fr.textColor && out.texts) out.texts = out.texts.map((t) => Object.assign({}, t, { color: fr.textColor }));
  if (fr.std) Object.assign(out, stdOverrides(fr));
  return out;
}
// Bản in chuẩn (CFG.printStd, YoungBooth_UI_Redesign_Spec.md mục 6): ô ảnh + dải dưới theo KIỂU BẢN IN của khung
// (A/B/C/F), khung chỉ góp màu nền, màu chữ, PNG hoạ tiết. Logo · chữ · QR do drawStdBand vẽ.
function stdOverrides(fr) {
  const L = CFG.printStd.layouts[fr.std];
  const portrait = L.canvas.h > L.canvas.w;
  return { std: fr.std, ink: fr.ink, stripInk: fr.stripInk || null, canvas: L.canvas, slots: L.slots, overlay: fr.overlay || null,
    logo: null, qr: false, showBrand: false, cut2inch: undefined, stripCut: fr.std === 'C',
    paper: portrait ? '4x6' : '6x4', noRotate: !portrait };
}
// ---- Chữ riêng của luồng trên khung YoungBooth (chủ app 15/11/2026, luồng Students) ----
// Khung chuẩn (std): dải chữ = tên trường / khẩu hiệu thay cho tên khung / ngày. Khung thiết kế riêng: vẽ 2 dòng vào khoảng trống
// (chỗ logo + QR cũ — luồng này không in logo/QR) theo toạ độ từng khung. Khung của trường (frames.json) đã có tên → không vẽ.
const FLOW_CAPTION = {
  students: {
    name: 'Trường THPT Quỳnh Lưu 4', motto: 'Thắp sáng ước mơ',
    frames: {   // cx = tâm (mỗi phần tử 1 cột) · y = đường chân dòng tên · size = cỡ dòng tên · ink = màu theo khung
      'A-blue-stars':   { cx: [820], w: 820, y: 1098, size: 44, ink: '#2b4a80', ink2: '#5a7fb8' },
      'A-blue-roses':   { cx: [1240], w: 330, y: 1102, size: 34, ink: '#33518a', ink2: '#6a86b8' },
      'B-old-but-gold': { cx: [590], y: 1652, size: 42, ink: '#6b3f2e', ink2: '#9a6a4a' },
      'B-good-vibes':   { cx: [580], y: 1648, size: 42, ink: '#34528f', ink2: '#6a86c0' },
      'B-love-me-red':  { cx: [765], w: 350, y: 1700, size: 32, ink: '#fbeede', ink2: '#f2cfc0' },
      'C-valentine':    { cx: [300, 900], y: 1528, size: 36, ink: '#a8323a', ink2: '#b85656' },
    },
  },
};
const flowCaption = () => (state.flow && FLOW_CAPTION[state.flowId]) || null;
function drawFlowCaption(ctx, m) {
  const fc = flowCaption(), p = fc && m && fc.frames[m.frameId];
  if (!p) return;
  const lines = [[fc.name, '700', p.size, '"Be Vietnam Pro", Arial, sans-serif', p.ink, 0],
    [fc.motto, '700', Math.round(p.size * 0.95), '"Dancing Script", cursive', p.ink2 || p.ink, Math.round(p.size * 1.15)]];
  ctx.save(); ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  for (const cx of p.cx) for (const [s, w, px, ff, col, dy] of lines) {
    let size = px; ctx.font = w + ' ' + size + 'px ' + ff;
    const maxW = p.w || (m.canvas.w / p.cx.length) * 0.8;
    while (size > px * 0.6 && ctx.measureText(s).width > maxW) { size -= 2; ctx.font = w + ' ' + size + 'px ' + ff; }
    ctx.fillStyle = col; ctx.fillText(s, cx, p.y + dy);
  }
  ctx.restore();
}
// Luồng đang chạy không in logo YoungBooth + QR lên ảnh (hiện: Students). QR ở màn In để khách tải ảnh vẫn giữ.
const hideBrand = () => !!(state.flow && state.flow.hideBrand);
function effectiveMode(m = state.mode) { return m ? applyFrame(m, currentFrame(m)) : m; }

/* ================= LUỒNG SỰ KIỆN (SPEC-LUONG-SU-KIEN.md) =================
   Cài đặt (booth-settings.json, sửa ở webadmin / Cài đặt): eventMode { enabled, activeEventId } + events[].
   state.flow = sự kiện ĐANG ÁP DỤNG (null = luồng thường). Chỉ đổi khi ở màn chờ — không đổi giữa lượt chụp. */
state.flow = null; state.flowPending = false; state.printCount = 0;
// Tìm khung theo id: khung thường (modes[].frames) rồi thư viện khung sự kiện (eventFrames).
const frameAlias = (id) => (id && (CFG.frameAliases || {})[id]) || id;   // id khung đã bỏ → khung thay thế
function getFrameById(id) {
  id = frameAlias(id);
  if (!id) return null;
  for (const m of CFG.modes) { const f = (Array.isArray(m.frames) ? m.frames : []).find((x) => x.id === id); if (f) return f; }
  // khung riêng của luồng đang chạy đứng trước (Wedding 2 có thể chép khung Wedding giữ nguyên id rồi sửa)
  const own = ((CFG.flowFrames || {})[state.flowId] || []).find((x) => x.id === id);
  const f = own || (CFG.eventFrames || []).find((x) => x.id === id)
    || Object.values(CFG.flowFrames || {}).reduce((hit, list) => hit || list.find((x) => x.id === id), null);
  if (!f) console.warn('[khung] không có khung', id);
  return f || null;
}
// Khung của sự kiện cho 1 kiểu chụp; không có khung hợp lệ → khung mặc định của kiểu đó (không bao giờ kẹt).
// Khung của kiểu gộp (vd Chia Đôi trong Ngọt Ngào) cũng hợp lệ — đóng gói kèm giá trị của kiểu nguồn.
function eventFramesFor(ev, m) {
  const ids = (ev.frames && ev.frames[m.id]) || [];
  const own = Array.isArray(m.frames) ? m.frames : [];
  const srcs = CFG.modes.filter((s) => s.mergeInto === m.id);
  const list = [];
  ids.map(getFrameById).forEach((f) => {
    if (!f) return;
    if (own.includes(f) || f.mode === m.id) { list.push(f); return; }
    const src = srcs.find((s) => (Array.isArray(s.frames) && s.frames.includes(f)) || f.mode === s.id);
    if (src) list.push(mergedFrame(src, f));
  });
  return list.length ? list : own.slice(0, 1);
}
// Sự kiện cũ có chọn kiểu đã gộp (vd Chia Đôi) → chuyển sang kiểu đích (Ngọt Ngào), gộp danh sách khung
// + khung mặc định. Trả về bản sao (không sửa cài đặt gốc).
function foldMergedModes(ev) {
  const to = (id) => (CFG.modes.find((m) => m.id === id) || {}).mergeInto || id;
  const keys = (ev.modes || []).concat(Object.keys(ev.frames || {}), Object.keys(ev.defaultFrame || {}));
  if (!keys.some((id) => to(id) !== id)) return ev;
  const frames = Object.assign({}, ev.frames), def = Object.assign({}, ev.defaultFrame);
  Object.keys(frames).forEach((id) => {
    const t = to(id);
    if (t === id) return;
    const cur = frames[t] || [];
    frames[t] = cur.concat((frames[id] || []).filter((x) => !cur.includes(x)));
    delete frames[id];
  });
  Object.keys(def).forEach((id) => {
    const t = to(id);
    if (t === id) return;
    if (!def[t]) def[t] = def[id];
    delete def[id];
  });
  const modes = [...new Set((ev.modes || []).map(to))];
  return Object.assign({}, ev, { modes, frames, defaultFrame: def });
}
function inSchedule(ev, now = Date.now()) {
  const sc = ev.schedule || {};
  const a = sc.startAt ? Date.parse(sc.startAt) : NaN, b = sc.endAt ? Date.parse(sc.endAt) : NaN;
  return !(a === a && now < a) && !(b === b && now > b);
}
// Hồ sơ sự kiện của luồng Sự kiện (đã kiểm tra hợp lệ) hoặc null. KHÔNG xét lịch chạy (schedule): admin chọn luồng
// Sự kiện thì booth giữ nguyên luồng đó, không tự đổi theo giờ. Chỉ hồ sơ thiếu/hỏng → null.
function activeEvent(settings = state.settings) {
  const em = settings && settings.eventMode;
  if (!em || !(em.enabled || flowCfg(settings).def === 'event')) return null;
  let ev = (settings.events || []).find((e) => e && e.id === em.activeEventId);
  if (!ev) return null;
  ev = foldMergedModes(ev);
  const modes = (ev.modes || []).map((id) => CFG.modes.find((m) => m.id === id))
    .filter((m) => m && (m.kind === 'photo' || ev.allowAnimated !== false));
  if (!modes.length) return null;
  return Object.assign({}, ev, { _modes: modes });
}
// Lý do sự kiện không chạy (hiện cảnh báo đỏ trong Cài đặt).
function eventProblem(settings = state.settings) {
  const em = settings && settings.eventMode;
  if (!em || !em.enabled) return '';
  const ev = (settings.events || []).find((e) => e && e.id === em.activeEventId);
  if (!ev) return 'Đã bật luồng sự kiện nhưng chưa chọn sự kiện hợp lệ → đang chạy luồng thường.';
  if (!activeEvent(settings)) return 'Sự kiện "' + ev.name + '" chưa có kiểu chụp hợp lệ → đang chạy luồng thường.';
  return '';
}
// Số ảnh khác nhau của 1 khung (frames[].photos; không ghi → số ảnh mặc định của kiểu chụp).
function framePhotos(m, f) { return (f && Number(f.photos)) || m.select || m.captureCount || 1; }
// Luồng sự kiện: số tấm chụp/chọn THEO KHUNG MẶC ĐỊNH của sự kiện (vd khung dải 3 ảnh → Nhật Ký chụp 5 chọn 3).
// Trả về bản sao kiểu chụp (không sửa config); khung khác số ảnh không hiện trong bảng "Chọn khung" của lượt đó.
function eventMode(m) {
  const ev = state.flow;
  if (!ev || !m || m.kind !== 'photo') return m;
  const list = eventFramesFor(ev, m), id = frameAlias(ev.defaultFrame && ev.defaultFrame[m.id]);
  const n = framePhotos(m, list.find((f) => f.id === id) || list[0]);
  const sel = m.select || m.captureCount || 1, cap = m.captureCount || sel;
  if (n === sel) return m;
  return Object.assign({}, m, { select: n, captureCount: n + Math.max(0, cap - sel),
    desc: String(m.desc || '').replace(/\d+\s*ảnh/, n + ' ảnh') });
}
// Kiểu chụp khách thấy: luồng thường = tất cả; sự kiện = event.modes (+ GIF/Boomerang nếu cho phép).
function flowModes() {
  const ev = state.flow;
  if (!ev) return CFG.modes.filter((m) => !m.mergeInto);   // kiểu đã gộp (Chia Đôi) không hiện thẻ riêng
  const names = (FLOW_COPY[state.flowId] || {}).modeNames || {};
  const list = ev._modes.map(eventMode).map((m) => (names[m.id] ? Object.assign({}, m, { name: names[m.id] }) : m));
  if (ev.allowAnimated !== false) CFG.modes.forEach((m) => { if (m.kind !== 'photo' && !list.some((x) => x.id === m.id)) list.push(m); });
  return list;
}
// Nạp khung sự kiện khai báo ngoài app (frames.json trong C:\YoungBooth-Frames\events\<bộ>\) vào CFG.eventFrames.
async function loadExternalEventFrames() {
  if (!window.booth.eventFrames) return;
  try {
    const list = await window.booth.eventFrames();
    if (!Array.isArray(list)) return;
    CFG.eventFrames = (CFG.eventFrames || []).filter((f) => !f.source);   // bỏ bản nạp lần trước
    const ids = new Set(CFG.eventFrames.map((f) => f.id));
    list.forEach((f) => { if (f && f.id && !ids.has(f.id)) { CFG.eventFrames.push(f); ids.add(f.id); } });
  } catch (_e) {}
}
/* ================= NHIỀU LUỒNG CHỤP (YoungBooth_UI_Redesign_Spec.md mục 11) =================
   Cấu hình (booth-settings.json, sửa trong ⚙️ Cài đặt → Luồng chụp): flows { default, enabled { normal, birthday, wedding } }
   + eventMode { enabled, activeEventId } cho luồng Sự kiện (hồ sơ sự kiện, webadmin dùng chung).
   Chỉ 1 luồng bật → Màn chờ vào thẳng luồng đó. Từ 2 luồng → Màn chờ → "Hôm nay bạn chụp cho dịp gì?".
   state.flow = luồng đang chạy (null = Normal); state.flowId = id luồng. Đổi cấu hình chỉ áp ở màn chờ. */
const FLOW_DEFS = [
  { id: 'normal', name: 'Normal', label: 'Thường ngày', desc: 'Chụp vui cùng bạn bè, gia đình', icon: 'i-cam' },
  { id: 'birthday', name: 'Birthday', label: 'Sinh nhật', desc: 'Khung riêng cho tiệc sinh nhật', icon: 'i-cake' },
  { id: 'event', name: 'Event', label: 'Sự kiện', desc: 'Khung riêng của sự kiện', icon: 'i-star' },
  { id: 'wedding', name: 'Wedding', label: 'Wedding', desc: 'Khung riêng cho tiệc cưới', icon: 'i-rings' },
  // Wedding 2 (chủ app 28/12/2026): bản sao luồng Wedding để chủ app cập nhật khung liên tục và chạy riêng.
  // Cấu hình y hệt Wedding (tên/ngày cưới riêng, màn chờ cưới, chữ thương hiệu góc, album Gallery, sticker, màu).
  // Khung: C:\YoungBooth-Frames\flows\wedding2\frames.json. Ảnh màn chờ: home\wedding2.png|jpg (chưa có → dùng home\wedding.*).
  { id: 'wedding2', name: 'Wedding 2', label: 'Wedding', desc: 'Khung cưới riêng (bản cập nhật liên tục)', icon: 'i-rings' },
  { id: 'students', name: 'Students', label: 'Students', desc: 'Khung riêng cho học sinh, sinh viên', icon: 'i-grad' },
  { id: 'photoid', name: 'PhotoID', label: 'Ảnh thẻ', desc: 'Chụp ảnh thẻ Nam / Nữ, nền trắng hoặc xanh', icon: 'i-idcard' },
];
/* ---- Luồng PhotoID (ảnh thẻ, chủ app 01/12/2026) ----
   Khách: Bắt đầu → chọn kiểu Nam / Nữ → chọn nền Trắng / Xanh. Admin bật/tắt từng kiểu + từng nền trong
   ⚙️ Cài đặt → Luồng chụp (booth-settings.json → flows.photoid { genders { male, female }, backgrounds { white, blue } }).
   Sau đó: chụp 3 tấm trong viền 2:3 (có oval đặt mặt) → chọn 1 (xem trước đã thay nền) → tách nền trên ảnh gốc
   (renderer/photo-id.js, MediaPipe chạy trên máy) → in 4 ảnh 4 × 6 cm đúng kích thước thật trên tờ 4 × 6 inch dọc. */
const PHOTO_ID = {
  genders: [{ id: 'male', name: 'Nam' }, { id: 'female', name: 'Nữ' }],
  backgrounds: [{ id: 'white', name: 'Nền trắng', color: '#FFFFFF' }, { id: 'blue', name: 'Nền xanh', color: '#3B7DD8' }],
};
// Cấu hình đang lưu: kiểu / nền nào khách được chọn. Chưa lưu hoặc tắt hết một nhóm → mở tất cả của nhóm đó.
function photoIdCfg(settings = state.settings) {
  const c = (((settings && settings.flows) || {}).photoid) || {};
  const pick = (list, src) => {
    const on = list.filter((x) => !src || src[x.id] !== false);
    return on.length ? on : list.slice();
  };
  return { genders: pick(PHOTO_ID.genders, c.genders), backgrounds: pick(PHOTO_ID.backgrounds, c.backgrounds) };
}
CFG.flowFrames = { birthday: [], wedding: [], wedding2: [], students: [] };
// Các luồng kiểu Wedding: dùng chung mọi hành vi của luồng cưới (màn chờ, chữ tên/ngày, góc thương hiệu, album, sticker).
const WEDDING_FLOWS = ['wedding', 'wedding2'];
function isWeddingFlow(id = state.flowId) { return WEDDING_FLOWS.includes(id); }
// Máy chưa từng lưu flows → suy từ eventMode cũ (đang bật sự kiện = chỉ chạy sự kiện, giữ đúng hành vi trước đây).
// Mỗi lúc chỉ chạy 1 luồng = flows.default (admin chọn trong Cài đặt → Luồng chụp). Luồng này CỐ ĐỊNH cho tới khi
// admin chọn luồng khác — không tự về Normal (không theo công tắc cũ, không theo lịch sự kiện).
function flowCfg(settings = state.settings) {
  const s = settings || {}, em = s.eventMode || {}, f = s.flows;
  let def = f && f.default;
  if (!FLOW_DEFS.some((d) => d.id === def)) def = em.enabled ? 'event' : 'normal';
  const on = {};
  FLOW_DEFS.forEach((d) => { on[d.id] = d.id === def; });
  return { def, on, activeEventId: em.activeEventId || '' };
}
// Luồng khách thấy: đúng 1 luồng admin chọn. Ngoại lệ duy nhất: luồng Sự kiện mà hồ sơ sự kiện bị xoá / chưa có
// kiểu chụp → không chạy được, tạm dùng Normal (Cài đặt hiện cảnh báo đỏ).
function enabledFlows(settings = state.settings) {
  const c = flowCfg(settings);
  const def = c.def === 'event' && !activeEvent(settings) ? 'normal' : c.def;
  return [FLOW_DEFS.find((d) => d.id === def)];
}
const FLOWS_WITH_NORMAL_FRAMES = ['students', 'wedding', 'wedding2'];   // luồng có thêm toàn bộ khung Normal sau khung riêng (Wedding: chủ app 25/11/2026 — TrueLove chỉ có 1 khung cưới)
// Khung Normal xếp ĐẦU nhóm "Khung YoungBooth" (ngay sau khung riêng của trường) theo từng luồng — chủ app 15/11/2026.
const FLOW_NORMAL_FIRST = {};
// Kiểu chụp của luồng chỉ hiện ĐÚNG các khung Normal này (cùng khung riêng của trường). Khung vẫn còn ở luồng Normal.
// Students · Dịu Dàng: [] = không khung Normal nào — "Âm Nhạc" và "Tem Thư" đã có bản riêng có tên trường (frames.json của luồng).
const FLOW_NORMAL_ONLY = { students: { F: [] } };
// Nhãn nhóm ở danh sách chọn khung (chỉ luồng có cả khung riêng + khung Normal): khung riêng = f.group (frames.json),
// khung Normal = "Khung YoungBooth". Luồng khác → null (không chia nhóm).
function frameGroupLabel(f) {
  if (!state.flow || !FLOWS_WITH_NORMAL_FRAMES.includes(state.flowId) || !f) return null;
  return f.flow === state.flowId ? (f.group || (isWeddingFlow() ? 'Khung cưới' : 'Khung riêng')) : 'Khung YoungBooth';
}
const flowFramesOf = (id, modeId) => ((CFG.flowFrames || {})[id] || []).filter((f) => !modeId || f.mode === modeId);
// Sinh nhật / Đám cưới: dựng "hồ sơ" từ khung riêng của luồng — cùng khuôn với hồ sơ sự kiện để dùng chung cách chọn khung,
// chữ, thanh toán (kind: 'flow' = không phải sự kiện thật). Kiểu chụp = các kiểu có khung riêng; chưa có khung nào → đủ 4 kiểu
// (dùng khung mặc định của kiểu, Cài đặt có cảnh báo).
function makeFlowObj(id, settings = state.settings) {
  if (id === 'normal') return null;
  if (id === 'event') return activeEvent(settings);
  const def = FLOW_DEFS.find((d) => d.id === id);
  const pay = (settings && settings.payment) || {};
  if (id === 'photoid') {   // không dùng kiểu chụp / khung thường — màn chọn kiểu vẽ riêng (buildPhotoIdGrid)
    return { id, kind: 'flow', name: def.label, _modes: [], frames: {}, defaultFrame: {}, photoId: photoIdCfg(settings), hideBrand: true,
      texts: {}, payment: { enabled: !!pay.enabled }, allowAnimated: false, print: {}, gallery: { public: true },
      theme: { style: 'youngbooth' }, home: { title: def.label }, title: '', date: '' };
  }
  const photo = CFG.modes.filter((m) => m.kind === 'photo' && !m.mergeInto);
  // Students (chủ app 14/11/2026): chọn khung GIỐNG luồng Normal — đủ 4 kiểu, mỗi kiểu = khung riêng của luồng (đứng đầu)
  // + mọi khung của Normal. Sinh nhật / Đám cưới giữ cách cũ: chỉ kiểu có khung riêng, chỉ khung riêng.
  const withNormal = FLOWS_WITH_NORMAL_FRAMES.includes(id);
  const withFrames = withNormal ? photo : photo.filter((m) => flowFramesOf(id, m.id).length);
  const frames = {};
  photo.forEach((m) => {
    // khung riêng xếp theo nhóm (vd mọi khung "THPT Quỳnh Lưu 4" liền nhau, nhóm xuất hiện trước đứng trước) — luôn trên khung Normal
    const ownList = flowFramesOf(id, m.id), order = [];
    ownList.forEach((f) => { const g = f.group || ''; if (!order.includes(g)) order.push(g); });
    const own = ownList.slice().sort((a, b) => order.indexOf(a.group || '') - order.indexOf(b.group || '')).map((f) => f.id);
    let normal = withNormal ? ownAndMergedFrames(m).filter((f, i) => i === 0 || !isFrameHidden(f)).map((f) => f.id) : [];
    const first = (FLOW_NORMAL_FIRST[id] || []).filter((x) => normal.includes(x));   // khung Normal đẩy lên đầu nhóm YoungBooth
    normal = first.concat(normal.filter((x) => !first.includes(x)));
    const only = (FLOW_NORMAL_ONLY[id] || {})[m.id];   // kiểu chụp chỉ giữ vài khung Normal (bỏ các khung còn lại khỏi luồng này)
    if (only) normal = normal.filter((x) => only.includes(x));
    // khung riêng khai "replaces": id khung Normal → bản Normal đó ẩn ở luồng này (vd Wedding: Sao Xanh có tên cô dâu chú rể)
    const replaced = new Set(ownList.map((f) => f.replaces).filter(Boolean));
    normal = normal.filter((x) => !replaced.has(x));
    frames[m.id] = [...new Set(own.concat(normal))];
  });
  return { id, kind: 'flow', name: def.label, _modes: withFrames.length ? withFrames : photo, frames, defaultFrame: {},
    hideBrand: id === 'students',   // Students: bản in KHÔNG có logo YoungBooth + QR (chủ app 14/11/2026) — khung của trường
    cornerBrand: isWeddingFlow(id),  // Wedding: KHÔNG QR, chỉ 1 chữ thương hiệu nhỏ ở góc phải dưới tờ in (chủ app 28/11/2026)
    texts: isWeddingFlow(id) ? weddingTexts(flowTitleName(id, settings)) : {}, payment: { enabled: !!pay.enabled }, allowAnimated: false, print: {}, gallery: { public: true },
    theme: { style: 'youngbooth' }, home: { title: def.label }, title: flowTitleName(id, settings), date: flowDate(id, settings) };
}
// Chữ chung của MỌI khung luồng Wedding (chủ app 28/11/2026): admin nhập 1 lần "Tên cô dâu & chú rể" + ngày cưới
// trong Cài đặt → Luồng chụp → mọi khung đổi theo. Ô chữ của khung theo id:
//   names = "Lan & Nam" · name1 / name2 = 2 tên (tách ở "&") · conn = "&" · mono1 / mono2 = chữ cái đầu của TÊN GỌI
//   (từ cuối: Hoàng Long → L) · date = ngày cưới theo kiểu của khung (texts[].dateFmt, mặc định "dd.mm.yyyy").
function weddingTexts(title) {
  const parts = String(title || '').normalize('NFC').split(/\s*&\s*/).map((s) => s.trim()).filter(Boolean);
  const a = parts[0] || 'Cô Dâu', b = parts.slice(1).join(' & ') || (parts[0] ? '' : 'Chú Rể');
  const ini = (s) => { const w = s.split(/\s+/).filter(Boolean).pop() || ''; return w ? w[0].toLocaleUpperCase('vi') : ''; };
  return { names: b ? a + ' & ' + b : a, name1: a, name2: b, conn: b ? '&' : '', mono1: ini(a), monoConn: b ? '&' : '', mono2: b ? ini(b) : '' };
}
// 'YYYY-MM-DD' (trống = hôm nay) → theo mẫu dd / mm / yyyy, vd "dd.mm.yyyy" · "dd/mm/yyyy" · "dd . mm . yyyy".
function formatFlowDate(iso, fmt) {
  const d = /^\d{4}-\d{2}-\d{2}$/.test(iso || '') ? iso.split('-') : null;
  const now = new Date(), p = (n) => String(n).padStart(2, '0');
  const [y, m, dd] = d || [String(now.getFullYear()), p(now.getMonth() + 1), p(now.getDate())];
  // MONTH = tên tháng tiếng Anh viết HOA (OCTOBER) · Month = viết thường (October) — thay sau cùng.
  const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][+m - 1] || '';
  return String(fmt || 'dd.mm.yyyy').replace('dd', dd).replace('mm', m).replace('yyyy', y)
    .replace('MONTH', MON.toUpperCase()).replace('Month', MON);
}
// Ngày admin nhập cho luồng (hiện ở màn chờ Wedding) — 'YYYY-MM-DD' hoặc ''.
function flowDate(id, settings = state.settings) {
  const v = ((((settings && settings.flows) || {}).dates || {})[id] || '').trim();
  return /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : '';
}
// Tên admin nhập cho luồng (Sinh nhật: tên bé · Đám cưới: tên cô dâu & chú rể). Bản cũ lưu flows.birthdayName.
function flowTitleName(id, settings = state.settings) {
  const f = (settings && settings.flows) || {};
  return ((f.names || {})[id] || (id === 'birthday' ? f.birthdayName : '') || '').trim();
}
// Mã sự kiện gửi cho main (thư mục lưu ảnh, thanh toán, gallery riêng) — chỉ hồ sơ sự kiện thật.
const eventIdOf = () => (state.flow && state.flow.kind !== 'flow' ? state.flow.id : undefined);
async function loadFlowFrames() {
  if (!window.booth.flowFrames) return;
  try { const r = await window.booth.flowFrames(); if (r && typeof r === 'object') CFG.flowFrames = Object.assign({ birthday: [], wedding: [], wedding2: [], students: [] }, r); } catch (_e) {}
}

let _flowKey = null, _thumbChain = Promise.resolve();
state.thumbCache = {};
// Áp cấu hình luồng ở màn chờ. Nhiều luồng → màn chờ chung (Normal), khách chọn dịp sau khi chạm Bắt đầu.
function applyFlow(force) {
  const list = enabledFlows();
  const homeId = list.length === 1 ? list[0].id : 'normal';
  const home = list.length === 1 ? makeFlowObj(homeId) : null;
  const key = JSON.stringify([list.map((d) => d.id), home, CFG.flowFrames]);
  state.flowPending = false;
  state.flowList = list;
  if (!force && key === _flowKey) {   // cấu hình không đổi: chỉ trả về luồng của màn chờ (khách trước có thể đã chọn dịp khác)
    if (state.flowId !== state.homeFlowId) setFlow(state.homeFlow, state.homeFlowId);
    return;
  }
  _flowKey = key; state.thumbCache = {};
  state.homeFlow = home; state.homeFlowId = homeId;
  renderEventHome(home);
  setFlow(home, homeId);
}
// Đổi luồng đang chạy: giao diện, chip màn chờ, thẻ kiểu chụp + ảnh mẫu khung (dựng 1 lần cho mỗi luồng, lần lượt).
function setFlow(obj, id) {
  state.flow = obj; state.flowId = id;
  applyEventTheme(obj);
  document.body.classList.toggle('flow-wedding', isWeddingFlow(id));
  document.body.classList.toggle('flow-wedding2', id === 'wedding2');   // dấu "W2" mờ góc trái dưới màn chờ (chỉ nhân viên để ý)
  document.body.classList.toggle('flow-photoid', id === 'photoid');   // ô ảnh chụp / chọn ảnh dọc 2:3   // màn chờ Wedding giao diện đỏ đô nhạt riêng
  const cached = state.thumbCache[id];
  state.modeThumbs = cached ? cached.thumbs : {}; state.flowFan = cached ? cached.fan : null;
  renderHomeFan();
  renderWeddingHome();
  renderHomeChips();
  buildModeGrid();
  resetConsent();
  updatePrintBtn();
  if (cached) return;
  _thumbChain = _thumbChain.then(async () => {
    if (state.flowId !== id || state.thumbCache[id]) return;
    await buildModeThumbs();
    if (state.flowId !== id) return;
    state.thumbCache[id] = { thumbs: state.modeThumbs, fan: state.flowFan };
    buildModeGrid(); renderHomeFan();
  }).catch(() => {});
}
function maybeApplyFlow() {
  const atHome = screens.home && screens.home.classList.contains('active');
  if (atHome && !state.busy) applyFlow(); else state.flowPending = true;
}
// Nút bắt đầu: vào thẳng màn chọn kiểu của luồng admin đang chạy (luồng chỉ có 1 kiểu → vào chụp luôn).
// Không còn màn "Chọn dịp" — màn chờ đã là của luồng đang chạy.
function startFlow() {
  buildSourceBar();
  enterFlow();
}
function enterFlow() {
  if (state.flowId === 'photoid') { enterPhotoId(); return; }
  const list = flowModes();
  if (state.flow && list.length === 1) { chooseMode(list[0]); return; }
  buildModeGrid(); show('mode');
}
// Sự kiện giao diện riêng (theme.style = 'custom')? Mặc định giữ giao diện YoungBooth như luồng thường.
const customUI = (ev) => !!(ev && ev.theme && ev.theme.style === 'custom');
function applyEventTheme(ev) {
  const b = document.body;
  b.classList.toggle('event-yb', !!ev && !customUI(ev));   // giao diện YoungBooth: chỉ ẩn ưu đãi + thêm dòng tên sự kiện
  const badge = $('#home-ev-badge');
  if (badge) badge.textContent = ev && !customUI(ev) ? ((ev.home && ev.home.title) || ev.name) : '';
  ev = customUI(ev) ? ev : null;                            // màu / màn chờ riêng chỉ khi giao diện riêng
  b.classList.toggle('event-mode', !!ev);
  const t = (ev && ev.theme) || {};
  const set = (k, v) => { if (v) b.style.setProperty(k, v); else b.style.removeProperty(k); };
  set('--ev-bg', ev ? (t.background || '#f4eefb') : '');
  set('--ev-accent', ev ? (t.accent || '#8d6ccf') : '');
  set('--ev-text', ev ? (t.textColor || '#2e2240') : '');
  set('--ev-img', ev && t.backgroundImage ? 'url("' + String(t.backgroundImage).replace(/"/g, '%22') + '")' : '');
  set('--ev-font', ev && t.font ? '"' + t.font + '", var(--font)' : '');
  const title = document.querySelector('#screen-mode .screen-title');
  if (title) {
    if (!title.dataset.orig) title.dataset.orig = title.innerHTML;
    const copy = state.flow && FLOW_COPY[state.flowId];
    title.innerHTML = ev ? esc(ev.name) + '<span>Chọn kiểu chụp</span>'
      : copy && copy.mode ? esc(copy.mode(state.flow.kind === 'flow' ? state.flow.title : state.flow.name)) + '<span>Chạm vào một khung</span>'
      : title.dataset.orig;
  }
}
// Màn chờ sự kiện: logo, tiêu đề, lời chào, nút lớn, dải xem trước khung của sự kiện.
function renderEventHome(ev) {
  const box = $('#home-event');
  if (!box) return;
  if (!customUI(ev)) { box.innerHTML = ''; return; }
  const h = ev.home || {}, t = ev.theme || {};
  const thumbs = [];
  ev._modes.forEach((m) => eventFramesFor(ev, m).forEach((f) => {
    const src = f.thumb || (f.overlay || m.overlay);
    if (src && !thumbs.includes(src)) thumbs.push(src);
  }));
  const strip = thumbs.length ? `<div class="ev-strip"><div class="ev-track${thumbs.length > 3 ? ' run' : ''}">` +
    (thumbs.length > 3 ? thumbs.concat(thumbs) : thumbs).map((u) => `<img src="${esc(u)}" alt="">`).join('') + '</div></div>' : '';
  box.innerHTML =
    (t.logo ? `<img class="ev-logo" src="${esc(t.logo)}" alt="">` : '') +
    `<h1 class="ev-title">${esc(h.title || ev.name)}</h1>` +
    (h.subtitle ? `<p class="ev-sub">${esc(h.subtitle)}</p>` : '') +
    (h.welcome ? `<p class="ev-welcome">${esc(h.welcome)}</p>` : '') +
    `<button class="btn btn-primary btn-cta" id="btn-ev-start" type="button"><span class="lbl">${esc(h.buttonLabel || 'CHỤP ẢNH')}</span></button>` +
    strip +
    (h.showYoungBoothBrand !== false ? '<div class="ev-powered">Powered by <b>YOUNG BOOTH</b></div>' : '');
  box.querySelectorAll('img').forEach((im) => im.addEventListener('error', () => im.remove()));
  $('#btn-ev-start').addEventListener('click', startFlow);
}
// Giới hạn số lần In mỗi lượt (sự kiện). 0 = không giới hạn.
function printLimit() {
  const p = state.flow && state.flow.print;
  const n = p ? Number(p.maxPrintsPerSession) || 0 : 0;
  return n > 0 ? n : 0;
}
const printsLeft = () => { const lim = printLimit(); return lim ? Math.max(0, lim - (state.printCount || 0)) : Infinity; };
function updatePrintBtn() {
  const b = $('#btn-print');
  if (!b) return;
  const left = printsLeft();
  b.disabled = left === 0;
  setLbl(b, left === 0 ? 'Đã in đủ' : 'In ảnh');
}

// Font tiếng Việt nhúng sẵn — nạp trước khi vẽ chữ lên canvas (canvas không tự đợi font → vẽ bằng font dự phòng).
// Danh sách lấy từ CHÍNH chữ của mọi khung (font + độ đậm + nghiêng), gồm cả khung sự kiện nạp từ frames.json;
// mỗi kiểu chỉ nạp 1 lần, gọi lại sau khi có khung mới thì nạp thêm phần còn thiếu.
const _fontLoads = new Map();
function ensureFrameFonts() {
  const specs = new Set(['400 48px "YB Script"', '400 32px "YB Serif"', '600 32px "YB Serif"', '700 32px "YB Serif"',
    '700 48px "Dancing Script"', '400 48px "Great Vibes"', '700 32px "Oswald"', '800 32px "Baloo 2"',
    '700 32px "Noto Serif"', '800 32px "Be Vietnam Pro"', 'italic 800 32px "Be Vietnam Pro"',
    '600 32px "Be Vietnam Pro"']);   // dải chữ bản in chuẩn: YB Serif 600 (dòng chính) + Be Vietnam Pro 600 (dòng phụ)
  const addTexts = (texts) => (texts || []).forEach((t) => {
    if (t && t.ff) specs.add((t.italic ? 'italic ' : '') + (t.weight || '400') + ' 32px ' + t.ff);
  });
  (CFG.modes || []).forEach((m) => {
    addTexts(m.texts);
    (Array.isArray(m.frames) ? m.frames : []).forEach((f) => addTexts(f.texts));
  });
  (CFG.eventFrames || []).forEach((f) => addTexts(f.texts));
  specs.forEach((s) => {
    if (!_fontLoads.has(s)) _fontLoads.set(s, document.fonts.load(s, 'Thư Huỳnh Như ĐỘC LẬP Ệ ấ ư <3').catch(() => null));
  });
  return Promise.all(_fontLoads.values());
}

/* ================= 4.5 TRANG TRÍ / CHỌN KHUNG =================
   Bên trái: bản in xem trước lớn (ngang 600px · dọc 300px) + lớp sticker đặt theo % toạ độ (đúng vị trí ở mọi cỡ).
   Panel phải: 3 tab Khung / Bộ lọc / Sticker. Khung = bản in thu nhỏ THẬT (ảnh khách + bộ lọc đang chọn).
   Luồng sự kiện: tab Khung chỉ có khung sự kiện của kiểu đó; chỉ 1 khung → ẩn tab Khung. */
const _decorRun = { main: 0, tiles: 0 };
function openDecor() {
  const m = state.mode;
  if (!m) return;
  const frames = modeFrames(m), showFrames = frames.length > 1;
  const tabs = $('#decor-tabs');
  tabs.querySelector('[data-tab="frame"]').hidden = !showFrames;
  tabs.classList.toggle('n2', !showFrames);
  if (!state.decorTab || (state.decorTab === 'frame' && !showFrames)) state.decorTab = showFrames ? 'frame' : 'filter';
  try { $('#decor-stage').classList.toggle('portrait', isPortrait(effectiveMode())); } catch (e) { console.error('[trang trí] khung dọc/ngang', e); }
  show('decor');
  // Mỗi phần chạy riêng: 1 phần lỗi không làm trống cả màn (bản in lớn + danh sách khung luôn được dựng).
  const step = (name, fn) => { try { fn(); } catch (e) { console.error('[trang trí] ' + name + ': ' + (e && (e.stack || e.message))); } };
  step('tab', renderDecorTabs);
  step('bộ lọc', renderDecorFilters);
  step('sticker', renderStickerPicker);
  step('sticker đã dán', renderStickers);
  step('nút in', updatePrintBtn);
  step('số bản', renderCopies);
  step('phóng', () => { state.zoomSlot = -1; showRing(null); renderZoomUI(); });
  step('bản in', () => { renderDecorPreview().catch((e) => console.error('[trang trí] bản in: ' + (e && (e.stack || e.message)))); });
  step('khung', () => { renderDecorFrames().catch((e) => console.error('[trang trí] khung: ' + (e && (e.stack || e.message)))); });
}
function renderDecorTabs() {
  $('#decor-tabs').querySelectorAll('button').forEach((b) => b.setAttribute('aria-selected', b.dataset.tab === state.decorTab ? 'true' : 'false'));
  document.querySelectorAll('.decor-pane').forEach((p) => p.classList.toggle('show', p.dataset.pane === state.decorTab));
}
$('#decor-tabs').addEventListener('click', (e) => {
  const b = e.target.closest('button[data-tab]');
  if (!b || b.hidden) return;
  state.decorTab = b.dataset.tab;
  renderDecorTabs();
});
// Bản in lớn: vẽ ở đúng cỡ hiển thị (nhanh); bản in thật dựng lại full 300 dpi khi bấm In ảnh.
async function renderDecorPreview() {
  const run = ++_decorRun.main, em = effectiveMode(), stage = $('#decor-stage');
  stage.classList.toggle('portrait', isPortrait(em));
  try {
    const url = await renderMini(em, (isPortrait(em) ? 23.44 : 46.88) * uPx());
    if (run === _decorRun.main && url) $('#decor-img').src = url;
  } catch (e) { console.warn('[trang trí]', e.message); }
}
// Ô khung thu nhỏ (ngang 130px · dọc 76px), cache theo khung + bộ lọc trong lượt.
async function framePreview(m, f) {
  const key = f.id + '|' + currentLook().key;
  if (state.framePreviews[key]) return state.framePreviews[key];
  const em = applyFrame(m, f);
  if (em.overlay) { try { await loadImage(em.overlay); } catch (_e) { console.warn('[frame] thiếu PNG', f.id, em.overlay); return 'missing'; } }
  try {
    const url = await renderMini(em, (isPortrait(em) ? 5.94 : 10.16) * uPx());
    return url ? (state.framePreviews[key] = url) : null;
  } catch (e) { console.warn('[frame]', f.id, e.message); return null; }
}
async function renderDecorFrames() {
  const m = state.mode, box = $('#decor-frames');
  if (!m) return;
  const run = ++_decorRun.tiles;
  const list = modeFrames(m), cur = currentFrame(m);
  box.innerHTML = '';
  let lastGroup = null;
  const tiles = list.map((f) => {
    const g = frameGroupLabel(f);
    if (g && g !== lastGroup) {   // tiêu đề nhóm (luồng Students: khung của trường ở trên, khung YoungBooth ở dưới)
      const h = document.createElement('div');
      h.className = 'frame-group'; h.textContent = g;
      box.appendChild(h);
    }
    lastGroup = g;
    const em = applyFrame(m, f);
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'frame-tile' + (cur && f.id === cur.id ? ' on' : '');
    b.dataset.id = f.id;
    b.innerHTML = `<span class="ph"><img class="${isPortrait(em) ? 'portrait' : ''}" alt=""></span><span class="nm">${esc(f.name)}</span>`;
    b.addEventListener('click', () => pickFrame(f));
    box.appendChild(b);
    return { f, b };
  });
  for (const { f, b } of tiles) {   // thay dần bằng ảnh thật của khách (không chặn giao diện)
    if (run !== _decorRun.tiles) return;
    const url = await framePreview(m, f);
    if (run !== _decorRun.tiles) return;
    if (url === 'missing') { b.classList.add('missing'); b.disabled = true; b.querySelector('.nm').textContent = f.name + ' · thiếu file'; }
    else if (url) b.querySelector('img').src = url;
  }
}
function pickFrame(f) {
  const cur = currentFrame();
  if (cur && f.id === cur.id) return;
  state.frameId = f.id;   // sticker + độ phóng giữ nguyên
  showRing(null);
  $('#decor-frames').querySelectorAll('.frame-tile').forEach((t) => t.classList.toggle('on', t.dataset.id === f.id));
  renderDecorPreview();
}
// Chip đang chọn đảo màu thành trắng trên ink (không nhầm với khung đang chọn).
// Dưới chip: "Chỉnh nhanh" của khách — Sáng (−50…50) · Ấm (−50…50) · Mịn da (Tắt / Nhẹ / Vừa) + "Về mặc định" (spec 15.1).
// Khách KHÔNG có lối vào 15 thanh của nhân viên.
const SMOOTH_NAMES = ['Tắt', 'Nhẹ', 'Vừa'];
// Mịn da kéo liên tục 0…2 (0 = Tắt · 1 = Nhẹ · 2 = Vừa, ở giữa là mức trung gian); hiện tên mức gần nhất + %.
const smoothLabel = (v) => (v <= 0 ? SMOOTH_NAMES[0] : (v < 1.5 ? SMOOTH_NAMES[1] : SMOOTH_NAMES[2]) + ' · ' + Math.round(v * 50) + '%');
const ADJ_DEFS = [
  ['b', 'Sáng', -50, 50, (v) => (v > 0 ? '+' : '') + v, 1],
  ['w', 'Ấm', -50, 50, (v) => (v > 0 ? '+' : '') + v, 1],
  ['m', 'Mịn da', 0, 2, smoothLabel, 0.02],
];
function lookChanged(final) {   // đang kéo: chỉ vẽ lại bản lớn · thả tay / đổi chip: dựng lại cả ô khung thu nhỏ
  state.sessionAnim = null;     // màu áp cho cả GIF / Boomerang
  schedulePreview();
  if (final) { state.framePreviews = {}; renderDecorFrames(); }
}
function renderDecorFilters() {
  const box = $('#decor-filters');
  if (!state.adj) state.adj = defaultAdj();
  if (!decorFilters().some((f) => state.filter && f.id === state.filter.id)) state.filter = defaultDecorFilter();
  box.innerHTML = '';
  const chips = document.createElement('div');
  chips.className = 'filter-chips';
  decorFilters().forEach((f) => {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.className = 'filter-chip' + (state.filter && f.id === state.filter.id ? ' active' : '');
    chip.textContent = f.name;
    chip.addEventListener('click', () => {
      if (state.filter && state.filter.id === f.id) return;
      state.filter = f;
      chips.querySelectorAll('.filter-chip').forEach((c) => c.classList.toggle('active', c === chip));
      lookChanged(true);
    });
    chips.appendChild(chip);
  });
  box.appendChild(chips);

  const adj = document.createElement('div');
  adj.className = 'adj-box';
  adj.innerHTML = '<div class="adj-head"><span class="overline">Chỉnh nhanh</span><button type="button" class="adj-reset" id="adj-reset">Về mặc định</button></div>';
  const sync = () => {
    const d = defaultAdj(), a = state.adj;
    adj.querySelector('#adj-reset').disabled = a.b === d.b && a.w === d.w && a.m === d.m;
    ADJ_DEFS.forEach(([k, , , , fmt]) => {
      adj.querySelector(`[data-adj="${k}"]`).value = a[k];
      adj.querySelector(`[data-adj-val="${k}"]`).textContent = fmt(a[k]);
    });
  };
  ADJ_DEFS.forEach(([k, label, min, max, , step]) => {
    const row = document.createElement('label');
    row.className = 'adj-row';
    row.innerHTML = `<span class="adj-top"><span>${label}</span><span class="adj-val" data-adj-val="${k}"></span></span>` +
      `<input type="range" min="${min}" max="${max}" step="${step}" data-adj="${k}" aria-label="${label}">`;
    const inp = row.querySelector('input');
    inp.addEventListener('input', () => { state.adj[k] = +inp.value; sync(); lookChanged(false); });
    inp.addEventListener('change', () => lookChanged(true));
    adj.appendChild(row);
  });
  adj.querySelector('#adj-reset').addEventListener('click', () => { state.adj = defaultAdj(); sync(); lookChanged(true); });
  box.appendChild(adj);
  sync();
}

// ---- Sticker: bấm để dán · chạm để chọn · kéo để đổi chỗ · núm góc để đổi cỡ ----
// state.stickers = [{ src, x, y, w, rot }] — x, y = tâm theo tỉ lệ tờ in (0–1); w = bề rộng theo tỉ lệ bề rộng tờ.
// Chủ app 29/11/2026: MỌI luồng chụp (Normal · Students · Wedding · Sinh nhật · Sự kiện) có CÙNG bộ sticker
// (toàn bộ CFG.stickers.images). Chỉ khác thứ tự: luồng Wedding đưa bộ cô dâu – chú rể lên đầu, luồng khác xếp bộ đó
// sau Love · Mimi & Neko · Journal (trước bộ Đáng yêu cũ).
const WEDDING_STICKERS = 'stickers/wedding/';
const AFTER_WEDDING_SET = 'stickers/journal/';   // luồng khác: bộ Wedding chen ngay sau bộ Journal
function stickerImages() {   // màn khách không dùng emoji (R4)
  const all = ((CFG.stickers && CFG.stickers.images) || []).slice();
  if (isWeddingFlow()) return all;
  const wd = all.filter((s) => s.startsWith(WEDDING_STICKERS));
  const rest = all.filter((s) => !s.startsWith(WEDDING_STICKERS));
  let at = -1;
  rest.forEach((s, i) => { if (s.startsWith(AFTER_WEDDING_SET)) at = i; });
  rest.splice(at + 1, 0, ...wd);
  return rest;
}
function renderStickerPicker() {
  const box = $('#decor-stickers');
  box.innerHTML = '';
  const list = stickerImages();
  if (!list.length) { box.innerHTML = '<p class="pane-empty">Chưa có bộ sticker.</p>'; return; }
  list.forEach((src) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.setAttribute('aria-label', 'Dán sticker');
    b.innerHTML = `<img alt="" src="${esc(src)}">`;
    b.addEventListener('click', () => addSticker(src));
    box.appendChild(b);
  });
}
function addSticker(src) {
  const portrait = isPortrait(effectiveMode());
  const n = state.stickers.length;
  const st = { src, x: 0.5 + ((n % 3) - 1) * 0.08, y: 0.42 + ((n % 2) ? 0.06 : 0), w: portrait ? 0.3 : 0.18, rot: 0 };
  state.stickers.push(st);
  state.stickerSel = st;
  renderStickers();
}
function renderStickers() {
  const layer = $('#decor-layer');
  layer.querySelectorAll('.dst').forEach((d) => d.remove());
  (state.stickers || []).forEach((st) => {
    const el = document.createElement('div');
    el.className = 'dst' + (st === state.stickerSel ? ' on' : '');
    el.innerHTML = `<img alt="" src="${esc(st.src)}"><span class="xd" role="button" aria-label="Xoá sticker"><svg><use href="#i-close"/></svg></span>` +
      `<span class="rz" aria-hidden="true"><svg><use href="#i-resize"/></svg></span>`;
    placeSticker(el, st);
    el.addEventListener('pointerdown', (e) => {
      if (e.target.closest('.xd')) {   // nút ✕ góc trên phải: xoá sticker này
        e.preventDefault(); e.stopPropagation();
        state.stickers = state.stickers.filter((s) => s !== st);
        if (state.stickerSel === st) state.stickerSel = null;
        renderStickers();
        return;
      }
      dragSticker(e, st, el, e.target.closest('.rz') ? 'resize' : 'move');
    });
    layer.appendChild(el);
  });
  $('#decor-undo').disabled = !state.stickers.length;
  $('#decor-del').disabled = !state.stickerSel;
}
function placeSticker(el, st) {
  el.style.left = (st.x * 100) + '%';
  el.style.top = (st.y * 100) + '%';
  el.style.width = (st.w * 100) + '%';
  el.style.transform = `translate(-50%, -50%) rotate(${st.rot || 0}deg)`;
}
function dragSticker(e, st, el, type) {
  e.preventDefault(); e.stopPropagation();
  if (state.stickerSel !== st) {
    state.stickerSel = st;
    $('#decor-layer').querySelectorAll('.dst').forEach((d) => d.classList.toggle('on', d === el));
    $('#decor-del').disabled = false;
  }
  const r = $('#decor-stage').getBoundingClientRect();
  const fx = (e.clientX - r.left) / r.width - st.x, fy = (e.clientY - r.top) / r.height - st.y;
  try { el.setPointerCapture(e.pointerId); } catch (_e) {}
  const move = (ev) => {
    const px = (ev.clientX - r.left) / r.width, py = (ev.clientY - r.top) / r.height;
    if (type === 'move') { st.x = Math.max(0, Math.min(1, px - fx)); st.y = Math.max(0, Math.min(1, py - fy)); }
    else {
      const d = Math.max(Math.abs(px - st.x) * r.width, Math.abs(py - st.y) * r.height);
      st.w = Math.max(0.05, Math.min(0.9, (d * 2) / r.width));
    }
    placeSticker(el, st);
  };
  const up = () => { el.removeEventListener('pointermove', move); el.removeEventListener('pointerup', up); el.removeEventListener('pointercancel', up); };
  el.addEventListener('pointermove', move);
  el.addEventListener('pointerup', up);
  el.addEventListener('pointercancel', up);
}
// ---- Số bản in (mặc định 1, + / −) — chọn trước khi bấm In ảnh ----
// Tối đa CFG.maxCopies; sự kiện giới hạn in (maxPrintsPerSession) → không vượt số bản còn lại của lượt.
const maxCopiesNow = () => Math.max(0, Math.min(CFG.maxCopies || 10, printsLeft()));
function renderCopies() {
  const max = maxCopiesNow();
  state.copies = Math.max(max ? 1 : 0, Math.min(state.copies || 1, max));
  $('#copies-val').textContent = state.copies;
  $('#copies-dec').disabled = state.copies <= 1;
  $('#copies-inc').disabled = state.copies >= max;
  const lim = printLimit();
  $('#copies-note').textContent = lim ? (max > 0 ? `Còn ${printsLeft()} bản in cho lượt này` : 'Đã in đủ số bản của sự kiện') : '';
}
$('#copies-inc').addEventListener('click', () => { state.copies = (state.copies || 1) + 1; renderCopies(); });
$('#copies-dec').addEventListener('click', () => { state.copies = (state.copies || 1) - 1; renderCopies(); });

// ---- Phóng to bằng 2 ngón trên ảnh (chỉ kiểu ảnh; GIF / Boomerang không có) ----
// Chụm/mở 2 ngón = phóng 1–3 lần quanh điểm giữa 2 ngón · 1 ngón kéo = chọn phần muốn giữ · chạm đúp = đặt lại.
// state.zoom[i] = { s, ox, oy } theo ẢNH thứ i đã chọn (Nhật Ký: 2 dải cùng 1 ảnh đổi cùng nhau). Bản in thật dùng chung số này.
// R7 (spec 16.2): độ phóng tối đa tính theo ẢNH THẬT, không cố định 3× — không cho phóng tới mức phải kéo giãn
// điểm ảnh khi in: zMax = min(3, ảnh / ô in @300dpi). Ảnh fi nằm ở nhiều ô (Nhật Ký) → lấy ô lớn nhất.
const ZCAP = 3;
function zMaxFor(fi) {
  const em = effectiveMode(), frames = state.rawFrames || [], src = frames[fi];
  if (!em || !em.slots || !src) return 1;
  let zm = ZCAP;
  em.slots.forEach((s, i) => { if (i % frames.length === fi) zm = Math.min(zm, src.width / s.w, src.height / s.h); });
  return Math.max(1, zm);
}
let ZG = null, _lastTap = null, _pvBusy = false, _pvAgain = false, _zAtMax = false;
async function schedulePreview() {   // vẽ lại bản lớn khi đang thao tác: không chồng lệnh vẽ
  if (_pvBusy) { _pvAgain = true; return; }
  _pvBusy = true;
  try { do { _pvAgain = false; await renderDecorPreview(); } while (_pvAgain); } finally { _pvBusy = false; }
}
function zClamp(z, zmax) {
  const s = Math.max(1, Math.min(zmax, z.s)), m = (s - 1) / 2, c = (v) => Math.max(-m, Math.min(m, v));
  return { s, ox: c(z.ox), oy: c(z.oy) };
}
// Ô ảnh dưới điểm chạm (toạ độ px in của khung đang chọn).
function slotAt(clientX, clientY) {
  const em = effectiveMode(), r = $('#decor-stage').getBoundingClientRect();
  if (!em || !em.slots || !em.canvas || !r.width) return null;
  const px = (clientX - r.left) / r.width * em.canvas.w, py = (clientY - r.top) / r.height * em.canvas.h;
  const i = em.slots.findIndex((s) => px >= s.x && px <= s.x + s.w && py >= s.y && py <= s.y + s.h);
  if (i < 0) return null;
  const s = em.slots[i], kx = r.width / em.canvas.w, ky = r.height / em.canvas.h;
  return { i, fi: i % Math.max(1, (state.rawFrames || []).length), em,
    rect: { left: r.left + s.x * kx, top: r.top + s.y * ky, width: s.w * kx, height: s.h * ky },
    pct: { l: s.x / em.canvas.w * 100, t: s.y / em.canvas.h * 100, w: s.w / em.canvas.w * 100, h: s.h / em.canvas.h * 100 } };
}
function showRing(hit) {
  let ring = $('#slot-ring');
  if (!ring) {   // phòng hờ: lớp bị dọn mất khung viền → tạo lại
    ring = document.createElement('div'); ring.className = 'slot-ring'; ring.id = 'slot-ring'; ring.hidden = true;
    $('#decor-layer').prepend(ring);
  }
  ring.hidden = !hit;
  if (!hit) return;
  Object.assign(ring.style, { left: hit.pct.l + '%', top: hit.pct.t + '%', width: hit.pct.w + '%', height: hit.pct.h + '%' });
}
function renderZoomUI() {
  const z = state.zoom[state.zoomSlot];
  $('#decor-reset').disabled = !z;
  const hint = $('#decor-hint');
  hint.classList.remove('warn');
  hint.textContent = (_zAtMax && state.zoomSlot >= 0) ? 'Đã phóng to tối đa để giữ ảnh nét' : 'Chụm/mở 2 ngón trên ảnh để phóng to · kéo để chọn phần muốn giữ';
}
// tried = độ phóng khách đang cố kéo tới (trước khi chặn) → chạm giới hạn thì hiện câu nhắc, kể cả khi ảnh không phóng được (zMax = 1).
function zSet(fi, z, tried) {
  const zmax = zMaxFor(fi), want = tried != null ? tried : z.s;
  _zAtMax = want > 1.001 && want >= zmax - 0.001;
  z = zClamp(z, zmax);
  if (z.s === 1 && Math.abs(z.ox) < 1e-4 && Math.abs(z.oy) < 1e-4) delete state.zoom[fi]; else state.zoom[fi] = z;
  renderZoomUI();
  schedulePreview();
}
function zDone() {   // xong thao tác → ô khung thu nhỏ cập nhật theo độ phóng mới
  state.framePreviews = {};
  renderDecorFrames();
}
function zBegin() {
  ZG.z0 = state.zoom[ZG.fi] || { s: 1, ox: 0, oy: 0 };
  ZG.p0 = [...ZG.pts.values()].map((p) => ({ ...p }));
}
$('#decor-layer').addEventListener('pointerdown', (e) => {
  if (e.target !== e.currentTarget) return;   // chạm sticker → sticker tự xử lý
  if (state.stickerSel) { state.stickerSel = null; renderStickers(); }
  const hit = ZG && ZG.pts.size ? null : slotAt(e.clientX, e.clientY);
  if (!ZG || !ZG.pts.size) {
    if (!hit) { showRing(null); return; }
    ZG = { fi: hit.fi, rect: hit.rect, pts: new Map() };
    state.zoomSlot = hit.fi; _zAtMax = false;
    showRing(hit);
    renderZoomUI();
  }
  if (ZG.pts.size >= 2) return;
  try { e.currentTarget.setPointerCapture(e.pointerId); } catch (_e) {}
  ZG.pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (ZG.pts.size === 1) {   // chạm đúp → đặt lại ô đó
    const now = Date.now();
    if (_lastTap && _lastTap.fi === ZG.fi && now - _lastTap.t < 300) { _lastTap = null; zSet(ZG.fi, { s: 1, ox: 0, oy: 0 }); }
    else _lastTap = { fi: ZG.fi, t: now };
  }
  zBegin();
});
$('#decor-layer').addEventListener('pointermove', (e) => {
  if (!ZG || !ZG.pts.has(e.pointerId)) return;
  ZG.pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  const R = ZG.rect, W = R.width, H = R.height, z0 = ZG.z0, pts = [...ZG.pts.values()];
  if (pts.length >= 2 && ZG.p0.length >= 2) {
    const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y) || 1;
    const m0 = { x: (ZG.p0[0].x + ZG.p0[1].x) / 2, y: (ZG.p0[0].y + ZG.p0[1].y) / 2 };
    const m1 = { x: (pts[0].x + pts[1].x) / 2, y: (pts[0].y + pts[1].y) / 2 };
    const want = z0.s * dist(pts[0], pts[1]) / dist(ZG.p0[0], ZG.p0[1]);
    const s = Math.max(1, Math.min(zMaxFor(ZG.fi), want));
    const r = s / z0.s;
    const fx = (m0.x - R.left - W / 2) / W, fy = (m0.y - R.top - H / 2) / H;   // giữ điểm giữa 2 ngón đứng yên
    zSet(ZG.fi, { s, ox: fx - (fx - z0.ox) * r + (m1.x - m0.x) / W, oy: fy - (fy - z0.oy) * r + (m1.y - m0.y) / H }, want);
  } else if (ZG.p0.length === 1) {
    zSet(ZG.fi, { s: z0.s, ox: z0.ox + (pts[0].x - ZG.p0[0].x) / W, oy: z0.oy + (pts[0].y - ZG.p0[0].y) / H });
  }
});
const zUp = (e) => {
  if (!ZG || !ZG.pts.has(e.pointerId)) return;
  ZG.pts.delete(e.pointerId);
  if (ZG.pts.size) zBegin(); else zDone();
};
['pointerup', 'pointercancel'].forEach((t) => $('#decor-layer').addEventListener(t, zUp));
// Chuột (máy nhân viên / thử nghiệm): cuộn bánh xe trên ảnh để phóng.
$('#decor-layer').addEventListener('wheel', (e) => {
  const hit = slotAt(e.clientX, e.clientY);
  if (!hit) return;
  e.preventDefault();
  state.zoomSlot = hit.fi; showRing(hit);
  const z0 = state.zoom[hit.fi] || { s: 1, ox: 0, oy: 0 };
  const want = z0.s * Math.exp(-e.deltaY / 500);
  const s = Math.max(1, Math.min(zMaxFor(hit.fi), want)), r = s / z0.s;
  const fx = (e.clientX - hit.rect.left - hit.rect.width / 2) / hit.rect.width, fy = (e.clientY - hit.rect.top - hit.rect.height / 2) / hit.rect.height;
  zSet(hit.fi, { s, ox: fx - (fx - z0.ox) * r, oy: fy - (fy - z0.oy) * r }, want);
  clearTimeout(ZG && ZG.wt); ZG = ZG || { pts: new Map() }; ZG.wt = setTimeout(zDone, 400);
}, { passive: false });
$('#decor-reset').addEventListener('click', () => {
  if (state.zoomSlot < 0 || !state.zoom[state.zoomSlot]) return;
  zSet(state.zoomSlot, { s: 1, ox: 0, oy: 0 });
  zDone();
});
$('#decor-undo').addEventListener('click', () => {   // Hoàn tác: gỡ sticker vừa dán
  const st = state.stickers.pop();
  if (st && st === state.stickerSel) state.stickerSel = null;
  renderStickers();
});
$('#decor-del').addEventListener('click', () => {   // Xoá sticker đang chọn
  if (!state.stickerSel) return;
  state.stickers = state.stickers.filter((s) => s !== state.stickerSel);
  state.stickerSel = null;
  renderStickers();
});
// Vẽ sticker lên bản in thật theo % toạ độ.
async function drawStickers(ctx, W, H) {
  for (const st of state.stickers || []) {
    try {
      const im = await loadImage(st.src);
      const w = st.w * W, h = w * ((im.naturalHeight || im.height) / (im.naturalWidth || im.width) || 1);
      ctx.save();
      ctx.translate(st.x * W, st.y * H);
      if (st.rot) ctx.rotate(st.rot * Math.PI / 180);
      ctx.drawImage(im, -w / 2, -h / 2, w, h);
      ctx.restore();
    } catch (_e) {}
  }
}
// Bản in dựng ĐÚNG số điểm ảnh của trang máy in (vd DNP DS-RX1 6×4: 615×413 /100 inch @300dpi = 1845×1239, có phần tràn lề).
// Trước đây app gửi 1800×1200 và Windows phóng lên ~3% bằng nội suy → ảnh in mất ~1/3 độ nét (đo 14/11/2026).
// Nay: ảnh gốc máy ảnh → thu thẳng về cỡ điểm ảnh máy in → làm nét → Windows vẽ 1:1, không nội suy lần nào nữa.
// pageW/pageH = điểm ảnh trang theo chiều driver. Trả null nếu không cần (đã khớp) hoặc khung không phải dạng ô ảnh.
async function composeForPrinter(pageW, pageH, dpi = 300) {
  const em = effectiveMode();
  if (!em || !(em.slots && em.canvas) || state.mode.kind !== 'photo') return null;
  if (em.idPhoto) {   // ảnh thẻ: dựng lại bố cục theo đúng cỡ trang + dpi máy in (không phóng) → ảnh in đúng 40 × 60 mm
    const TW = Math.min(pageW, pageH), TH = Math.max(pageW, pageH);
    const canvas = await composeTemplate(Object.assign({}, em, YBPhotoId.layout(TW, TH, dpi)), { print: true });
    dropHiResCache();
    return canvas.toDataURL('image/png');
  }
  const CW = em.canvas.w, CH = em.canvas.h;
  const sameDir = (CW > CH) === (pageW > pageH);
  const TW = sameDir ? pageW : pageH, TH = sameDir ? pageH : pageW;   // cỡ trang theo chiều thiết kế (Windows tự xoay 90°)
  const k = Math.max(TW / CW, TH / CH);                                // phủ kín trang như bước in GDI
  if (!(k > 0.5 && k < 3) || Math.abs(k - 1) < 0.002) return null;
  const canvas = await composeTemplate(em, { scale: k, print: true });
  dropHiResCache();
  const ctx = canvas.getContext('2d');
  ctx.setTransform(1, 0, 0, 1, 0, 0);   // sticker tính theo điểm ảnh thật của tờ
  await drawStickers(ctx, canvas.width, canvas.height);
  return canvas.toDataURL('image/png');
}
// Bản in thật (300 dpi) = khung + ảnh + bộ lọc + sticker.
async function composeFinal() {
  if (state.mode.kind !== 'photo') return composeOutput();
  const canvas = await composePhoto();
  dropHiResCache();
  await drawStickers(canvas.getContext('2d'), canvas.width, canvas.height);
  return { dataUrl: canvas.toDataURL('image/png'), kind: 'photo' };
}
$('#btn-print').addEventListener('click', async () => {
  const lim = printLimit();
  if (lim && (state.printCount || 0) >= lim) { updatePrintBtn(); alert('Đã in đủ số bản của sự kiện.'); return; }
  const run = state.runId;
  show('processing');
  $('#proc-text').textContent = 'Đang chuẩn bị bản in…';
  await wait(40);
  try {
    const out = await composeFinal();
    if (run !== state.runId) return;
    state.lastOutput = out; state._shareRes = null;
    openPrintScreen();
  } catch (e) {
    if (run !== state.runId) return;
    console.error('[in] ghép ảnh: ' + (e && (e.stack || e.message)));
    alert('Lỗi khi ghép ảnh: ' + e.message);
    // quay lại Trang trí: màn đang trống (vd đã xoá lượt) → dựng lại đầy đủ thay vì chỉ chuyển màn
    if (state.mode && !$('#decor-frames').children.length) openDecor(); else show('decor');
  }
});

// Hộp xác nhận theo giao diện app (confirm() mặc định của Windows xấu và chặn luồng).
function askConfirm(msg) {
  return new Promise((resolve) => {
    const md = $('#confirm-modal');
    $('#confirm-text').textContent = msg;
    const done = (v) => { md.classList.remove('show'); $('#confirm-ok').onclick = $('#confirm-cancel').onclick = null; resolve(v); };
    $('#confirm-ok').onclick = () => done(true);
    $('#confirm-cancel').onclick = () => done(false);
    md.classList.add('show');
  });
}

async function composeOutput() {
  const m = state.mode;
  if (m.kind === 'photo') {
    const canvas = await composePhoto();
    dropHiResCache();
    return { dataUrl: canvas.toDataURL('image/png'), kind: 'photo' };
  }
  // gif / boomerang
  const dataUrl = await composeGif(m.kind === 'boomerang');
  return { dataUrl, kind: 'gif' };
}

async function composePhoto() {
  const m = effectiveMode();   // kiểu chụp + khung khách chọn (frames[])
  // Custom template: designer PNG + explicit photo slots → full control.
  if (m.slots && m.canvas) return composeTemplate(m);

  const O = CFG.output;
  const f = null;   // màu + mịn da đã nằm trong frameFor() (color-engine.js), không còn bộ lọc CSS
  await ensureFaces(state.rawFrames);
  const rad = CFG.brand.photoRadius || 0;
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const layout = m.layout;
  const showBrand = m.showBrand !== false;

  if (layout === 'single') {
    canvas.width = m.outW || O.photoW; canvas.height = m.outH || O.photoH;
    fillBackground(ctx, canvas.width, canvas.height);
    const pad = 60, footer = showBrand ? 240 : 60;
    drawCover(ctx, frameFor(state.rawFrames[0]), pad, pad, canvas.width - pad * 2, canvas.height - pad * 2 - footer, f, rad);
    if (showBrand) drawBrand(ctx, canvas.width / 2, canvas.height - footer / 2 - 4, true);

  } else if (layout === 'single-wide') {
    // Ảnh sự kiện NGANG (6×4) — rộng để lọt nhóm đông người.
    canvas.width = O.wideW; canvas.height = O.wideH;
    fillBackground(ctx, canvas.width, canvas.height);
    const pad = 50, footer = showBrand ? 190 : 50;
    drawCover(ctx, frameFor(state.rawFrames[0]), pad, pad, canvas.width - pad * 2, canvas.height - pad * 2 - footer, f, rad);
    if (showBrand) drawBrand(ctx, canvas.width / 2, canvas.height - footer / 2 - 6, true);

  } else if (layout === 'strip') {
    canvas.width = m.outW || O.stripW; canvas.height = m.outH || O.stripH;
    fillBackground(ctx, canvas.width, canvas.height);
    const pad = 26, gap = 16, footer = showBrand ? 210 : 26;
    const n = state.rawFrames.length;
    const cellW = canvas.width - pad * 2;
    const cellH = (canvas.height - footer - pad * 2 - gap * (n - 1)) / n;
    state.rawFrames.forEach((fr, i) => {
      drawCover(ctx, frameFor(fr), pad, pad + i * (cellH + gap), cellW, cellH, f, Math.min(rad, 18));
    });
    if (showBrand) drawBrand(ctx, canvas.width / 2, canvas.height - footer / 2 - 2, false);

  } else { // grid cols×rows
    canvas.width = m.outW || O.photoW; canvas.height = m.outH || O.photoH;
    fillBackground(ctx, canvas.width, canvas.height);
    const pad = 40, gap = 24, footer = showBrand ? 240 : 40;
    const cols = m.cols || 2, rows = m.rows || 2;
    const cellW = (canvas.width - pad * 2 - gap * (cols - 1)) / cols;
    const areaH = canvas.height - footer - pad * 2 - gap * (rows - 1);
    const cellH = areaH / rows;
    state.rawFrames.forEach((fr, i) => {
      const c = i % cols, r = Math.floor(i / cols);
      drawCover(ctx, frameFor(fr), pad + c * (cellW + gap), pad + r * (cellH + gap), cellW, cellH, f, rad);
    });
    if (showBrand) drawBrand(ctx, canvas.width / 2, canvas.height - footer / 2 - 4, true);
  }

  // Optional PNG frame overlaid on top of the photos.
  if (m.overlay) {
    try { const img = await loadImage(m.overlay); ctx.drawImage(img, 0, 0, canvas.width, canvas.height); }
    catch (e) { console.warn(e.message); }
  }
  if (!cornerBrand()) await drawGalleryQR(ctx, canvas, m); // QR tĩnh góc ảnh → gallery (Wedding: không QR)
  drawCornerBrand(ctx, m, canvas.width, canvas.height);
  return canvas;
}

// Template-driven layout: background, photos into named slots, then a PNG frame.
// opts.scale: vẽ thu nhỏ (bản xem trước / ô khung) — toạ độ vẫn theo px in, chỉ canvas nhỏ đi.
// opts.frames: ảnh cho từng ô (mặc định state.rawFrames); phần tử null + opts.placeholder → ô trống màu line.
async function composeTemplate(m, opts = {}) {
  await ensureFrameFonts();   // canvas không tự đợi font → nạp font tiếng Việt trước khi vẽ chữ
  const k = opts.scale || 1, CW = m.canvas.w, CH = m.canvas.h;
  const frames = opts.frames || state.rawFrames || [];
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(CW * k)); canvas.height = Math.max(1, Math.round(CH * k));
  const ctx = canvas.getContext('2d');
  // opts.print = bản in dựng ĐÚNG cỡ điểm ảnh trang máy in (k ≠ 1, xem composeForPrinter): ảnh vẫn dựng từ ảnh gốc + làm nét.
  canvas.__print = !!opts.print;
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';   // khung PNG / logo / sticker khi phóng theo cỡ trang
  if (k !== 1) ctx.scale(canvas.width / CW, canvas.height / CH);
  const logical = { width: CW, height: CH };
  await ensureFaces(frames);   // mặt nạ mịn da

  // Background: explicit color, gradient, or transparent (let the PNG provide it).
  if (m.background === 'gradient') ctx.fillStyle = brandBgGradient(ctx, CW, CH);
  else if (typeof m.background === 'string') ctx.fillStyle = m.background;
  else ctx.fillStyle = null;
  if (ctx.fillStyle) ctx.fillRect(0, 0, CW, CH);

  m.slots.forEach((s, i) => {
    const fr = frames.length ? frames[i % frames.length] : null;
    const zoom = opts.zoom === false ? null : (state.zoom || {})[i % frames.length];
    if (fr) drawCover(ctx, frameFor(fr, k === 1 || !!opts.print), s.x, s.y, s.w, s.h, null, s.radius || 0, zoom);   // bản in → dựng trên ảnh gốc
    else if (opts.placeholder) { ctx.save(); ctx.fillStyle = '#E8DDF0'; ctx.fillRect(s.x, s.y, s.w, s.h); ctx.restore(); }
  });
  if (m.idPhoto) { YBPhotoId.drawMarks(ctx, m, photoIdCaption(m)); return canvas; }   // ảnh thẻ: dấu cắt + 1 dòng chữ, không logo / QR

  if (m.overlay) {
    try { const img = await loadImage(m.overlay); ctx.drawImage(img, 0, 0, CW, CH); }
    catch (e) { console.warn(e.message); }
  }
  if (m.std) { await drawStdBand(ctx, m); drawCornerBrand(ctx, m, CW, CH); return canvas; }   // bản in chuẩn: logo · chữ · QR ở dải dưới
  const noBrand = hideBrand() || cornerBrand();   // Wedding: bỏ logo + QR của khung, thay bằng chữ thương hiệu ở góc
  // Logo (ảnh màu) ở góc, nếu khung có khai báo.
  if (m.logo && m.logo.src && !noBrand) {
    try {
      const img = await loadImage(m.logo.src);
      const h = m.logo.h || 110;
      const w = m.logo.w || (h * (img.naturalWidth / img.naturalHeight || 3));
      const ly = m.logo.y != null ? m.logo.y : 48;
      if (Array.isArray(m.logo.xs)) m.logo.xs.forEach((cx) => ctx.drawImage(img, cx - w / 2, ly, w, h)); // nhiều cột (tâm)
      else {
        const lx = m.logo.center ? (CW - w) / 2 : (m.logo.x != null ? m.logo.x : 60);
        ctx.drawImage(img, lx, ly, w, h);
      }
    } catch (e) { console.warn('logo:', e.message); }
  }
  drawFrameTexts(ctx, m); // chữ sửa được (tên/ngày/lời mời...) vẽ lên trên khung
  drawFlowCaption(ctx, m); // luồng Students: tên trường + 'Thắp sáng ước mơ' vào chỗ trống của khung YoungBooth
  if (!noBrand) await drawGalleryQR(ctx, logical, m); // QR tĩnh góc ảnh → gallery
  if (m.showBrand && !noBrand) drawBrand(ctx, CW / 2, CH - 120, true);
  drawCornerBrand(ctx, m, CW, CH);
  return canvas;
}

// Luồng Wedding: 1 chữ thương hiệu nhỏ ở góc phải dưới cả tờ (không lặp theo dải, không QR).
// Khung chỉnh riêng bằng m.brand: { color, x, y, size } (x = mép PHẢI chữ, y = chân chữ, size px) · { off: true } khi hoạ tiết
// của khung đã có sẵn chữ thương hiệu. Không khai màu → tự chọn sáng / tối theo nền ở góc.
const cornerBrand = () => !!(state.flow && state.flow.cornerBrand);
function drawCornerBrand(ctx, m, CW, CH) {
  const B = m.brand || {};
  if (!cornerBrand() || B.off) return;
  const text = CFG.brand.footer || 'YOUNG BOOTH';
  const size = B.size || Math.round(Math.min(CW, CH) * 0.02), mg = Math.round(Math.min(CW, CH) * 0.022);   // 24 px · lề 26 px ở tờ 1200
  ctx.save();
  ctx.font = `700 ${size}px "Be Vietnam Pro", "Segoe UI", Arial, sans-serif`;
  ctx.letterSpacing = Math.round(size * 0.14) + 'px';
  const w = ctx.measureText(text).width, x = (B.x != null ? B.x : CW - mg) - w, y = B.y != null ? B.y : CH - mg;
  let color = B.color;
  if (!color) {
    let lum = 255;
    try {
      const d = ctx.getImageData(Math.max(0, Math.round(x)), Math.round(y - size), Math.round(w), size).data;
      let s = 0; for (let i = 0; i < d.length; i += 4) s += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
      lum = s / (d.length / 4);
    } catch (_e) {}
    color = lum < 140 ? 'rgba(255,255,255,0.85)' : 'rgba(40,32,36,0.72)';
  }
  ctx.fillStyle = color; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  ctx.fillText(text, x, y);
  ctx.restore();
}

// ---- Bản in chuẩn: viền dải Nhật Ký + dải dưới (logo thật trái · 2 dòng chữ giữa · QR phải) ----
// Toạ độ lấy sẵn từ CFG.printStd.layouts (sinh bởi scripts/print_std.py, cùng nguồn với PNG hoạ tiết + thumb).
async function drawStdBand(ctx, m) {
  const P = CFG.printStd, L = P.layouts[m.std];
  if (!L) return;
  const ink = m.ink || '#3b2d4f';
  (L.strips || []).forEach((s) => {
    const b = s.border;
    ctx.save(); ctx.strokeStyle = m.stripInk || ink; ctx.lineWidth = b;   // stripInk: viền dải khác màu chữ (vd khung nền tối)
    roundRectPath(ctx, s.x + b / 2, s.y + b / 2, s.w - b, s.h - b, 10); ctx.stroke(); ctx.restore();
  });
  const noBrand = hideBrand() || cornerBrand();   // Students: không logo, không QR · Wedding: chữ thương hiệu ở góc thay logo + QR
  let logo = null;
  if (!noBrand) { try { logo = await loadImage(P.logo); } catch (_e) { console.warn('[bản in] thiếu logo', P.logo); } }
  let qr = null;
  const q = CFG.galleryQR || {};
  const url = state.qrUrl || ((q.galleryBase || '') + '#/');
  if (q.enabled !== false && url && !noBrand) {
    const data = await makeQRCached(url);
    if (data) { try { qr = await loadImage(data); } catch (_e) {} }
  }
  const fc = flowCaption();   // luồng Students: dải chữ = tên trường + khẩu hiệu (không in ngày tháng)
  const { title, sub } = fc ? { title: fc.name, sub: fc.motto } : stdBandLines(m);
  const PB = CFG.printBand || {};
  for (const b of L.bands) {
    // QR thu nhỏ (CFG.printBand.qrSize) neo góc phải-dưới ô gốc; logo (logoScale) neo mép trái, căn giữa theo hàng QR.
    const t0 = b.qr.size + 2 * b.qr.pad;
    const qs = Math.min(b.qr.size, PB.qrSize || b.qr.size), qp = Math.max(4, Math.round(b.qr.pad * qs / b.qr.size)), t = qs + 2 * qp;
    const qx = b.qr.x + t0 - t, qy = b.qr.y + t0 - t, rowCy = qy + t / 2;
    if (logo) {
      const h = Math.round(b.logo.h * (PB.logoScale || 1)), w = h * ((logo.naturalWidth / logo.naturalHeight) || P.logoAR);
      ctx.drawImage(logo, b.logo.x, rowCy - h / 2, w, h);
    }
    if (qr) {
      ctx.save(); ctx.fillStyle = '#ffffff'; roundRectPath(ctx, qx, qy, t, t, Math.round(8 * t / t0)); ctx.fill();
      ctx.imageSmoothingEnabled = false;   // QR: giữ cạnh ô vuông sắc khi bản in dựng theo cỡ trang máy in (không nội suy)
      ctx.drawImage(qr, qx + qp, qy + qp, qs, qs); ctx.restore();
    }
    drawBandText(ctx, b.text, title, sub, ink);
  }
}
// Dòng chính / dòng phụ ghép từ chữ của nhóm (texts[].role). conn = ký tự nối, chỉ in khi có chữ ở cả 2 bên;
// sep = ký tự ghép với ô trước (mặc định: dòng chính ' ', dòng phụ ' · '). Dòng chính trống hết → tên khung.
function stdBandLines(m) {
  const group = m.textGroup || 'chung';
  const join = (role, dsep) => {
    const vals = (m.texts || []).filter((t) => t.role === role)
      .map((t) => ({ t, v: String(frameTextValue(group, t) || '').trim() }));
    let out = '';
    vals.forEach(({ t, v }, i) => {
      if (!v) return;
      if (t.conn && !(vals.slice(0, i).some((x) => x.v) && vals.slice(i + 1).some((x) => x.v))) return;
      out += (out ? (t.sep != null ? t.sep : dsep) : '') + v;
    });
    return out;
  };
  return { title: join('title', ' ') || m.frameName || '', sub: join('sub', ' · ') };
}
// 2 dòng căn giữa trong t (cx, cy, w); dài quá thì thu nhỏ tới 55%, vẫn dài thì cắt và thêm "…".
function drawBandText(ctx, t, title, sub, ink) {
  const P = CFG.printStd;
  const fit = (str, weight, size, ff, ls) => {
    const width = (s, px) => { ctx.font = `${weight} ${px}px ${ff}`; ctx.letterSpacing = ls + 'px'; return ctx.measureText(s).width; };
    let px = size;
    const min = Math.round(size * 0.55);
    while (px > min && width(str, px) > t.w) px -= 2;
    if (width(str, px) > t.w) {
      let s = str;
      while (s.length > 1 && width(s.trimEnd() + '…', px) > t.w) s = s.slice(0, -1);
      str = s.trimEnd() + '…';
    }
    width(str, px);   // để lại font + giãn chữ đúng cho fillText
    return { px, str };
  };
  ctx.save();
  ctx.fillStyle = ink; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  const T = title ? fit(title, 600, t.title, P.titleFont, 0) : null;
  const S = sub ? fit(sub, 600, t.sub, P.subFont, 2) : null;
  const tpx = T ? T.px : 0, spx = S ? S.px : 0;
  const block = tpx + (T && S ? P.lineGap : 0) + spx;
  let y = t.cy - block / 2;
  const font = (px, ff, ls) => { ctx.font = `600 ${px}px ${ff}`; ctx.letterSpacing = ls + 'px'; };
  if (T) { font(tpx, P.titleFont, 0); ctx.fillText(T.str, t.cx, y + tpx * 0.78); y += tpx + P.lineGap; }
  if (S) { font(spx, P.subFont, 2); ctx.fillText(S.str, t.cx, y + spx * 0.8); }
  ctx.restore();
}

// Vẽ QR ở 1 góc ảnh (động: QR riêng từng lượt state.qrUrl, hoặc tĩnh về gallery).
const _qrCache = {};
async function makeQRCached(url) {
  if (_qrCache[url]) return _qrCache[url];
  try { const r = await window.booth.makeQR(url); if (r && r.ok) { _qrCache[url] = r.dataUrl; return r.dataUrl; } } catch (_e) {}
  return null;
}
async function drawGalleryQR(ctx, canvas, m) {
  // Ghi đè theo khung: m.qr = false → không vẽ; { size, label:false, at:[{x,y},…] } → vẽ ở mọi vị trí trong at
  // (toạ độ = góc trên-trái ô QR); hoặc kiểu cũ { xs:[…], y, width }.
  const mq = (m || effectiveMode() || {}).qr;
  if (mq === false) return;
  const q = Object.assign({}, CFG.galleryQR || {}, mq || {});
  if (q.size) q.width = q.size;
  if (q.label === false) q.label = '';
  if (!q.enabled) return;
  const url = state.qrUrl || ((q.galleryBase || '') + '#/');
  if (!url) return;
  const qrData = await makeQRCached(url);
  if (!qrData) return;
  let img; try { img = await loadImage(qrData); } catch (_e) { return; }
  const qs = q.width || 168;
  const pad = Math.round(qs * 0.10);
  const labelH = q.label ? Math.round(qs * 0.22) : pad;
  const tileW = qs + pad * 2;
  const tileH = pad + qs + labelH;
  const mg = q.margin != null ? q.margin : 34;
  const corner = q.corner || 'br';
  // Khung có thể đặt QR riêng (m.qr.xs = mép trái từng ô QR, m.qr.y = mép trên) — vd dải đôi: mỗi dải 1 QR.
  const y0 = q.y != null ? q.y : (corner.indexOf('t') >= 0 ? mg : (canvas.height - mg - tileH));
  const spots = Array.isArray(q.at) && q.at.length ? q.at.map((p) => [p.x, p.y])
    : (Array.isArray(q.xs) ? q.xs : [corner.indexOf('l') >= 0 ? mg : (canvas.width - mg - tileW)]).map((x) => [x, y0]);
  const r = 16;
  const rr = (xx, yy, w, h, rad) => { ctx.beginPath(); ctx.moveTo(xx + rad, yy); ctx.arcTo(xx + w, yy, xx + w, yy + h, rad); ctx.arcTo(xx + w, yy + h, xx, yy + h, rad); ctx.arcTo(xx, yy + h, xx, yy, rad); ctx.arcTo(xx, yy, xx + w, yy, rad); ctx.closePath(); };
  for (const [x, y] of spots) {
    ctx.save();
    rr(x, y, tileW, tileH, r); ctx.fillStyle = '#ffffff'; ctx.fill();
    ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(0,0,0,0.12)'; rr(x, y, tileW, tileH, r); ctx.stroke();
    ctx.imageSmoothingEnabled = false;   // QR sắc cạnh (bản in dựng theo cỡ trang máy in) — save/restore trả lại sau
    ctx.drawImage(img, x + pad, y + pad, qs, qs);
    ctx.imageSmoothingEnabled = true;
    if (q.label) {
      ctx.fillStyle = '#28283c'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.font = '800 ' + Math.round(qs * 0.125) + 'px "Segoe UI", Arial, sans-serif';
      ctx.fillText(q.label, x + tileW / 2, y + pad + qs + labelH / 2);
    }
    ctx.restore();
  }
}

// ---- Chữ động trên khung (sửa trong Cài đặt) ----
// Chạy 1 lần: xoá các giá trị MẪU cũ (ngày cố định, tên mẫu) đã bị lưu vào máy,
// để ngày tự cập nhật theo hôm nay. Giá trị nhân viên tự gõ khác mẫu được giữ nguyên.
(function migrateFrameText() {
  const VER = 3;   // v3 (13/10/2026): bỏ tên người + ngày mẫu cũ của các bộ khung (đã đổi sang chữ chung, ngày trống = hôm nay)
  try {
    if (Number(localStorage.getItem('booth.frameTextV')) >= VER) return;
    const OLD = ['06 . 10 . 2026', '07 . 10 . 2026', '17 . 03 . 2024', 'Thu & Raph', 'Saigon, Vietnam',
      'Minh Thư', 'Kuan Hsun', '09.07.2026', 'Tấn Nhã', 'Huỳnh Như', '05.07.2026', '01 . 01 . 2026', 'Nhã', 'Như', 'H&T', '05 - 07 - 2026', '01.07.2026'];
    const store = JSON.parse(localStorage.getItem('booth.frameText') || '{}');
    Object.keys(store).forEach((k) => { if (OLD.includes(store[k])) delete store[k]; });
    localStorage.setItem('booth.frameText', JSON.stringify(store));
    localStorage.setItem('booth.frameTextV', String(VER));
  } catch (_e) {}
})();
function getFrameTextStore() {
  try { return JSON.parse(localStorage.getItem('booth.frameText') || '{}'); } catch (_e) { return {}; }
}
// Ngày hôm nay theo kiểu khung: "12 . 10 . 2026".
function frameDateToday() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${p(d.getDate())} . ${p(d.getMonth() + 1)} . ${d.getFullYear()}`;
}
// group = textGroup của khung (1 bộ khung = 1 nhóm, admin nhập 1 lần) hoặc id kiểu chụp.
function frameTextValue(group, t) {
  if (state.flow) {   // luồng sự kiện: chữ của sự kiện → chữ mặc định của khung (không dùng chữ đã nhập cho luồng thường)
    // Luồng Wedding: ngày cưới admin nhập (trống = hôm nay), in theo kiểu ngày của từng khung
    if (state.flow.kind === 'flow' && isWeddingFlow(state.flow.id) && t.id === 'date') return formatFlowDate(state.flow.date, t.dateFmt);
    const ev = (state.flow.texts || {})[t.id];
    const val = (ev != null && ev !== '') ? ev : (t.value || '');
    return (!val && t.id === 'date') ? frameDateToday() : val;
  }
  const v = getFrameTextStore()[group + '.' + t.id];
  const val = (v != null && v !== '') ? v : (t.value || '');
  // Ô ngày để trống → tự điền ngày hôm nay (không in ngày cũ cố định).
  if (!val && t.id === 'date') return frameDateToday();
  return val;
}
// Vị trí bắt đầu phần chữ màu 2: sau dấu cách đầu tiên, nếu không có thì chữ HOA thứ 2.
function splitIndexFor(chars) {
  const sp = chars.indexOf(' ');
  if (sp >= 0) return sp + 1;
  for (let i = 1; i < chars.length; i++) if (/\p{Lu}/u.test(chars[i])) return i;
  return -1;
}
function drawFrameTexts(ctx, m) {
  if (!m.texts || !m.texts.length) return;
  const group = m.textGroup || m.id;
  for (const t of m.texts) {
    const raw = frameTextValue(group, t);
    if (!raw) continue;   // ô trống → không vẽ
    let text = String(raw).normalize('NFC');   // gõ kiểu Unicode tổ hợp (dấu rời) → dựng sẵn, kẻo vẽ từng ký tự bị tách dấu
    if (t.upper) text = text.toLocaleUpperCase('vi');   // khung in tên chữ HOA (vd "THIÊN ÂN") — admin vẫn gõ tên thường
    const ls = t.ls || 0;
    const fontAt = (px) => (t.italic ? 'italic ' : '') + (t.weight || '400') + ' ' + px + 'px ' + (t.ff || 'Arial, sans-serif');
    const lineW = (str) => [...str].reduce((a, c) => a + ctx.measureText(c).width, 0) + ls * Math.max(0, [...str].length - 1);
    // fit: tên dài → giảm cỡ chữ dần (bước 2px, tối thiểu 60% size) cho tới khi vừa bề rộng fit
    let size = t.size;
    ctx.font = fontAt(size);
    if (t.fit && !t.w) {
      const min = Math.max(8, Math.round(t.size * 0.6));
      while (size > min && lineW(String(text)) > t.fit) { size -= 2; ctx.font = fontAt(size); }
    }
    ctx.fillStyle = t.color || '#000';
    ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
    const align = t.align || 'center'; // 'left' | 'center' | 'right'
    const xs = Array.isArray(t.xs) ? t.xs : [t.x];   // nhiều cột
    const ys = Array.isArray(t.ys) ? t.ys : [t.y];   // nhiều hàng → vẽ ở mọi cặp (x, y)
    const strokeW = t.strokeW || t.strokeWidth || 4;
    for (const X of xs) for (const Y of ys) {
      // color2 = màu nửa sau chữ (tách ở dấu cách / chữ HOA thứ 2); stroke + strokeW = viền chữ; rotate = độ nghiêng.
      const drawLine = (str, cy) => {
        const chars = [...str];
        const widths = chars.map((c) => ctx.measureText(c).width);
        const tot = widths.reduce((a, b) => a + b, 0) + ls * Math.max(0, chars.length - 1);
        const x0 = align === 'left' ? 0 : align === 'right' ? -tot : -tot / 2;
        const split = t.color2 ? splitIndexFor(chars) : -1;
        ctx.save();
        ctx.translate(X, cy);
        if (t.rotate) ctx.rotate(t.rotate * Math.PI / 180);
        if (t.stroke) {
          ctx.strokeStyle = t.stroke; ctx.lineWidth = strokeW; ctx.lineJoin = 'round';
          let sx = x0;
          for (let i = 0; i < chars.length; i++) { ctx.strokeText(chars[i], sx, 0); sx += widths[i] + ls; }
        }
        let cx = x0;
        for (let i = 0; i < chars.length; i++) {
          ctx.fillStyle = (split >= 0 && i >= split) ? t.color2 : (t.color || '#000');
          ctx.fillText(chars[i], cx, 0); cx += widths[i] + ls;
        }
        ctx.restore();
      };
      if (t.w) { // tự xuống dòng theo bề rộng
        const words = String(text).split(/\s+/);
        const lines = []; let line = '';
        for (const wd of words) {
          const test = line ? line + ' ' + wd : wd;
          if (lineW(test) > t.w && line) { lines.push(line); line = wd; } else line = test;
        }
        if (line) lines.push(line);
        const lh = t.lh || size * 1.3;
        lines.forEach((ln, i) => drawLine(ln, Y + i * lh));
      } else {
        drawLine(String(text), Y);
      }
    }
  }
}

// Khung hình của ảnh động (ảnh vuông + dải thương hiệu), vẽ theo toạ độ gốc 600 px rồi nhân tỉ lệ lên `size`.
// GIF và MP4 dùng chung hàm này → cùng bố cục, cùng màu (qua frameFor: chỉnh màu + mịn da như ảnh in, spec 15.2).
function animFrames(rawFrames, boomerang, size) {
  const O = CFG.output, base = O.gifSize, bar = O.gifBrandBar, k = size / base;
  const H = Math.round((base + bar) * k / 2) * 2;   // chiều cao chẵn (H.264 cần số chẵn)
  const onGradient = CFG.brand.frameStyle !== 'white';
  let frames = rawFrames.map((fr) => {
    const c = document.createElement('canvas');
    c.width = size; c.height = H;
    const ctx = c.getContext('2d');
    ctx.scale(k, k);
    if (onGradient) { ctx.fillStyle = brandBgGradient(ctx, base, base + bar); }
    else { ctx.fillStyle = '#fff'; }
    ctx.fillRect(0, 0, base, base + bar + 2);
    drawCover(ctx, frameFor(fr, false), 0, 0, base, base, null);   // bản xem trước (≤1600px) đã dư điểm ảnh cho ô này, không phóng to
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = CFG.brand.brandTextColor || (onGradient ? '#ffffff' : CFG.brand.accent1);
    ctx.font = '800 34px "Segoe UI", sans-serif';
    ctx.fillText(CFG.brand.footer, base / 2, base + bar * 0.38);
    const _tag = brandTagline();
    if (_tag) {
      ctx.fillStyle = onGradient ? 'rgba(255,255,255,0.9)' : 'rgba(0,0,0,0.5)';
      ctx.font = 'italic 500 20px "Segoe UI", sans-serif';
      ctx.fillText(_tag, base / 2, base + bar * 0.74);
    }
    return c;
  });
  if (boomerang && frames.length > 2) frames = frames.concat(frames.slice(1, -1).reverse());
  return frames;
}

// Build an animated GIF from a list of raw frames (square photo + brand bar).
async function framesToGif(rawFrames, boomerang, delay) {
  await ensureFaces(rawFrames);
  const frames = animFrames(rawFrames, boomerang, CFG.output.gifSize);
  return new Promise((resolve, reject) => {
    const gif = new GIF({
      workers: 2, quality: 10, width: frames[0].width, height: frames[0].height,
      workerScript: 'vendor/gif.worker.js', repeat: 0,
      dither: 'FloydSteinberg-serpentine',   // R7 (spec 16.2): GIF chỉ có 256 màu → dithering để nền/da không vỡ dải màu
    });
    frames.forEach((c) => gif.addFrame(c, { delay, copy: true }));
    gif.on('finished', (blob) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
    gif.on('abort', () => reject(new Error('GIF bị hủy')));
    try { gif.render(); } catch (e) { reject(e); }
  });
}

// Bản MP4 (H.264) chất lượng cao của cùng ảnh động (spec 16.2): GIF chỉ có 256 màu nên trang tải QR có thêm bản này.
// Khung hình lấy từ ảnh gốc, KHÔNG phóng to: cạnh = min(CFG.output.mp4Size, cạnh ngắn của ảnh chụp).
// Mã hoá bằng WebCodecs + mp4-muxer ngay trên máy; 30 khung/giây (mỗi ảnh lặp đủ thời lượng của nó) để máy nào cũng phát được;
// lặp cả đoạn tới khi dài ≥ mp4MinSeconds. Máy không mã hoá được H.264 → trả null (lượt chụp vẫn có GIF như cũ).
const MP4_CODECS = ['avc1.640033', 'avc1.4d0033', 'avc1.42e033', 'avc1.640028', 'avc1.42e01f'];
// Khung hình (chiều xuôi) ở cỡ MP4; null nếu máy không có bộ mã hoá.
async function mp4Frames(rawFrames) {
  if (!window.VideoEncoder || !window.Mp4Muxer || !rawFrames || !rawFrames.length) return null;
  const minSide = Math.min(...rawFrames.map((f) => Math.min(f.width, f.height)));
  const size = Math.max(2, Math.floor(Math.min(CFG.output.mp4Size || 1080, minSide) / 2) * 2);
  await ensureFaces(rawFrames);
  return animFrames(rawFrames, false, size);
}
async function encodeMp4(frames, delay) {
  try {
    const O = CFG.output, fps = 30;
    const width = frames[0].width, height = frames[0].height;
    const bitrate = Math.round((O.mp4Mbps || 8) * 1e6);
    let cfg = null;
    for (const codec of MP4_CODECS) {
      const c = { codec, width, height, bitrate, framerate: fps, latencyMode: 'quality', avc: { format: 'avc' } };
      try { if ((await VideoEncoder.isConfigSupported(c)).supported) { cfg = c; break; } } catch (_e) {}
    }
    if (!cfg) { console.warn('[mp4] máy không mã hoá được H.264', width, height); return null; }
    const muxer = new Mp4Muxer.Muxer({ target: new Mp4Muxer.ArrayBufferTarget(), video: { codec: 'avc', width, height }, fastStart: 'in-memory' });
    let failed = null;
    const enc = new VideoEncoder({ output: (chunk, meta) => muxer.addVideoChunk(chunk, meta), error: (e) => { failed = e; } });
    enc.configure(cfg);
    const hold = Math.max(1, Math.round(delay * fps / 1000));           // số khung 30fps cho mỗi ảnh
    const loops = Math.max(1, Math.ceil((O.mp4MinSeconds || 4) * fps / (frames.length * hold)));
    let n = 0;
    for (let l = 0; l < loops && !failed; l++) {
      for (const c of frames) {
        for (let h = 0; h < hold; h++, n++) {
          const vf = new VideoFrame(c, { timestamp: Math.round(n * 1e6 / fps), duration: Math.round(1e6 / fps) });
          enc.encode(vf, { keyFrame: n % fps === 0 });
          vf.close();
        }
        // chờ bộ mã hoá tiêu bớt hàng đợi (không dùng setTimeout: cửa sổ bị che thì timer bị hãm còn 1 lần/giây)
        while (enc.encodeQueueSize > 6 && !failed) await new Promise((r) => enc.addEventListener('dequeue', r, { once: true }));
      }
    }
    await enc.flush();
    enc.close();
    if (failed) throw failed;
    muxer.finalize();
    const blob = new Blob([muxer.target.buffer], { type: 'video/mp4' });
    return await new Promise((resolve, reject) => { const r = new FileReader(); r.onload = () => resolve(r.result); r.onerror = reject; r.readAsDataURL(blob); });
  } catch (e) {
    console.warn('[mp4] không tạo được bản MP4:', e && e.message);
    return null;
  }
}
function composeGif(boomerang) {
  return framesToGif(state.rawFrames, boomerang, state.mode.frameDelay);
}

// For photo sessions: build GIF + Boomerang from ALL captured shots (lazy, cached).
async function ensureSessionAnim() {
  if (state.sessionAnim) return state.sessionAnim;
  if (!(CFG.session && CFG.session.includeAnimation)) return null;
  if (state.mode.kind !== 'photo' || !state.captured || state.captured.length < 1) return null;
  const delay = (CFG.session && CFG.session.animationFrameDelay) || 450;
  const gif = await framesToGif(state.captured, false, delay);
  const boomerang = await framesToGif(state.captured, true, delay);
  state.sessionAnim = { gif, boomerang };
  return state.sessionAnim;
}

// ---- Bản MP4 của GIF / Boomerang: làm NGẦM sau khi mã QR đã sẵn sàng (khách không phải chờ thêm) ----
// prepMp4Job() dựng sẵn khung hình ngay lúc gọi (đúng bộ lọc / mịn da khách đang chọn); việc mã hoá + gửi đi chạy sau,
// kể cả khi khách đã bấm Xong và máy về màn chờ. send(files) = hàm gửi file { role, dataUrl } vào đúng lượt chụp.
const wantMp4 = () => !(CFG.session && CFG.session.includeMp4 === false) && !!window.VideoEncoder && !!window.Mp4Muxer;
async function prepMp4Job() {
  const m = state.mode;
  if (!wantMp4() || !m) return null;
  let raw, sets;
  if (m.kind === 'photo') {
    if (!(CFG.session && CFG.session.includeAnimation) || !state.captured || !state.captured.length) return null;
    raw = state.captured;
    const delay = (CFG.session && CFG.session.animationFrameDelay) || 450;
    sets = [{ role: 'gif', boomerang: false, delay }, { role: 'boomerang', boomerang: true, delay }];
  } else if (m.kind === 'gif' || m.kind === 'boomerang') {
    raw = state.rawFrames;
    sets = [{ role: 'gif', boomerang: m.kind === 'boomerang', delay: m.frameDelay }];
  } else return null;
  const fwd = await mp4Frames(raw);
  if (!fwd) return null;
  return sets.map((s) => ({ role: s.role, delay: s.delay, frames: s.boomerang && fwd.length > 2 ? fwd.concat(fwd.slice(1, -1).reverse()) : fwd }));
}
function runMp4Job(job, send) {
  if (!job) return;
  (async () => {
    for (const s of job) {
      const dataUrl = await encodeMp4(s.frames, s.delay);
      if (dataUrl) { try { await send([{ role: s.role, dataUrl }]); } catch (e) { console.warn('[mp4] gửi lỗi:', e && e.message); } }
    }
  })();
}

/* ================= sharing / print / email ================= */

// Mọi luồng trừ Normal: đếm lần in + đẩy ảnh đã in vào album của luồng trên Gallery (PhotoID chỉ đếm).
// Main tự bỏ qua nếu admin chưa Bắt đầu / đã End. 1 lần gọi = 1 lần in, copies = số tờ. Mỗi tấm chỉ gửi ảnh 1 lần.
function reportFlowPrint(copies) {
  if (!state.lastOutput || !ALB_COPY[state.flowId] || !window.booth.flowPrint || state.lastOutput.kind === 'video') return;
  const out = state.lastOutput, first = state.albSentOutput !== out;
  state.albSentOutput = out;
  window.booth.flowPrint(state.flowId, first ? out.dataUrl : null, copies)
    .catch((e) => console.warn('[album] đếm in lỗi:', e && e.message));
}
// opts.noAlbum = không báo album/đếm in ở lần gửi này (in lần lượt từng bản: runPrint báo 1 lần cho cả loạt).
async function doPrint(copiesWanted, opts = {}) {
  if (!state.lastOutput) return;
  const lim = printLimit();
  if (lim && (state.printCount || 0) + (copiesWanted || 1) > lim) { updatePrintBtn(); alert('Đã in đủ số bản của sự kiện.'); return { success: false, reason: 'limit' }; }
  let dataUrl = state.lastOutput.dataUrl;
  const em = effectiveMode() || {};   // kiểu chụp + khung đang chọn (khung có thể ghi đè canvas/noRotate/cut2inch)
  const isStrip = em.layout === 'strip';
  const doubled = state.printCfg.stripDoubleOn4x6 && isStrip;
  // Strip: optionally lay 2 copies side by side on a 4×6 sheet.
  if (doubled) dataUrl = await makeDoubleStrip(dataUrl);

  // ================= IN THEO KHỔ CỦA DRIVER =================
  // Máy DNP chỉ in đúng khổ mặc định đặt trong driver. Nếu ảnh gửi sang khác hướng với trang
  // (dọc ↔ ngang) thì ảnh bị phóng/cắt và có mảng đen. Vì vậy app KHÔNG ép khổ giấy mà hỏi
  // driver trang đang dọc hay ngang rồi xoay ảnh cho khớp (giấy 4×6 và 6×4 là cùng một loại).
  let paper;
  let pageIn = null;
  let rotated = false;   // ghi vào nhật ký in   // kích thước trang driver cấp (inch) → ảnh được đặt đúng khung trang
  const manual = state.printCfg.paper && state.printCfg.paper !== 'auto';
  if (manual) {
    // Chế độ nâng cao: người dùng tự chọn khổ trong Cài đặt → giữ hành vi cũ (xoay tay).
    paper = state.printCfg.paper;
    if (state.printCfg.rotate && !em.noRotate) {
      dataUrl = await rotate90(dataUrl);
      const toLandscape = { '4x6': '6x4', '2x6': '6x2', '10.5x15.5': '15.5x10.5', '5.5x15.5': '15.5x5.5' };
      if (toLandscape[paper]) paper = toLandscape[paper];
    }
  }

  // Dải (và khung đã có sẵn 2 dải, vd Nhật Ký C) dùng máy in có 2inch cut; ảnh/lưới dùng máy in thường.
  const useStripPrinter = isStrip || !!(em.cut2inch || em.stripCut);
  let printerName = useStripPrinter
    ? (state.printCfg.stripPrinterName || state.printCfg.printerName)
    : state.printCfg.printerName;
  // "(Máy in mặc định)" → lấy TÊN máy in mặc định của Windows. Không gửi tên thì Electron in theo trang mặc định
  // của riêng nó (không theo khổ 4×6 DỌC của driver DNP) → ra tờ ngang, ảnh bị cắt (lỗi 13/10/2026).
  if (!printerName) {
    try { const def = (await window.booth.listPrinters()).find((p) => p.isDefault); if (def) printerName = def.name; } catch (_e) {}
  }

  let engine = 'chromium';
  if (!manual && state.printCfg.silent) {
    // AUTO + in thẳng (mặc định của booth): in bằng Windows (System.Drawing) — hỏi driver kích thước TỜ THẬT,
    // tự xoay ảnh nếu khác chiều, vẽ phủ kín tờ. Không qua Chromium: Chromium dựng trang cho máy DNP sai chiều
    // (in thật 13/10/2026: ảnh dọc chỉ in được ~2/3 tờ dù đã xoay hay không xoay).
    engine = 'gdi';
    // Dựng lại bản in đúng cỡ điểm ảnh trang của máy in → Windows in 1:1, không phóng/nội suy (giữ độ nét ảnh gốc).
    if (!doubled) {
      try {
        const shape = await window.booth.pageShape(printerName);
        const dpi = shape && shape.ok && shape.dpiX > 0 && shape.dpiY > 0 ? [shape.dpiX, shape.dpiY] : null;
        if (dpi) {
          // dựng theo TỜ GIẤY THẬT (trang driver bỏ phần in tràn mép, làm tròn xuống bội 0.5 inch — DNP 6.15x4.13 → 6x4);
          // bước in GDI đặt trọn ảnh vào tờ đó và lót phần tràn mép → hoạ tiết sát lề không bị mất (chủ app 31/12/2026)
          const paperIn = (v) => { const n = Math.floor(v / 50) * 50; return n > 0 && n >= v * 0.9 ? n : v; };
          const pw = Math.round(paperIn(shape.width) * dpi[0] / 100), ph = Math.round(paperIn(shape.height) * dpi[1] / 100);
          const native = await composeForPrinter(pw, ph, dpi[0]);
          if (native) dataUrl = native;
        }
      } catch (e) { console.warn('[in] dựng theo cỡ máy in lỗi, in bản thường:', e && e.message); }
    }
  } else if (!manual) {
    // AUTO + có hộp thoại in (Chromium): xoay ảnh cho CÙNG HƯỚNG với trang driver cấp.
    const shape = await window.booth.pageShape(printerName).catch(() => null);
    const pageLandscape = !!(shape && shape.ok && shape.landscape);   // không đọc được → coi như dọc
    if (shape && shape.ok) pageIn = { w: shape.width / 100, h: shape.height / 100 };  // 1/100 inch → inch
    const designLandscape = !!(em.canvas && em.canvas.w > em.canvas.h);
    if (designLandscape !== pageLandscape) { dataUrl = await rotate90(dataUrl); rotated = true; }
    paper = '4x6';   // = dùng khổ mặc định của driver, không ép kích thước
  }

  const res = await window.booth.print(dataUrl, {
    printerName,
    copies: copiesWanted || defaultCopies(),
    silent: state.printCfg.silent,
    paper,
    pageIn,
    rotated,
    engine,
    cut: useStripPrinter,   // dải / TrueLove (2 dải trên tờ): app tự bật "cắt 2 inch" của driver cho lệnh in này
  });
  if (res && res.success === false) {
    // Người dùng tự bấm Huỷ trong hộp thoại in → không phải lỗi.
    if (res.reason && res.reason !== 'cancelled') {
      throw new Error(res.reason + '\nKiểm tra máy in: đã bật, còn giấy/ribbon, đúng máy in trong ⚙️ Cài đặt.');
    }
    return res;
  }
  state.printCount = (state.printCount || 0) + (copiesWanted || defaultCopies());   // giới hạn sự kiện tính theo số bản
  if (!opts.noAlbum) reportFlowPrint(copiesWanted || defaultCopies());   // đếm lần in + album của luồng
  // Đẩy TRỌN LƯỢT (ảnh + GIF + Boomerang) lên cloud theo mã lượt → QR trên ảnh
  // truy cập được 3 ngày. Chạy ngầm, không chặn in.
  pushSessionOnce();
  return res;
}

// Upload lượt chụp lên cloud đúng 1 lần cho mỗi kết quả (in nhiều lần / bấm Chia sẻ
// không upload trùng). Kết quả đổi (bộ lọc, sticker…) → upload bản mới.
// Ảnh lên gallery chung chỉ khi khách đồng ý công khai.
function pushSessionOnce() {
  const out = state.lastOutput;
  if (!(CFG.gallery && CFG.gallery.enabled) || !out || out.kind === 'video') {
    return Promise.resolve({ ok: false });
  }
  if (state.pushedOutput === out && state.pushPromise) return state.pushPromise;
  state.pushedOutput = out;
  state.pushPromise = (async () => {
    const files = [];
    if (state.mode && state.mode.kind === 'photo') {
      files.push({ role: 'photo', dataUrl: out.dataUrl });
      const anim = await ensureSessionAnim().catch(() => null);
      if (anim) { files.push({ role: 'gif', dataUrl: anim.gif }); files.push({ role: 'boomerang', dataUrl: anim.boomerang }); }
    } else {
      files.push({ role: out.kind === 'gif' ? 'gif' : 'photo', dataUrl: out.dataUrl });
    }
    const sid = state.sessionId, pub = !!state.publicShare, evId = eventIdOf();
    const mp4Job = await prepMp4Job().catch(() => null);
    const r = await window.booth.pushSession(sid, files, pub, evId);
    if (!r || !r.ok) state.pushedOutput = null; // lỗi mạng → lần sau thử lại
    else runMp4Job(mp4Job, (fs2) => window.booth.pushSession(sid, fs2, pub, evId));   // bản MP4 lên sau, cùng tag lượt chụp
    return Object.assign({ files }, r);
  })().catch((e) => { state.pushedOutput = null; return { ok: false, reason: e.message }; });
  return state.pushPromise;
}

const defaultCopies = () => (state.flow && state.flow.print && Number(state.flow.print.copies)) || state.printCfg.copies || 1;

// Xoay ảnh 90° (dọc → ngang) để in vừa giấy nằm ngang.
function rotate90(dataUrl) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const c = document.createElement('canvas');
      c.width = img.height; c.height = img.width; // hoán đổi
      const ctx = c.getContext('2d');
      ctx.translate(c.width / 2, c.height / 2);
      ctx.rotate(Math.PI / 2); // xoay 90° theo chiều kim đồng hồ
      ctx.drawImage(img, -img.width / 2, -img.height / 2);
      resolve(c.toDataURL('image/png'));
    };
    img.onerror = reject;
    img.src = dataUrl;
  });
}

// Build a 4×6 (1200×1800) sheet with two copies of the strip side by side.
function makeDoubleStrip(stripDataUrl) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const c = document.createElement('canvas');
      c.width = CFG.output.photoW; c.height = CFG.output.photoH; // 1200×1800
      const ctx = c.getContext('2d');
      ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, c.width, c.height);
      const halfW = c.width / 2;
      const scale = Math.min(halfW / img.width, c.height / img.height);
      const w = img.width * scale, h = img.height * scale;
      const oy = (c.height - h) / 2;
      ctx.drawImage(img, (halfW - w) / 2, oy, w, h);
      ctx.drawImage(img, halfW + (halfW - w) / 2, oy, w, h);
      resolve(c.toDataURL('image/png'));
    };
    img.onerror = reject;
    img.src = stripDataUrl;
  });
}

// ---- settings modal ----
async function openSettings() {
  buildSourceBar().catch(() => {});
  let printers = [];
  try { printers = await window.booth.listPrinters(); } catch {}
  const fillPrinterSelect = (sel, current) => {
    sel.innerHTML = '<option value="">(Máy in mặc định)</option>';
    printers.forEach((p) => {
      const opt = document.createElement('option');
      opt.value = p.name;
      opt.textContent = (p.displayName || p.name) + (p.isDefault ? ' — mặc định' : '');
      if (current === p.name) opt.selected = true;
      sel.appendChild(opt);
    });
  };
  fillPrinterSelect($('#set-printer'), state.printCfg.printerName);
  fillPrinterSelect($('#set-printer-strip'), state.printCfg.stripPrinterName);
  $('#set-paper').value = state.printCfg.paper || 'auto';
  $('#set-copies').value = state.printCfg.copies || 1;
  $('#set-silent').checked = !!state.printCfg.silent;
  $('#set-stripdouble').checked = !!state.printCfg.stripDoubleOn4x6;
  $('#set-rotate').checked = !!state.printCfg.rotate;
  $('#set-tagline').value = (state.brandOverride && typeof state.brandOverride.tagline === 'string')
    ? state.brandOverride.tagline : (CFG.brand.tagline || '');
  $('#set-subfooter').value = (state.brandOverride && state.brandOverride.subFooter) || '';
  buildFrameTextFields();
  buildFrameGroupFields();
  await buildFlowFields();

  // Canon control panel: only when the EDSDK module is present.
  const canonAvail = await window.booth.canon.available().catch(() => false);
  const panel = $('#canon-panel');
  if (canonAvail) { panel.style.display = 'block'; loadCanonPanel(); }
  else { panel.style.display = 'none'; }

  $('#settings-modal').classList.add('show');
}
function saveSettings() {
  state.printCfg = {
    printerName: $('#set-printer').value,
    stripPrinterName: $('#set-printer-strip').value,
    paper: $('#set-paper').value,
    copies: Math.max(1, parseInt($('#set-copies').value, 10) || 1),
    silent: $('#set-silent').checked,
    stripDoubleOn4x6: $('#set-stripdouble').checked,
    rotate: $('#set-rotate').checked,
    __v: PRINT_CFG_VERSION,
  };
  try { localStorage.setItem('booth.print', JSON.stringify(state.printCfg)); } catch {}

  // nội dung trên ảnh (tagline + ngày/dòng dưới)
  state.brandOverride = { tagline: $('#set-tagline').value, subFooter: $('#set-subfooter').value };
  try { localStorage.setItem('booth.brand', JSON.stringify(state.brandOverride)); } catch {}

  saveFrameTextFields();
  saveFrameGroupFields();
  saveFlowFields();
  snapshotLocalSettings();

  $('#settings-modal').classList.remove('show');

  // Đang ở màn Trang trí → dựng lại bản xem trước để áp chữ mới ngay.
  if (_screen === 'decor') { state.framePreviews = {}; renderDecorPreview(); renderDecorFrames(); }
}
// ⚙️ Cài đặt → Luồng chụp (spec 11.1): bật/tắt từng luồng, đặt luồng mặc định (luôn bật, khoá công tắc, đứng đầu),
// chọn hồ sơ sự kiện cho luồng Sự kiện. Luồng đang bật mà chưa có khung → cảnh báo (vẫn cho bật). Lưu → áp từ lượt sau.
let FS = null;   // bản đang sửa: { def, on, evId }
const FLOW_TILE = { normal: 'occ-normal', birthday: 'occ-birthday', event: 'occ-event', wedding: 'occ-wedding', wedding2: 'occ-wedding', students: 'occ-students', photoid: 'occ-photoid' };
// Số khung riêng của luồng (Normal: khung đang hiện cho khách; Sự kiện: khung của hồ sơ đang chọn).
function flowFrameCount(id) {
  if (id === 'normal') {
    return CFG.modes.filter((m) => m.kind === 'photo' && !m.mergeInto)
      .reduce((n, m) => n + ownAndMergedFrames(m).filter((f, i) => i === 0 || !isFrameHidden(f)).length, 0);
  }
  if (id === 'event') {
    const ev = ((state.settings && state.settings.events) || []).find((e) => e.id === FS.evId);
    return ev ? Object.values(ev.frames || {}).reduce((n, l) => n + (Array.isArray(l) ? l.length : 0), 0) : 0;
  }
  if (id === 'photoid') return 1;   // không dùng khung — không báo "chưa có khung"
  return flowFramesOf(id).length;
}
function flowFrameText(id, n) {
  if (id === 'photoid') {
    const c = FS.photoid || photoIdCfg();
    return c.genders.map((g) => g.name).join(' · ') + ' — ' + c.backgrounds.map((b) => b.name.toLowerCase()).join(' / ');
  }
  if (id === 'event' && !FS.evId) return 'Chưa chọn hồ sơ sự kiện (ô bên dưới)';
  if (n > 0) return n + ' khung riêng';
  return id === 'event' ? 'Hồ sơ sự kiện chưa có khung' : 'Chưa có khung riêng — thêm vào C:\\YoungBooth-Frames\\flows\\' + id + '\\frames.json';
}
async function buildFlowFields() {
  try { state.settings = await window.booth.getSettings(); } catch (_e) {}
  await loadFlowFrames();
  const c = flowCfg();
  // Mỗi lúc chỉ chạy 1 luồng: luồng đang chọn = luồng mặc định. names = tên admin nhập cho từng luồng.
  FS = { def: c.def, evId: c.activeEventId, names: { birthday: flowTitleName('birthday'), wedding: flowTitleName('wedding'), wedding2: flowTitleName('wedding2'), students: flowTitleName('students') }, dates: { wedding: flowDate('wedding'), wedding2: flowDate('wedding2') }, photoid: photoIdCfg() };
  const dtIn = $('#set-flow-date');
  if (dtIn) dtIn.oninput = () => { if (isWeddingFlow(FS.def)) FS.dates[FS.def] = dtIn.value; renderFlowAlbum(false); };
  const nm = $('#set-flow-name');
  if (nm) nm.oninput = () => { if (FLOW_COPY[FS.def] && FLOW_COPY[FS.def].nameLabel) FS.names[FS.def] = nm.value; renderFlowAlbum(false); };
  const evs = (state.settings && state.settings.events) || [];
  const sel = $('#set-ev-id');
  sel.innerHTML = '<option value="">— chọn sự kiện —</option>' +
    evs.map((e) => `<option value="${esc(e.id)}"${e.id === FS.evId ? ' selected' : ''}>${esc(e.name)}</option>`).join('');
  sel.onchange = () => { FS.evId = sel.value; renderFlowFields(); };
  renderFlowFields();
  let lan = '';
  try { const i = await window.booth.info(); lan = (i && i.lanUrl) || ''; } catch (_e) {}
  $('#ev-admin-link').textContent = 'Tạo / sửa hồ sơ sự kiện (khung, chữ, thanh toán, giới hạn in): webadmin ' + (lan ? lan + '/admin' : 'http://127.0.0.1:3737/admin');
}
function renderFlowFields() {
  const box = $('#flow-list');
  box.innerHTML = '';
  FLOW_DEFS.forEach((d) => {
    const id = d.id, on = id === FS.def;
    const n = flowFrameCount(id), bad = n === 0;
    const row = document.createElement('label');
    row.className = 'flow-row' + (on ? '' : ' off');
    row.innerHTML = `<span class="ic ${FLOW_TILE[id]}"><svg><use href="#${d.icon}"/></svg></span>` +
      `<span class="tx"><span class="t1"><b>${esc(d.name)}</b><small>· khách thấy là "${esc(d.label)}"</small>${on ? '<span class="def-tag">ĐANG CHẠY</span>' : ''}</span>` +
      `<span class="fr${bad ? ' bad' : ''}"><i></i>${esc(flowFrameText(id, n))}</span></span>` +
      `<input type="radio" name="flow-pick" aria-label="Chạy luồng ${esc(d.name)}"${on ? ' checked' : ''} />`;
    row.querySelector('input').addEventListener('change', (e) => { if (e.target.checked) { FS.def = id; renderFlowFields(); } });
    box.appendChild(row);
  });
  // Ô tên (Sinh nhật: tên bé · Đám cưới: tên cô dâu & chú rể) — chỉ hiện khi luồng đang chọn có tên
  const copy = FLOW_COPY[FS.def] || {}, nmRow = $('#flow-name-row'), nm = $('#set-flow-name');
  if (nmRow) nmRow.style.display = copy.nameLabel ? '' : 'none';
  if (copy.nameLabel && nm) {
    $('#flow-name-label').textContent = copy.nameLabel + ' (luồng ' + FLOW_DEFS.find((x) => x.id === FS.def).name + ')';   // tên nội bộ (Wedding 2), không phải tên khách thấy
    nm.placeholder = copy.namePh || '';
    nm.value = FS.names[FS.def] || '';
  }
  const dtRow = $('#flow-date-row'), dtIn = $('#set-flow-date');
  if (dtRow) dtRow.style.display = isWeddingFlow(FS.def) ? '' : 'none';
  if (dtIn) dtIn.value = FS.dates[FS.def] || '';
  const evRow = $('#flow-ev-row');
  if (evRow) evRow.style.display = FS.def === 'event' ? '' : 'none';
  renderPhotoIdFields();
  renderFlowAlbum(true);
  const label = (id) => FLOW_DEFS.find((x) => x.id === id).label;
  const fd = FLOW_DEFS.find((x) => x.id === FS.def), fname = fd.name + (fd.name !== fd.label ? ` (khách thấy là "${fd.label}")` : '');
  $('#flow-preview').innerHTML = `<b>Khách sẽ thấy: Màn chờ → vào thẳng luồng ${esc(fname)}</b>` +
    `<small>Chỉ hiện khung của luồng ${esc(fd.name)}, không hiện khung của luồng khác.</small>`;
  // Cảnh báo: luồng chưa có khung / hồ sơ sự kiện chưa chạy được
  const warns = [];
  if (FS.def !== 'event' && FS.def !== 'normal' && flowFrameCount(FS.def) === 0)
    warns.push('Luồng ' + FLOW_DEFS.find((x) => x.id === FS.def).name + ' chưa có khung riêng — khách sẽ in bằng khung mặc định của từng kiểu chụp.');
  if (FS.def === 'event') {
    const probe = Object.assign({}, state.settings, { eventMode: { enabled: true, activeEventId: FS.evId } });
    const p = eventProblem(probe);
    if (p) warns.push(p);
  }
  $('#ev-warn').textContent = warns.join('\n');
  $('#ev-warn').style.display = warns.length ? '' : 'none';
}
// Đếm lượt in + album trên Gallery (mọi luồng trừ Normal): "Bắt đầu" → mọi lần in từ giờ được đếm và ảnh in lên
// thư mục <tên + ngày> trên trang Gallery (PhotoID chỉ đếm, không đưa ảnh thẻ lên); "End" (bấm 2 lần) → ngừng.
// Tên album: Wedding / Wedding 2 = tên cô dâu & chú rể (+ ngày cưới) · Birthday = tên bé · Students = lớp / trường ·
// Event = tên hồ sơ sự kiện · PhotoID = "Ảnh thẻ". Luồng không có ô ngày → ngày bấm Bắt đầu.
// Mỗi luồng giữ album + số đếm riêng ở main (flowAlbums[luồng]). refetch = hỏi main số đếm mới nhất.
const ALB_COPY = {
  wedding: { name: 'Album cưới trên Gallery', need: 'Nhập tên cô dâu &amp; chú rể ở ô trên để bật album.' },
  wedding2: { name: 'Album cưới trên Gallery', need: 'Nhập tên cô dâu &amp; chú rể ở ô trên để bật album.' },
  birthday: { name: 'Album sinh nhật trên Gallery', need: 'Nhập tên bé ở ô trên để bật album.' },
  students: { name: 'Album học trò trên Gallery', need: 'Nhập tên lớp / trường ở ô trên để bật album.' },
  event: { name: 'Album sự kiện trên Gallery', need: 'Chọn hồ sơ sự kiện ở ô bên dưới để bật album.' },
  photoid: { name: 'Đếm lượt in ảnh thẻ', need: '' },
};
function albumTitleNow(flow) {
  if (flow === 'photoid') return 'Ảnh thẻ';
  if (flow === 'event') {
    const ev = ((state.settings && state.settings.events) || []).find((e) => e.id === FS.evId);
    return ev ? String(ev.name || ev.id).replace(/\s+/g, ' ').trim() : '';
  }
  return String(FS.names[flow] || '').replace(/\s+/g, ' ').trim();
}
let _albTimer = null;
async function renderFlowAlbum(refetch) {
  const row = $('#flow-wd-row');
  if (!row) return;
  const flow = FS && FS.def, copy = ALB_COPY[flow];
  const show = !!(copy && window.booth.flowAlbum);
  row.style.display = show ? '' : 'none';
  clearTimeout(_albTimer);
  if (!show) return;
  if (refetch || !FS.alb || FS.alb.flow !== flow) {
    try { const r = await window.booth.flowAlbum(flow, 'get'); FS.alb = (r && r.album) || { active: false, flow }; }
    catch (_e) { FS.alb = FS.alb && FS.alb.flow === flow ? FS.alb : { active: false, flow }; }
    if (FS.def !== flow) return;   // admin đã đổi luồng trong lúc chờ
  }
  const a = FS.alb, on = !!a.active, up = a.upload !== false;
  const nameNow = albumTitleNow(flow);
  const dateNow = isWeddingFlow(flow) ? (FS.dates[flow] || '') : '';
  const dateTxt = (iso) => (/^\d{4}-\d{2}-\d{2}$/.test(iso || '') ? iso.split('-').reverse().join('/') : 'hôm nay');
  const stat = (n, t) => `<span><b>${n || 0}</b>${t}</span>`;
  const where = (t, d) => `<b>${esc(t)} · ${esc(dateTxt(d))}</b>`;
  row.classList.toggle('on', on);
  let h = `<div class="wd-head"><span><i class="wd-dot"></i><b>${copy.name}</b> · ${on ? (up ? 'ĐANG LƯU' : 'ĐANG ĐẾM') : 'đang tắt'}</span>` +
    (on ? '<button type="button" class="mk end" id="wd-end">End</button>'
        : `<button type="button" class="mk go" id="wd-start"${nameNow ? '' : ' disabled'}>${up ? 'Bắt đầu lưu album' : 'Bắt đầu đếm'}</button>`) + '</div>';
  if (on) {
    h += `<span class="cam-note">${up ? 'Thư mục' : 'Đợt đếm'}: ${where(a.title, a.date)}</span>` +
      `<div class="wd-stats">${stat(a.prints, 'lần in')}${stat(a.sheets, 'tờ đã in')}` +
      (up ? stat(a.uploaded, 'ảnh đã lên Gallery') + (a.pending ? stat(a.pending, 'ảnh chờ mạng') : '') : '') + '</div>' +
      (a.url ? `<span class="wd-url">${esc(a.url)}</span>` : '');
    if (up && nameNow && nameNow !== a.title) h += '<p class="ev-warn">Tên đang chọn khác tên của album đang lưu. Muốn tạo thư mục mới: bấm End rồi Bắt đầu lại.</p>';
  } else {
    h += `<span class="cam-note">${!nameNow ? copy.need
      : up ? `Bấm Bắt đầu → mọi lần in ở luồng này được đếm và ảnh in được lưu vào thư mục ${where(nameNow, dateNow)} trên Gallery. Xong buổi bấm End.`
        : 'Bấm Bắt đầu → mọi lần in ảnh thẻ được đếm (lần in, số tờ). Ảnh thẻ không đưa lên Gallery. Xong buổi bấm End.'}</span>`;
    if (a.key && a.prints) h += `<span class="cam-note">${up ? 'Album' : 'Đợt'} gần nhất: ${esc(a.title)} · ${esc(dateTxt(a.date))} — ${a.prints} lần in, ${a.sheets || 0} tờ` +
      (up ? `, ${a.uploaded || 0} ảnh trên Gallery${a.pending ? `, ${a.pending} ảnh chờ mạng` : ''}` : '') + '.</span>';
  }
  row.innerHTML = h;
  const st = $('#wd-start'), en = $('#wd-end');
  if (st) st.onclick = async () => {
    st.disabled = true;
    saveFlowFields();   // lưu luôn tên + ngày cho khung in trùng với tên thư mục
    try {
      const r = await window.booth.flowAlbum(flow, 'start', nameNow, dateNow);
      if (r && r.ok) FS.alb = r.album; else alert((r && r.reason) || 'Không bật được album.');
    } catch (e) { alert('Không bật được album: ' + e.message); }
    renderFlowAlbum(false);
  };
  if (en) en.onclick = async () => {
    if (!en.classList.contains('arm')) {   // bấm lần 1: hỏi lại ngay trên nút (tránh chạm nhầm giữa buổi)
      en.classList.add('arm'); en.textContent = 'Bấm lần nữa để kết thúc';
      setTimeout(() => { if (en.isConnected) { en.classList.remove('arm'); en.textContent = 'End'; } }, 4000);
      return;
    }
    en.disabled = true;
    try { const r = await window.booth.flowAlbum(flow, 'end'); if (r && r.ok) FS.alb = r.album; } catch (e) { alert('Không kết thúc được: ' + e.message); }
    renderFlowAlbum(false);
  };
  // Đang mở Cài đặt → cập nhật số đếm / số ảnh đã lên mỗi 5 giây.
  const tick = () => {
    if (!row.isConnected || !row.offsetParent) return;
    if (row.querySelector('.mk.arm')) { _albTimer = setTimeout(tick, 1500); return; }   // đang chờ bấm End lần 2 → đừng vẽ lại
    renderFlowAlbum(true);
  };
  _albTimer = setTimeout(tick, 5000);
}
// Luồng PhotoID: bật/tắt kiểu Nam / Nữ và nền Trắng / Xanh. Không cho tắt lựa chọn cuối cùng của một nhóm.
function renderPhotoIdFields() {
  const row = $('#flow-pid-row');
  if (!row) return;
  row.style.display = FS.def === 'photoid' ? '' : 'none';
  if (FS.def !== 'photoid') return;
  const group = (key, list, label) => {
    const on = FS.photoid[key].map((x) => x.id);
    return `<div class="pid-set"><span class="pid-set-lb">${esc(label)}</span>` + list.map((x) =>
      `<label class="pid-opt"><input type="checkbox" data-k="${key}" value="${x.id}"${on.includes(x.id) ? ' checked' : ''}${on.length === 1 && on[0] === x.id ? ' disabled' : ''}>` +
      (x.color ? `<i class="pid-sw" style="background:${x.color}"></i>` : '') + `${esc(x.name)}</label>`).join('') + '</div>';
  };
  row.innerHTML = group('genders', PHOTO_ID.genders, 'Kiểu chụp') + group('backgrounds', PHOTO_ID.backgrounds, 'Màu nền') +
    '<p class="cam-note">Khách chỉ thấy các lựa chọn đang tích. Chỉ 1 lựa chọn → tự chọn, bỏ qua bước đó.</p>';
  row.querySelectorAll('input').forEach((el) => el.addEventListener('change', () => {
    const k = el.dataset.k, list = k === 'genders' ? PHOTO_ID.genders : PHOTO_ID.backgrounds;
    const ids = [...row.querySelectorAll(`input[data-k="${k}"]:checked`)].map((x) => x.value);
    FS.photoid = Object.assign({}, FS.photoid, { [k]: list.filter((x) => ids.includes(x.id)) });
    renderFlowFields();
  }));
}
function saveFlowFields() {
  if (!FS || !window.booth.setFlows) return;
  const c = flowCfg(), f = (state.settings && state.settings.flows) || null;
  const clean = (v) => String(v || '').replace(/\s+/g, ' ').trim();
  const names = { birthday: clean(FS.names.birthday), wedding: clean(FS.names.wedding), wedding2: clean(FS.names.wedding2), students: clean(FS.names.students) };
  const on = {};
  FLOW_DEFS.forEach((d) => { on[d.id] = d.id === FS.def; });
  const isoOr = (v) => (/^\d{4}-\d{2}-\d{2}$/.test(v || '') ? v : '');
  const dates = { wedding: isoOr(FS.dates.wedding), wedding2: isoOr(FS.dates.wedding2) };
  const flag = (list, on) => Object.fromEntries(list.map((x) => [x.id, on.some((y) => y.id === x.id)]));
  const pidNow = photoIdCfg();
  const photoid = { genders: flag(PHOTO_ID.genders, FS.photoid.genders), backgrounds: flag(PHOTO_ID.backgrounds, FS.photoid.backgrounds) };
  const pidSame = JSON.stringify(photoid) === JSON.stringify({ genders: flag(PHOTO_ID.genders, pidNow.genders), backgrounds: flag(PHOTO_ID.backgrounds, pidNow.backgrounds) });
  const same = f && pidSame && c.def === FS.def && c.activeEventId === FS.evId
    && Object.keys(names).every((k) => flowTitleName(k) === names[k])
    && Object.keys(dates).every((k) => flowDate(k) === dates[k])
    && FLOW_DEFS.every((d) => !!c.on[d.id] === on[d.id]);
  if (same) return;
  window.booth.setFlows({ def: FS.def, enabled: on, activeEventId: FS.evId, names, dates, photoid }).then((r) => {
    if (r && r.settings) { state.settings = r.settings; _flowKey = null; maybeApplyFlow(); }
  }).catch((e) => alert('Không lưu được luồng chụp: ' + e.message));
}
// Dựng ô nhập chữ cho mọi khung có `texts` (sửa tên/ngày/lời mời... ngay trong app).
// Ô nhập chữ trên khung, gom theo NHÓM: mode.texts (nhóm = id kiểu chụp) + frames[].texts (nhóm = textGroup).
// 1 nhóm hiện 1 lần (khử trùng theo nhóm + id chữ) → admin nhập 1 lần, áp cho cả bộ khung.
// Tên kiểu chụp hiện cho nhân viên: kiểu đã gộp (Chia Đôi) mang tên kiểu đích (Ngọt Ngào).
function modeLabel(m) {
  const t = m && m.mergeInto && CFG.modes.find((x) => x.id === m.mergeInto);
  return t ? t.name : (m && m.name) || '';
}
function frameTextGroups() {
  const groups = new Map();
  const add = (g, label, t, hidden) => {
    if (!groups.has(g)) groups.set(g, { label, texts: new Map(), allHidden: true });
    const G = groups.get(g);
    if (!G.texts.has(t.id)) G.texts.set(t.id, t);
    if (!hidden) G.allHidden = false;
  };
  (CFG.modes || []).forEach((m) => {
    const mLabel = m.mergeInto ? modeLabel(m) + ' · ' + ((m.frames && m.frames[0] && m.frames[0].name) || m.name) : m.name;
    (m.texts || []).forEach((t) => add(m.id, mLabel, t, false));
    (Array.isArray(m.frames) ? m.frames : []).forEach((f) => {   // GIF/Boomerang dùng frames = số khung hình
      if (!f.texts || !f.texts.length) return;
      const g = f.textGroup || m.id;
      const label = (CFG.textGroups && CFG.textGroups[g]) || (f.textGroup ? f.name : mLabel);
      f.texts.forEach((t) => add(g, label, t, isFrameHidden(f)));
    });
  });
  return groups;
}
const ftInputId = (g, tid) => 'ft-' + String(g).replace(/[^a-zA-Z0-9_-]/g, '_') + '-' + tid;
function buildFrameTextFields() {
  const wrap = $('#frame-text-wrap');
  const box = $('#frame-text-fields');
  if (!wrap || !box) return;
  const store = getFrameTextStore();
  const groups = frameTextGroups();
  box.innerHTML = '';
  if (!groups.size) { wrap.style.display = 'none'; return; }
  wrap.style.display = 'block';
  groups.forEach((G, g) => {
    const grp = document.createElement('div');
    grp.className = 'ft-group';
    grp.innerHTML = `<div class="ft-title">${esc(G.label)}${G.allHidden ? ' <small>(đang ẩn)</small>' : ''}</div>`;
    G.texts.forEach((t) => {
      const key = g + '.' + t.id;
      const val = (store[key] != null) ? store[key] : (t.value || '');
      const row = document.createElement('div');
      row.className = 'set-row col';
      const inpId = ftInputId(g, t.id);
      row.innerHTML = `<label for="${inpId}">${esc(t.label || t.id)}</label>` +
        `<input type="text" id="${inpId}" class="set-text" value="${String(val).replace(/"/g, '&quot;')}"` +
        (t.id === 'date' ? ' placeholder="Để trống = ngày hôm nay"' : ' placeholder="Để trống = không in dòng này"') + ' />';
      grp.appendChild(row);
    });
    box.appendChild(grp);
  });
}
function saveFrameTextFields() {
  const store = getFrameTextStore();   // giữ giá trị của nhóm không hiện (nếu có)
  frameTextGroups().forEach((G, g) => {
    G.texts.forEach((t) => {
      const el = document.getElementById(ftInputId(g, t.id));
      if (!el) return;
      // Chỉ lưu chữ ĐÃ SỬA; để nguyên như mặc định → không lưu (đổi chữ mặc định sau này khung tự đổi theo).
      if (el.value === (t.value || '')) delete store[g + '.' + t.id];
      else store[g + '.' + t.id] = el.value;
    });
  });
  try { localStorage.setItem('booth.frameText', JSON.stringify(store)); } catch (_e) {}
}

// Bật/tắt khung dịp lễ / sự kiện: công tắc cả nhóm + từng khung (lưu booth.frameGroups / booth.frameHidden).
function frameGroupList() {
  const groups = new Map();
  (CFG.modes || []).forEach((m) => (Array.isArray(m.frames) ? m.frames : []).forEach((f) => {
    const g = frameGroupKey(f);
    if (!g) return;
    if (!groups.has(g)) groups.set(g, []);
    groups.get(g).push({ m, f });
  }));
  return groups;
}
function buildFrameGroupFields() {
  const wrap = $('#frame-group-wrap'), box = $('#frame-group-fields');
  if (!wrap || !box) return;
  const groups = frameGroupList();
  box.innerHTML = '';
  if (!groups.size) { wrap.style.display = 'none'; return; }
  wrap.style.display = 'block';
  const on = getFrameGroupsOn();
  groups.forEach((list, g) => {
    const label = (CFG.frameGroups && CFG.frameGroups[g]) || g;
    const el = document.createElement('div');
    el.className = 'fg-group';
    const gid = 'fg-' + g.replace(/[^a-zA-Z0-9_-]/g, '_');
    el.innerHTML = `<div class="set-row"><label for="${gid}"><b>${esc(label)}</b> <small>(${list.length} khung)</small></label>` +
      `<input type="checkbox" id="${gid}" data-group="${esc(g)}" ${on[g] ? 'checked' : ''} /></div>` +
      `<div class="fg-items">${list.map(({ m, f }) => `<label class="fg-item"><input type="checkbox" data-frame="${esc(f.id)}" data-group="${esc(g)}" ${isFrameHidden(f) ? '' : 'checked'} />${esc(modeLabel(m))} · ${esc(m.mergeInto ? mergedName(m, f) : f.name)}</label>`).join('')}</div>`;
    el.querySelector('#' + gid).addEventListener('change', (e) => {   // bật/tắt cả nhóm 1 lần
      el.querySelectorAll('input[data-frame]').forEach((cb) => { cb.checked = e.target.checked; });
    });
    box.appendChild(el);
  });
}
function saveFrameGroupFields() {
  const box = $('#frame-group-fields');
  if (!box || !box.children.length) return;
  const on = getFrameGroupsOn(), own = getFrameVis();
  box.querySelectorAll('input[data-group]:not([data-frame])').forEach((cb) => { on[cb.dataset.group] = cb.checked; });
  box.querySelectorAll('input[data-frame]').forEach((cb) => {
    const groupOn = !!on[cb.dataset.group];
    if (cb.checked === groupOn) delete own[cb.dataset.frame];   // giống công tắc nhóm → theo nhóm
    else own[cb.dataset.frame] = !cb.checked;                   // khác nhóm → ghi đè riêng (true = ẩn)
  });
  try { localStorage.setItem('booth.frameGroups', JSON.stringify(on)); localStorage.setItem('booth.frameHidden', JSON.stringify(own)); } catch (_e) {}
}

// Cài đặt chỉ dành cho nhân viên: giữ góc phải-trên màn hình 3 giây → nhập PIN quản trị.
(function setupStaffAccess() {
  const corner = document.getElementById('staff-corner');
  const modal = $('#pin-modal'), input = $('#pin-input'), err = $('#pin-err');
  if (!corner || !modal) return;
  let timer = null;
  const cancel = () => { if (timer) { clearTimeout(timer); timer = null; } };
  corner.addEventListener('pointerdown', () => {
    cancel();
    timer = setTimeout(() => { timer = null; err.textContent = ''; input.value = ''; modal.classList.add('show'); setTimeout(() => input.focus(), 50); }, 3000);
  });
  ['pointerup', 'pointerleave', 'pointercancel'].forEach((ev) => corner.addEventListener(ev, cancel));
  $('#pin-cancel').addEventListener('click', () => modal.classList.remove('show'));
  $('#pin-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const r = await window.booth.pay.verifyPin(input.value).catch(() => ({ ok: false }));
    input.value = '';
    if (!r.ok) { err.textContent = 'Sai PIN, thử lại.'; return; }
    modal.classList.remove('show');
    openSettings();
  });
})();
$('#btn-settings-save').addEventListener('click', saveSettings);
// Kiểm tra cắt 2 inch: hỏi driver của máy in dải (trống → máy in ảnh → máy in mặc định) xem app có bật được cắt không. Không in gì.
$('#btn-cut-check').addEventListener('click', async () => {
  const btn = $('#btn-cut-check'), note = $('#cut-check-note');
  const name = $('#set-printer-strip').value || $('#set-printer').value || '';
  btn.disabled = true; note.textContent = 'Đang đọc cài đặt của máy in…';
  try {
    const r = await window.booth.cutCheck(name);
    if (r.ok) note.textContent = `✓ Máy in "${r.printer}": app bật được cắt 2 inch (${r.cut}). Tờ TrueLove sẽ được cắt thành 2 dải.`;
    else if (r.error) note.textContent = `✗ Không đọc được máy in "${r.printer || '(mặc định)'}": ${r.error}. Chi tiết: ${r.file}`;
    else note.textContent = `✗ Driver máy in "${r.printer}" không có mục cắt để app bật — TrueLove sẽ in nguyên tờ. Gửi file ${r.file} cho người hỗ trợ.`;
  } catch (e) { note.textContent = '✗ Lỗi kiểm tra: ' + e.message; }
  btn.disabled = false;
});
$('#btn-settings-close').addEventListener('click', () => $('#settings-modal').classList.remove('show'));

// ---- Canon camera control panel (inside settings) ----
const CAM_OPTIONS = {
  ISOSpeed: ['Auto', '100', '200', '400', '800', '1600', '3200', '6400', '12800'],
  Av: ['1.8', '2.0', '2.8', '4.0', '5.6', '8.0', '11', '16', '22'],
  Tv: ['1/30', '1/50', '1/60', '1/100', '1/125', '1/200', '1/250', '1/500', '1/1000', '1/2000'],
  ExposureCompensation: ['-2', '-1 2/3', '-1 1/3', '-1', '-2/3', '-1/3', '0', '+1/3', '+2/3', '+1', '+1 1/3', '+1 2/3', '+2'],
  WhiteBalance: ['Auto', 'Daylight', 'Cloudy', 'Tungsten', 'Fluorescent', 'Flash', 'Shade'],
};

async function loadCanonPanel() {
  const note = $('#cam-note');
  const readout = $('#cam-readout');
  const res = await window.booth.canon.getSettings().catch(() => ({ ok: false }));
  if (!res.ok) {
    readout.innerHTML = '';
    document.querySelectorAll('.cam-ctl').forEach((s) => { s.innerHTML = ''; s.disabled = true; });
    note.textContent = 'Chưa kết nối máy Canon. Vào chụp bằng nguồn "Máy ảnh Canon" rồi mở lại để điều khiển.';
    return;
  }
  const s = res.settings || {};
  // read-only pills
  const pill = (label, val) => val != null ? `<span class="pill">${label}: <b>${val}</b></span>` : '';
  readout.innerHTML =
    pill('Máy', s.ProductName) + pill('Pin', s.BatteryLevel) + pill('Còn chụp', s.AvailableShots) +
    pill('Chế độ', s.AEMode);
  // editable selects
  Object.keys(CAM_OPTIONS).forEach((key) => {
    const sel = $('#cam-' + key);
    if (!sel) return;
    sel.disabled = false;
    sel.innerHTML = '';
    const cur = s[key] != null ? String(s[key]) : '';
    if (cur && !CAM_OPTIONS[key].includes(cur)) {
      const o = document.createElement('option'); o.value = cur; o.textContent = cur + ' (hiện tại)'; o.selected = true; sel.appendChild(o);
    }
    CAM_OPTIONS[key].forEach((v) => {
      const o = document.createElement('option'); o.value = v; o.textContent = v;
      if (v === cur) o.selected = true;
      sel.appendChild(o);
    });
    sel.onchange = async () => {
      const r = await window.booth.canon.setSetting(key, sel.value).catch((e) => ({ ok: false, reason: e.message }));
      if (!r.ok) { note.textContent = 'Không đặt được ' + key + ': ' + (r.reason || ''); }
      else { note.textContent = 'Đã đổi ' + key + ' = ' + sel.value; }
      loadCanonPanel();
    };
  });
  note.textContent = 'Đổi thông số sẽ áp ngay lên máy ảnh.';
}
$('#cam-refresh').addEventListener('click', loadCanonPanel);

/* ================= 4.6 IN VÀ LẤY ẢNH =================
   Vào màn là in ngay đúng số bản khách đã chọn ở màn Trang trí (state.copies, mặc định 1) — 1 lần gửi.
   QR lấy ảnh hiện ngay trên màn. In xong → "Tự quay về màn chờ sau N giây". Xong → về Màn chờ, xoá lượt. */
// n = số bản của lần gửi đang chạy · total = tổng số bản đã in của tấm này (gồm các lần "In thêm") · coolUntil = mốc mở lại nút In thêm.
// seq = in lần lượt từng bản (luồng cưới): { i: bản đang in (1…n), waitUntil: mốc gửi bản tiếp } · more = số bản của lần In thêm.
const PJ = { out: null, n: 0, total: 0, busy: false, done: false, err: '', t0: 0, est: 0, timer: null, coolUntil: 0, coolTimer: null, seq: null, more: 1 };
function openPrintScreen() {
  const out = state.lastOutput;
  if (!out) return;
  const motion = out.kind !== 'photo';
  const img = $('#print-img'), vid = $('#print-video');
  $('.prt').classList.toggle('motion', out.kind === 'video');
  $('.prt').classList.toggle('square', out.kind === 'gif');
  vid.classList.toggle('on', out.kind === 'video');
  if (out.kind === 'video') { vid.src = out.dataUrl; vid.play().catch(() => {}); }
  else { vid.pause(); vid.removeAttribute('src'); img.src = out.dataUrl; }
  img.classList.toggle('portrait', !motion && isPortrait(effectiveMode()));
  // QR: cùng link với QR in trên ảnh (cloud) — hiện NGAY khi vào màn, khách quét được luôn; ảnh tải lên chạy ngầm
  // (trang gallery tự chờ ảnh lên). Tải lên cloud lỗi → đổi sang QR link LAN (điện thoại cần chung Wi-Fi).
  const qr = $('#print-qr'), note = $('#print-qr-note');
  qr.removeAttribute('src');
  $('#print-qr-wait').textContent = 'Đang tạo mã…';
  const guide = motion ? 'Quét bằng camera điện thoại để tải ảnh động' : 'Quét bằng camera điện thoại để tải ảnh gốc và GIF';
  note.textContent = guide;
  const q = CFG.galleryQR || {};
  if (q.enabled && q.mode === 'session' && state.qrUrl && out.kind !== 'video' && CFG.gallery && CFG.gallery.enabled) {
    makeQRCached(state.qrUrl).then((d) => {
      if (state.lastOutput !== out || !d || qr.getAttribute('src')) return;
      qr.src = d;
      note.textContent = guide + ' · ảnh hiện sau vài giây';
    });
  }
  ensureShare().then((res) => {
    if (state.lastOutput !== out || !res) return;
    if (res.qrDataUrl) qr.src = res.qrDataUrl;
    note.textContent = res.cloud ? guide : 'Điện thoại cần dùng chung Wi‑Fi với máy này';
  }).catch(() => { if (state.lastOutput === out && !qr.getAttribute('src')) $('#print-qr-wait').textContent = 'Chưa tạo được mã QR'; });
  clearInterval(PJ.coolTimer);
  Object.assign(PJ, { out, n: motion ? 0 : Math.min(state.copies || 1, printsLeft()), total: 0, busy: false, done: false, err: '', coolUntil: 0, coolTimer: null, seq: null, more: 1 });
  renderPrintMore();
  $('#print-status').hidden = motion;
  stopAutoBack();
  show('print');
  if (motion) {
    $('#print-title').textContent = 'Ảnh động của bạn đây!';
    $('#print-sub').textContent = 'Quét QR để lấy ảnh về điện thoại';
    startAutoBack();
    return;
  }
  runPrint();
}
function renderPrintUI() {
  const st = $('#print-status');
  st.classList.toggle('done', PJ.done || PJ.n === 0);
  st.classList.toggle('err', !!PJ.err);
  let pct = PJ.done ? 100 : PJ.busy ? 100 * Math.min(0.92, (Date.now() - PJ.t0) / PJ.est) : 0;
  if (PJ.busy && PJ.seq) pct = 100 * ((PJ.seq.i - 1) + Math.min(0.92, (Date.now() - PJ.seq.t0) / seqStepMs())) / PJ.n;
  pct = Math.round(pct);
  $('#print-pct').textContent = PJ.err || PJ.n === 0 ? '' : pct + '%';
  $('#print-bar').style.width = (PJ.err ? 0 : PJ.n === 0 ? 100 : pct) + '%';
  if (PJ.err) {
    $('#print-label').textContent = 'Chưa in được · nhờ nhân viên kiểm tra máy in';
    $('#print-title').textContent = 'Chưa in được ảnh';
    $('#print-sub').textContent = 'Bạn vẫn quét QR để lấy ảnh gốc';
  } else if (PJ.n === 0) {
    $('#print-label').textContent = 'Đã in đủ số bản của sự kiện';
    $('#print-title').textContent = 'Ảnh của bạn đây!';
    $('#print-sub').textContent = 'Quét QR để lấy ảnh gốc';
  } else if (PJ.done) {
    $('#print-label').textContent = `Đã in xong · ${PJ.total || PJ.n} bản`;
    $('#print-title').textContent = 'Ảnh của bạn đây!';
    $('#print-sub').textContent = 'Lấy bản in ở khay bên dưới máy';
  } else if (PJ.seq) {
    const wait = Math.ceil((PJ.seq.waitUntil - Date.now()) / 1000);
    $('#print-label').textContent = wait > 0 ? `Đã in bản ${PJ.seq.i}/${PJ.n} · bản tiếp theo sau ${wait} giây`
      : `Đang in bản ${PJ.seq.i}/${PJ.n}…`;
    $('#print-title').textContent = 'Đang in ảnh của bạn…';
    $('#print-sub').textContent = 'Máy in từng bản một, bạn chờ chút nhé';
  } else {
    $('#print-label').textContent = PJ.total ? `Đang in thêm… ${PJ.n} bản` : `Đang in… ${PJ.n} bản`;
    $('#print-title').textContent = 'Đang in ảnh của bạn…';
    $('#print-sub').textContent = 'Trong lúc chờ, bạn quét QR để lấy ảnh gốc';
  }
}
async function runPrint() {
  const out = PJ.out;
  if (!PJ.n) { renderPrintUI(); startAutoBack(); return; }
  PJ.busy = true; PJ.done = false; PJ.err = ''; PJ.t0 = Date.now(); PJ.est = 9000 + 7000 * PJ.n;
  renderPrintMore();
  clearInterval(PJ.timer);
  PJ.timer = setInterval(() => { if (PJ.out === state.lastOutput) renderPrintUI(); }, 400);
  renderPrintUI();
  try {
    if (seqPrint() && PJ.n > 1) {
      // Luồng cưới: gửi từng bản, giữa 2 bản chờ printSeconds + restSeconds (tránh quá tải máy in)
      let printed = 0;
      $('#btn-done').disabled = true;   // đang in dở → không cho về màn chờ (mất các bản còn lại)
      for (let i = 1; i <= PJ.n; i++) {
        PJ.seq = { i, t0: Date.now(), waitUntil: 0 };
        renderPrintUI();
        const r = await doPrint(1, { noAlbum: true });
        if (r && r.success === false) break;   // hết lượt in của sự kiện / huỷ hộp thoại in
        printed++; PJ.total++;
        if (i < PJ.n) {
          PJ.seq.waitUntil = PJ.seq.t0 + seqStepMs();
          while (Date.now() < PJ.seq.waitUntil) { renderPrintUI(); await new Promise((ok) => setTimeout(ok, 250)); }
        }
      }
      if (printed) { PJ.done = true; PJ.n = printed; reportFlowPrint(printed); }   // cả loạt N bản = 1 lần in, N tờ
      else if (!PJ.total) PJ.n = 0; else PJ.done = true;
    } else {
      const r = await doPrint(PJ.n);
      if (r && r.success === false) { if (!PJ.total) PJ.n = 0; else PJ.done = true; }   // hết lượt in của sự kiện / khách huỷ hộp thoại in
      else { PJ.done = true; PJ.total += PJ.n; }
    }
  } catch (e) {
    PJ.err = e.message || 'lỗi máy in';
    if (PJ.out === out) alert('Lỗi khi in: ' + PJ.err);
  } finally {
    PJ.busy = false; PJ.seq = null;
    $('#btn-done').disabled = false;
    clearInterval(PJ.timer); PJ.timer = null;
  }
  if (PJ.out !== out) return;   // khách đã bấm Xong / về màn chờ
  startPrintCooldown();
  renderPrintUI();
  updatePrintBtn();
  startAutoBack();
}
// ---- Nút "In thêm 1 bản" (mọi luồng, chỉ ảnh tĩnh; chủ app 28/12/2026) ----
// Mỗi lần in xong (kể cả lần in đầu) nút khoá CFG.printMoreGapSeconds giây, đếm ngược trên nút, rồi mới bấm tiếp được.
// Sự kiện giới hạn số bản in → hết lượt thì ẩn nút.
const printMoreGapMs = () => (seqPrint() ? seqStepMs()
  : Math.max(0, Number(CFG.printMoreGapSeconds != null ? CFG.printMoreGapSeconds : 3)) * 1000);
// Luồng cưới: in lần lượt từng bản. 1 bước = thời gian máy in ra 1 tờ + thời gian nghỉ (mặc định 5 + 3 = 8 giây).
const seqPrint = () => isWeddingFlow();
function seqStepMs() {
  const c = CFG.weddingSeqPrint || {};
  const sec = (v, d) => Math.max(0, Number(v != null ? v : d) || 0);
  return (sec(c.printSeconds, 5) + sec(c.restSeconds, 3)) * 1000;
}
function startPrintCooldown() {
  clearInterval(PJ.coolTimer);
  PJ.coolUntil = Date.now() + printMoreGapMs();
  PJ.coolTimer = setInterval(() => {
    if (Date.now() >= PJ.coolUntil) { clearInterval(PJ.coolTimer); PJ.coolTimer = null; }
    renderPrintMore();
  }, 250);
  renderPrintMore();
}
function renderPrintMore() {
  const b = $('#btn-print-more');
  if (!b) return;
  const out = PJ.out, photo = !!out && out.kind === 'photo';
  b.hidden = !photo || !(PJ.done || PJ.err || PJ.busy) || printsLeft() <= 0;
  // Luồng cưới: thêm bộ chọn số bản cho lần In thêm (tối đa CFG.maxCopies, không vượt số bản còn lại của sự kiện)
  const row = $('#print-more-row'), multi = !b.hidden && seqPrint();
  if (row) row.hidden = !multi;
  if (b.hidden) return;
  const max = Math.max(1, Math.min(CFG.maxCopies || 10, printsLeft()));
  PJ.more = multi ? Math.max(1, Math.min(PJ.more || 1, max)) : 1;
  if (multi) {
    $('#pm-val').textContent = PJ.more;
    $('#pm-dec').disabled = PJ.busy || PJ.more <= 1;
    $('#pm-inc').disabled = PJ.busy || PJ.more >= max;
  }
  const left = Math.ceil((PJ.coolUntil - Date.now()) / 1000);
  b.disabled = PJ.busy || left > 0;
  b.querySelector('.lbl').textContent = PJ.busy ? 'Đang in…' : left > 0 ? `In thêm sau ${left} giây` : `In thêm ${PJ.more} bản`;
}
$('#pm-inc').addEventListener('click', () => { PJ.more = (PJ.more || 1) + 1; renderPrintMore(); });
$('#pm-dec').addEventListener('click', () => { PJ.more = (PJ.more || 1) - 1; renderPrintMore(); });
$('#btn-print-more').addEventListener('click', () => {
  if (PJ.busy || !PJ.out || Date.now() < PJ.coolUntil || printsLeft() <= 0) return;
  stopAutoBack();
  PJ.n = seqPrint() ? Math.max(1, Math.min(PJ.more || 1, printsLeft())) : 1;
  runPrint();
});
$('#btn-done').addEventListener('click', () => goHome());
// Tự về màn chờ sau N giây (mặc định 60) khi đã in xong; chạm vào màn In thì đếm lại.
let _autoBack = null;
function stopAutoBack() { if (_autoBack) { clearInterval(_autoBack.t); _autoBack = null; } $('#print-auto').textContent = ''; }
function startAutoBack() {
  stopAutoBack();
  const secs = CFG.printReturnSeconds || 60;
  _autoBack = { left: secs, secs, t: null };
  const paint = () => { $('#print-auto').textContent = `Tự quay về màn chờ sau ${_autoBack.left} giây`; };
  paint();
  _autoBack.t = setInterval(() => {
    if (!_autoBack) return;
    if (--_autoBack.left <= 0) { stopAutoBack(); goHome(); return; }
    paint();
  }, 1000);
}
screens.print.addEventListener('pointerdown', () => { if (_autoBack) { _autoBack.left = _autoBack.secs; $('#print-auto').textContent = `Tự quay về màn chờ sau ${_autoBack.left} giây`; } });

// Build the shareable session (photo + GIF + Boomerang for photo modes) once.
async function ensureShare() {
  if (state._shareRes) return state._shareRes;
  // Ưu tiên QR cloud — CÙNG link với QR in trên ảnh, quét được ở mọi nơi.
  const q = CFG.galleryQR || {};
  if (q.enabled && q.mode === 'session' && state.qrUrl && state.lastOutput.kind !== 'video') {
    const r = await pushSessionOnce();
    if (r && r.ok) {
      const qrDataUrl = await makeQRCached(state.qrUrl);
      if (qrDataUrl) {
        state._shareRes = { pageUrl: state.qrUrl, qrDataUrl, files: r.files, cloud: true };
        return state._shareRes;
      }
    }
  }
  // Không có mạng / cloud lỗi → link LAN (điện thoại cần chung Wi-Fi).
  const files = [];
  const k = state.lastOutput.kind;
  const mainRole = k === 'video' ? 'video' : k === 'gif' ? 'animation' : 'photo';
  files.push({ role: mainRole, dataUrl: state.lastOutput.dataUrl });
  if (state.mode && state.mode.kind === 'photo') {
    const anim = await ensureSessionAnim().catch(() => null);
    if (anim) {
      files.push({ role: 'gif', dataUrl: anim.gif });
      files.push({ role: 'boomerang', dataUrl: anim.boomerang });
    }
  }
  const evId = eventIdOf();
  const mp4Job = k === 'video' ? null : await prepMp4Job().catch(() => null);
  const res = await window.booth.saveSession(files, evId);
  state._shareRes = res;
  if (res && res.sid) runMp4Job(mp4Job, (fs2) => window.booth.saveSession(fs2, evId, res.sid));   // bản MP4 thêm vào cùng trang LAN
  return state._shareRes;
}

// Huỷ ở bất kỳ bước nào / Xong / hết giờ chờ → về Màn chờ, xoá toàn bộ lượt.
function goHome() {
  abortRun();
  stopAutoBack();
  PJ.out = null; clearInterval(PJ.timer); PJ.timer = null;
  state.retaking = false;
  $('#retake-modal').classList.remove('show');
  state.mode = null;
  $('#cam-hint-top').textContent = camHint();
  if (videoWrap.parentNode !== $('#cam-host')) $('#cam-host').appendChild(videoWrap);
  // Đóng mọi lớp phủ — nếu không, khách sau sẽ thấy ảnh khách trước.
  ['#settings-modal', '#pin-modal', '#notice-modal', '#confirm-modal'].forEach((sel) => { const el = $(sel); if (el) el.classList.remove('show'); });
  resetSession();
  state.mode = null; state.photoId = null;
  ['#print-img', '#decor-img', '#sel-preview', '#print-qr'].forEach((sel) => $(sel).removeAttribute('src'));
  { const v = $('#print-video'); v.pause(); v.removeAttribute('src'); }
  // decor-layer: chỉ xoá sticker của khách trước — GIỮ #slot-ring (xoá cả lớp làm lượt sau mở Trang trí bị lỗi → màn trống, không có khung)
  $('#decor-layer').querySelectorAll('.dst').forEach((d) => d.remove());
  ['#decor-frames', '#select-grid', '#shot-progress'].forEach((sel) => { $(sel).innerHTML = ''; });
  try { stopPayPoll && stopPayPoll(); } catch (_e) {}
  stopCamera();
  show('home');
  applyFlow();      // admin đổi luồng / sự kiện trong lúc khách chụp → áp dụng bây giờ
  resetConsent();
  updatePrintBtn();
}

// ---- Đăng gallery công khai ----
// Luồng thường: bấm In là LUÔN đăng gallery chung (không hỏi khách). Luồng sự kiện: theo cài đặt của sự kiện
// (event.gallery.public — ban tổ chức chọn trong webadmin, mặc định riêng tư).
function resetConsent() {
  const pub = state.flow ? !!(state.flow.gallery && state.flow.gallery.public) : true;
  state.publicShare = pub;
  try { window.booth.setPublic(pub); } catch (_e) {}
}
resetConsent();

// ---- Tự về màn chờ khi để trống quá lâu (booth tự phục vụ) ----
(function setupIdleReset() {
  const secs = ((CFG.kiosk || {}).idleResetSeconds) || 0;
  if (!secs) return;
  let last = Date.now();
  const bump = () => { last = Date.now(); };
  ['pointerdown', 'keydown', 'touchstart', 'click'].forEach((ev) => document.addEventListener(ev, bump, { passive: true }));
  setInterval(() => {
    if (state.busy || PJ.busy) { last = Date.now(); return; }      // đang chụp / xử lý / in → không reset
    if (_screen === 'print') { last = Date.now(); return; }       // màn In có bộ đếm "tự quay về" riêng
    if (screens.home && screens.home.classList.contains('active')) { last = Date.now(); return; }
    if (Date.now() - last > secs * 1000) { last = Date.now(); goHome(); }
  }, 3000);
})();
$('#btn-start').addEventListener('click', startFlow);
// Webadmin / Cài đặt lưu → áp luồng mới ngay nếu đang ở màn chờ, không thì sau lượt hiện tại.
if (window.booth.onSettingsChanged) window.booth.onSettingsChanged(async (s) => { state.settings = s; await loadExternalEventFrames(); await loadFlowFrames(); _flowKey = null; maybeApplyFlow(); });

// ---- init ----
window.addEventListener('DOMContentLoaded', async () => {
  resetSession();
  buildModeGrid();
  buildSourceBar(false); // don't power on the webcam just to read labels at startup
  renderHomeFan();
  renderHomeChips();
  buildHomeShowcase();
  show('home');
  ensureFrameFonts();
  try { state.settings = await window.booth.getSettings(); } catch (_e) {}
  await loadExternalEventFrames();
  await loadFlowFrames();
  try { applyFlow(true); } finally { document.body.classList.remove('flow-loading'); }   // đã biết luồng admin chọn → mới hiện màn chờ (không nháy giao diện Normal)
  snapshotLocalSettings();   // luồng thường hoặc sự kiện đang bật (dựng luôn ảnh mẫu khung)
});

// Dải "mẫu khung" ở màn hình chờ (thẻ ưu đãi + ảnh mẫu khung).
function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}
// Màn chờ (spec 4.1): 4 bản in mẫu ĐỨNG THẲNG, xếp chồng trong vùng 580×640 (left, top, rộng — từ sau ra trước).
// Luồng sự kiện: tối đa 3 bản in mẫu dùng chính khung của sự kiện.
// Chữ riêng của từng luồng: home = tiêu đề màn chờ · ph = chữ trong khung ảnh trống · mode(name) = tiêu đề màn chọn kiểu
// (name = tên admin nhập trong Cài đặt → Luồng chụp; Sự kiện = tên hồ sơ sự kiện).
const FLOW_COPY = {
  normal: { home: 'Bắt trọn<br><em>khoảnh khắc</em><br>của bạn' },
  birthday: { home: 'Bắt trọn <em>khoảnh khắc</em> của bé', ph: 'Ảnh sinh nhật', nameLabel: 'Tên bé',
    namePh: 'vd: Minh Anh → "Minh Anh và những người bạn"', mode: (n) => (n || 'Bé') + ' và những người bạn' },
  wedding: { home: 'Bắt trọn <em>khoảnh khắc</em> ngày cưới', ph: 'Ảnh cưới', nameLabel: 'Tên cô dâu & chú rể',
    namePh: 'vd: Lan & Nam → "Lan & Nam và những người thương"', mode: (n) => (n || 'Cô dâu & Chú rể') + ' và những người thương',
    // Tên thẻ kiểu chụp riêng của luồng (theo id kiểu: A 1 ảnh · B 2 ảnh · C dải 3 ảnh · F 4 ảnh)
    modeNames: { A: 'Lover', B: 'LoveSick', C: 'TrueLove', F: 'Happy' } },
  students: { home: 'Bắt trọn <em>khoảnh khắc</em> tuổi học trò', ph: 'Ảnh học trò', nameLabel: 'Tên lớp / trường',
    namePh: 'vd: 12A1 → "12A1 và những người bạn"', mode: (n) => (n || 'Lớp mình') + ' và những người bạn' },
  photoid: { home: 'Chụp <em>ảnh thẻ</em><br>lấy ngay tại chỗ', ph: 'Ảnh thẻ' },
  event: { home: 'Bắt trọn <em>khoảnh khắc</em> tại sự kiện', ph: 'Ảnh sự kiện', mode: (n) => n || 'Bạn muốn chụp kiểu nào?' },
};
FLOW_COPY.wedding2 = FLOW_COPY.wedding;   // Wedding 2: cùng chữ, cùng tên thẻ kiểu chụp (Lover · LoveSick · TrueLove · Happy)
// Màn chờ luồng thường (thiết kế young-booth-homepage.html 13/11/2026): [kiểu, left, top, rộng, độ nghiêng] trong vùng 580×640,
// từ sau ra trước — dải Nhật Ký, Ngọt Ngào nghiêng phải, Dịu Dàng, tấm Khoảnh Khắc lớn phía trước.
const HOME_PRINTS = [['C', 105, 95, 205, -1], ['B', 330, 18, 195, 6], ['F', 300, 218, 272, 4], ['A', 118, 300, 400, -1.5]];
const HOME_DECOR = '<span class="hp-glow"></span><span class="hp-spark s1">✳</span><span class="hp-spark s2">♡</span><span class="hp-spark s3">✦</span>' +
  '<svg class="hp-cam" viewBox="0 0 100 76" fill="none"><path d="M15 22h15l7-10h25l7 10h9a8 8 0 0 1 8 8v29a8 8 0 0 1-8 8H15a8 8 0 0 1-8-8V30a8 8 0 0 1 8-8Z" stroke="currentColor" stroke-width="5"/>' +
  '<circle cx="48" cy="44" r="17" stroke="currentColor" stroke-width="5"/><circle cx="48" cy="44" r="8" fill="#C9A9FF"/><circle cx="74" cy="31" r="3" fill="#E6B4D7"/>' +
  '<path d="M8 9 2 2M23 5l-1-5M84 10l8-7" stroke="#E8B94D" stroke-width="4" stroke-linecap="round"/></svg>';
function renderHomeFan() {
  const box = $('#home-fan');
  if (!box) return;
  const place = (src, x, y, w) => `<img src="${src}" alt="" style="left:${(x / 580 * 100).toFixed(2)}%;top:${(y / 640 * 100).toFixed(2)}%;width:${(w / 580 * 100).toFixed(2)}%">`;
  const copy = FLOW_COPY[state.flowId] || FLOW_COPY.normal;
  const title = $('#home-title');
  if (title) title.innerHTML = copy.home;
  if (state.flowId && state.flowId !== 'normal') {
    // Màn chờ Sinh nhật / Đám cưới / Sự kiện: 1 khung ảnh lớn. Ảnh: C:\YoungBooth-Frames\home\<luồng>.png|.jpg; chưa có → khung trống.
    // Wedding 2: chưa có home\wedding2.* → dùng ảnh màn chờ của Wedding
    const homeIds = state.flowId === 'wedding2' ? ['wedding2', 'wedding'] : [state.flowId];
    const srcs = homeIds.flatMap((h) => ['png', 'jpg'].map((x) => 'file:///C:/YoungBooth-Frames/home/' + h + '.' + x));
    box.innerHTML = isWeddingFlow() ? WD_FRAME_EMPTY
      : `<div class="home-hero-slot"><span class="ph">${esc(copy.ph)}</span><img alt=""></div>`;
    const img = box.querySelector('img');
    let i = 0;
    const next = () => { if (i < srcs.length) img.src = srcs[i++]; else img.remove(); };
    img.addEventListener('error', next);
    let framed = false, flowAtLoad = state.flowId;
    img.addEventListener('load', async () => {
      // Lồng ảnh mẫu vào KHUNG MẶC ĐỊNH của kiểu Khoảnh Khắc của luồng (vd Students: THPT Quỳnh Lưu 4 – 51 năm) — giống bản in thật
      if (!framed && !isWeddingFlow()) {   // Wedding: ảnh để trơn trong khung viền vàng (thiết kế màn chờ cưới)
        framed = true;
        try {
          const m = flowModes().find((x) => x.id === 'A'), fr = m && defaultFrame(m), em = fr && applyFrame(m, fr);
          if (em && em.slots && em.canvas) {
            const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
            c.getContext('2d').drawImage(img, 0, 0);
            const out = await composeTemplate(em, { scale: Math.min(1, 1100 / em.canvas.w), frames: [c], zoom: false });
            if (state.flowId === flowAtLoad) { img.src = out.toDataURL('image/jpeg', 0.9); return; }   // load lần 2 → đặt khung theo tỉ lệ bản in
          }
        } catch (e) { console.warn('[màn chờ] ghép khung mẫu:', e && e.message); }
      }
      if (isWeddingFlow()) { box.querySelector('.home-hero-slot').classList.add('has-img'); return; }   // Wedding: ảnh lấp thẻ đỏ đô (CSS contain)
      // Khung theo đúng tỉ lệ ảnh (ảnh nhóm ngang không bị cắt mất người ở 2 mép), nằm giữa vùng 580×640
      const slot = box.querySelector('.home-hero-slot'), ar = img.naturalWidth / img.naturalHeight || 1;
      const W = 0.94, H = 0.92 * 640 / 580;          // vùng cho phép (theo % bề rộng / bề cao hộp)
      let w = W, h = w / ar * (580 / 640);
      if (h > 0.92) { h = 0.92; w = h * ar * (640 / 580); }
      Object.assign(slot.style, { inset: 'auto', left: ((1 - w) / 2 * 100) + '%', top: ((1 - h) / 2 * 100) + '%', width: (w * 100) + '%', height: (h * 100) + '%' });
      slot.classList.add('has-img');
    });
    next();
    return;
  }
  if (state.flow) {
    // tờ dọc rộng 230 · tờ ngang rộng 400; giữ cả tấm trong vùng 580×640
    const list = (state.flowFan || []).slice(0, 3), spots = [[0, 40], [300, 0], [90, 280]];
    box.innerHTML = list.map((f, i) => {
      const [x, y] = spots[i + 3 - list.length], w = f.ar > 1 ? 230 : 400, h = w * f.ar;
      return place(f.u, Math.min(x, 580 - w), Math.max(0, Math.min(y, 640 - h)), w);
    }).join('');
    return;
  }
  const t = state.modeThumbs || {};
  box.innerHTML = HOME_DECOR + HOME_PRINTS.filter(([id]) => t[id]).map(([id, x, y, w, rot]) =>
    place(t[id], x, y, w).replace('style="', `class="hp-print${id === 'A' ? ' main' : ''}" style="transform:rotate(${rot}deg);`)).join('');
}
// Màn chờ Wedding: "Our Wedding" · tên cô dâu & chú rể (tên admin nhập, tách 2 dòng ở dấu &) · ngày cưới · "Together forever".
const WD_HEART = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20s-7.5-4.6-7.5-10.2A4.2 4.2 0 0 1 12 7.3a4.2 4.2 0 0 1 7.5 2.5C19.5 15.4 12 20 12 20Z"/></svg>';
// Thẻ ảnh màn chờ Wedding (thẻ đỏ đô bên phải). Chưa có ảnh C:\YoungBooth-Frames\home\wedding.png|jpg → chữ "Ảnh cô dâu & chú rể".
const WD_FRAME_EMPTY = '<div class="home-hero-slot wd-frame"><div class="wf-ph">Ảnh cô dâu<br>&amp; chú rể</div><img alt=""></div>';
function renderWeddingHome() {
  const box = $('#home-wed');
  if (!box) return;
  if (!isWeddingFlow()) { box.innerHTML = ''; return; }
  const name = String((state.flow && state.flow.title) || '').trim();
  const parts = name ? name.split(/\s*&\s*/).filter(Boolean) : ['Cô Dâu', 'Chú Rể'];
  const a = parts[0], b = parts.slice(1).join(' & ');
  const dt = (state.flow && state.flow.date) || '';
  const date = dt ? dt.split('-').reverse().join(' . ') : '';
  box.innerHTML = `<div class="wd-script wd-our">Our Wedding${WD_HEART}</div>` +
    `<div class="wd-name">${esc(a)}</div>` +
    (b ? `<div class="wd-name">&amp; ${esc(b)}</div>` : '') +
    (date ? `<div class="wd-date"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4M8 14h.01M12 14h.01M16 14h.01M8 17h.01M12 17h.01"/></svg>${esc(date)}</div>` : '') +
    `<div class="wd-script wd-forever">Together forever${WD_HEART}</div>`;
}
// 3 chip dưới nút bắt đầu; sự kiện miễn phí → 1 chip "Miễn phí · nhận ảnh qua QR".
function renderHomeChips() {
  const box = $('#home-chips');
  if (!box) return;
  const chip = (icon, text) => `<span><svg><use href="#${icon}"/></svg>${esc(text)}</span>`;
  const free = !!eventIdOf() && !(state.flow.payment && state.flow.payment.enabled);   // chỉ hồ sơ sự kiện (ban tổ chức trả)
  if (free) { box.innerHTML = chip('i-qr', 'Miễn phí · nhận ảnh qua QR'); return; }
  if (state.flowId === 'photoid') {
    const c = photoIdCfg();
    box.innerHTML = chip('i-idcard', 'Ảnh thẻ ' + c.genders.map((g) => g.name).join(' · ')) +
      chip('i-frame', c.backgrounds.map((b) => b.name).join(' / ')) + chip('i-print', '4 ảnh 4×6 cm');
    return;
  }
  const n = flowModes().filter((m) => m.kind === 'photo').length;
  if (isWeddingFlow()) { box.innerHTML = chip('i-frame', `${n} kiểu chụp`) + chip('i-print', 'In ảnh') + chip('i-qr', 'QR'); return; }   // Wedding: 1 dòng chữ nhỏ
  box.innerHTML = chip('i-frame', `${n} kiểu chụp`) + chip('i-print', 'In 6×4" tại chỗ') + chip('i-qr', 'Lấy ảnh qua QR');
}
// Dải ưu đãi chạy chữ (góc dưới trái màn chờ, chỉ luồng thường): "Ưu đãi tháng N" + nội dung theo tháng hiện tại
// (CFG.home.promo.byMonth[N]; tháng chưa khai báo → promo.offers). Tự đổi tháng khi qua tháng mới.
let _tickerTimer = null, _tickerMonth = 0;
function buildHomeShowcase() {
  const wrap = $('#home-showcase');
  if (!wrap) return;
  const promo = (CFG.home && CFG.home.promo) || {};
  const month = new Date().getMonth() + 1;
  _tickerMonth = month;
  const items = (promo.enabled === false ? [] : ((promo.byMonth && promo.byMonth[month]) || promo.offers || [])).filter(Boolean);
  if (_tickerTimer) { clearInterval(_tickerTimer); _tickerTimer = null; }
  if (!items.length) { wrap.innerHTML = ''; return; }
  const title = (promo.offersTitle || 'Ưu đãi') + ' tháng ' + month;
  wrap.innerHTML = `<div class="ticker"><svg class="tk-gift" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M20 12v9H4v-9M2 7h20v5H2zM12 21V7M12 7H7.5a2.5 2.5 0 1 1 2.5-2.5C10 6 12 7 12 7Zm0 0h4.5A2.5 2.5 0 1 0 14 4.5C14 6 12 7 12 7Z"/></svg>` +
    `<strong>${esc(title)}</strong><span class="tk-sep"></span><span class="tk-text"></span>` +
    `<span class="dots">${items.map(() => '<i></i>').join('')}</span></div>`;
  const text = wrap.querySelector('.tk-text'), dots = [...wrap.querySelectorAll('.dots i')];
  let n = 0;
  const paint = () => { text.textContent = items[n]; dots.forEach((d, i) => d.classList.toggle('on', i === n)); };
  paint();
  if (items.length > 1) {
    _tickerTimer = setInterval(() => {
      if (new Date().getMonth() + 1 !== _tickerMonth) { buildHomeShowcase(); return; }   // sang tháng mới
      text.classList.add('fade');
      setTimeout(() => { n = (n + 1) % items.length; paint(); text.classList.remove('fade'); }, 350);
    }, 5000);
  }
}
