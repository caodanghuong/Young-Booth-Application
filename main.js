const { app, BrowserWindow, ipcMain, session, shell, globalShortcut, powerSaveBlocker } = require('electron');
const path = require('path');
const fs = require('fs');
const os = require('os');
const { spawn } = require('child_process');
const QRCode = require('qrcode');
const { startServer } = require('./server');
const canon = require('./canon');
const dcc = require('./dcc');
const settingsStore = require('./settings');
const CFG = require('./renderer/config.js');
try { if (CFG.camera && CFG.camera.canon && CFG.camera.canon.dccUrl) dcc.setBase(CFG.camera.canon.dccUrl); } catch (_e) {}

const KIOSK = (CFG && CFG.kiosk) || {};
const GALLERY = (CFG && CFG.gallery) || {};
// Khách có đồng ý đăng ảnh CÔNG KHAI lên gallery không (ảnh hưởng tag Cloudinary).
let SHARE_PUBLIC = GALLERY.publicDefault !== false;

/** Upload a saved capture to the online gallery. Returns a public URL or null. */
async function uploadToGallery(filePath, filename, kind, tagsOverride, folderOverride, extra) {
  if (!GALLERY.enabled) return null;
  const buf = fs.readFileSync(filePath);
  const isGif = kind === 'gif' || filename.toLowerCase().endsWith('.gif');
  const isMp4 = kind === 'video' || filename.toLowerCase().endsWith('.mp4');   // bản MP4 của GIF / Boomerang

  if ((GALLERY.provider || 'cloudinary') === 'cloudinary') {
    const c = GALLERY.cloudinary || {};
    if (!c.cloudName || !c.uploadPreset) return null;
    const dataUri = (isMp4 ? 'data:video/mp4;base64,' : `data:image/${isGif ? 'gif' : 'png'};base64,`) + buf.toString('base64');
    const form = new FormData();
    form.append('file', dataUri);
    form.append('upload_preset', c.uploadPreset);
    const folder = folderOverride || c.folder;
    if (folder) form.append('folder', folder);
    // Gắn tag để trang gallery lọc + liệt kê được qua Cloudinary list API.
    // Tag: nếu truyền tagsOverride thì dùng; không thì theo quyền công khai.
    let tags = tagsOverride;
    if (tags == null) tags = SHARE_PUBLIC ? [(c.tags || 'young-booth')] : [];
    if (tags && tags.length) form.append('tags', tags.join(','));
    // extra = tham số upload thêm (vd public_id, context của album cưới) — preset unsigned cho phép 2 tham số này.
    Object.entries(extra || {}).forEach(([k, v]) => { if (v != null && v !== '') form.append(k, String(v)); });
    const resp = await fetch(`https://api.cloudinary.com/v1_1/${c.cloudName}/${isMp4 ? 'video' : 'image'}/upload`, {
      method: 'POST',
      body: form,
    });
    if (!resp.ok) throw new Error('Cloudinary HTTP ' + resp.status);
    const j = await resp.json();
    const raw = j.secure_url || j.url;
    if (!raw) return null;
    if (isMp4) return raw;   // video: giữ nguyên file đã mã hoá chất lượng cao, không nén lại
    // Serve an optimized URL to cut bandwidth (auto quality + auto format).
    // GIF keeps animation → only q_auto; photos get q_auto,f_auto.
    const tx = isGif ? 'q_auto' : 'q_auto,f_auto';
    return raw.includes('/upload/') ? raw.replace('/upload/', `/upload/${tx}/`) : raw;
  }

  // provider = 'custom'
  if (!GALLERY.uploadUrl) return null;
  const headers = { 'Content-Type': 'application/json' };
  if (GALLERY.apiKey) headers['Authorization'] = 'Bearer ' + GALLERY.apiKey;
  const resp = await fetch(GALLERY.uploadUrl, {
    method: 'POST',
    headers,
    body: JSON.stringify({ filename, kind, dataBase64: buf.toString('base64') }),
  });
  if (!resp.ok) throw new Error('HTTP ' + resp.status);
  let url = null;
  try { const j = await resp.json(); url = j && j.url; } catch (_e) {}
  if (!url && GALLERY.publicBaseUrl) url = GALLERY.publicBaseUrl.replace(/\/$/, '') + '/' + filename;
  return url || null;
}

let mainWindow = null;
let serverInfo = null;   // { port, lanUrl }
let allowQuit = false;   // gate for kiosk close-prevention
let powerBlockerId = null;

// Captures must live in a WRITABLE folder. When packaged, __dirname is inside
// the read-only app.asar, so use the per-user app data folder instead.
const CAPTURES_DIR = app.isPackaged
  ? path.join(app.getPath('userData'), 'captures')
  : path.join(__dirname, 'captures');

const SETTINGS_PATH = app.isPackaged
  ? path.join(app.getPath('userData'), 'booth-settings.json')
  : path.join(__dirname, 'booth-settings.json');
const getSettings = () => settingsStore.read(SETTINGS_PATH);
// Lưu xong → báo giao diện (luồng sự kiện / giá áp dụng ngay, không cần mở lại app).
const saveSettings = (o) => {
  const saved = settingsStore.write(SETTINGS_PATH, o);
  try { if (mainWindow && !mainWindow.isDestroyed()) mainWindow.webContents.send('settings:changed', settingsStore.publicView(saved)); } catch (_e) {}
  return saved;
};
// Hồ sơ sự kiện theo id (renderer chỉ gửi id; thư mục / quyền công khai lấy từ cài đặt, không tin dữ liệu từ giao diện).
const eventById = (id) => (id && (getSettings().events || []).find((e) => e.id === id)) || null;
const safeId = (id) => String(id || '').replace(/[^a-z0-9-]/g, '');
// Ảnh của lượt chụp sự kiện → captures/events/<id>/<id>_<tên file>; luồng thường → captures/<tên file>.
function captureTarget(eventId, filename) {
  const ev = safeId(eventId);
  if (!ev) return { dir: CAPTURES_DIR, name: filename, rel: filename };
  const dir = path.join(CAPTURES_DIR, 'events', ev);
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
  const name = ev + '_' + filename;
  return { dir, name, rel: 'events/' + ev + '/' + name };
}
// Khung sự kiện khai báo NGOÀI app: C:\YoungBooth-Frames\events\<bộ>\frames.json (mảng khung, mỗi khung có id + mode).
// overlay/thumb ghi tên file tương đối → tính từ thư mục bộ đó. Thêm khung kiểu này KHÔNG cần đóng gói lại app.
const FRAMES_ROOT = 'C:\\YoungBooth-Frames';
function externalEventFrames() {
  const out = [];
  const dir = path.join(FRAMES_ROOT, 'events');
  let subs = [];
  try { subs = fs.readdirSync(dir, { withFileTypes: true }).filter((d) => d.isDirectory()); } catch (_e) { return out; }
  const known = new Set((CFG.eventFrames || []).map((f) => f.id));
  for (const d of subs) {
    const fp = path.join(dir, d.name, 'frames.json');
    if (!fs.existsSync(fp)) continue;
    try {
      let arr = JSON.parse(fs.readFileSync(fp, 'utf8'));
      if (!Array.isArray(arr)) arr = (arr && arr.frames) || [];
      const abs = (v) => !v ? v : (/^(file:|[a-zA-Z]:[\\/])/.test(v) ? v : 'file:///C:/YoungBooth-Frames/events/' + d.name + '/' + String(v).replace(/^[\\/]+/, ''));
      for (const f of arr) {
        if (!f || !f.id || !f.mode || known.has(f.id)) continue;
        known.add(f.id);
        out.push(Object.assign({}, f, { overlay: abs(f.overlay), thumb: abs(f.thumb) || abs(f.overlay), source: 'events/' + d.name + '/frames.json' }));
      }
    } catch (e) { console.warn('[frames.json]', fp, e.message); }
  }
  return out;
}
ipcMain.handle('booth:eventFrames', async () => externalEventFrames());

// Khung riêng của từng luồng (YoungBooth_UI_Redesign_Spec.md mục 11.3): C:\YoungBooth-Frames\flows\<luồng>\frames.json
// (birthday, wedding, students). Mỗi phần tử: { id, name, mode: 'A'|'B'|'C'|'F' (hoặc kk/nn/nk/dd), std?, background, ink, overlay, thumb, texts? }.
// Luồng Event dùng hồ sơ sự kiện (webadmin), không đọc ở đây. Khung của Normal giữ ở vị trí cũ.
const FLOW_IDS = ['birthday', 'wedding', 'wedding2', 'students'];   // wedding2 = Wedding 2 (bản cưới riêng, chủ app 28/12/2026)
const KIND_TO_MODE = { kk: 'A', nn: 'B', nk: 'C', dd: 'F' };
function flowFrames() {
  const out = {};
  for (const id of FLOW_IDS) {
    out[id] = [];
    const fp = path.join(FRAMES_ROOT, 'flows', id, 'frames.json');
    if (!fs.existsSync(fp)) continue;
    try {
      let arr = JSON.parse(fs.readFileSync(fp, 'utf8'));
      if (!Array.isArray(arr)) arr = (arr && arr.frames) || [];
      const abs = (v) => !v ? v : (/^(file:|[a-zA-Z]:[\\/])/.test(v) ? v : 'file:///C:/YoungBooth-Frames/flows/' + id + '/' + String(v).replace(/^[\\/]+/, ''));
      const seen = new Set();
      for (const f of arr) {
        const mode = f && (KIND_TO_MODE[f.mode] || f.mode);
        if (!f || !f.id || !mode || seen.has(f.id)) continue;
        seen.add(f.id);
        out[id].push(Object.assign({}, f, { mode, std: f.std || (f.canvas ? undefined : mode), overlay: abs(f.overlay), thumb: abs(f.thumb) || abs(f.overlay), flow: id, source: 'flows/' + id + '/frames.json' }));
      }
    } catch (e) { console.warn('[flows frames.json]', fp, e.message); }
  }
  return out;
}
ipcMain.handle('booth:flowFrames', async () => flowFrames());

// Danh sách mọi khung (thường + sự kiện) cho webadmin.
// Khung của kiểu đã gộp (mode.mergeInto, vd Chia Đôi) được liệt kê dưới kiểu đích (Ngọt Ngào).
function frameCatalog() {
  const out = [];
  const modeOf = (id) => (CFG.modes || []).find((m) => m.id === id) || {};
  const dupName = (f, mode) => { const t = modeOf(modeOf(mode).mergeInto); return Array.isArray(t.frames) && t.frames.some((x) => x.name === f.name); };
  const add = (f, mode, lib) => out.push({
    id: f.id, mode: modeOf(mode).mergeInto || mode, name: dupName(f, mode) ? f.name + ' · Cắt đôi' : f.name,
    lib: lib === 'default' && modeOf(mode).mergeInto ? 'normal' : lib, hidden: !!f.hidden, holiday: f.holiday || '',
    photos: Number(f.photos) || modeOf(mode).select || 1,
    thumb: f.thumb || f.overlay || '',
    texts: (f.texts || []).map((t) => ({ id: t.id, label: t.label || t.id, value: t.value || '' })),
  });
  for (const m of (CFG.modes || [])) {
    if (m.kind !== 'photo') continue;
    (Array.isArray(m.frames) ? m.frames : []).forEach((f, i) =>
      add(i === 0 ? Object.assign({ thumb: m.thumb || m.overlay, texts: m.texts }, f) : f, m.id, i === 0 ? 'default' : 'normal'));
  }
  for (const f of (CFG.eventFrames || []).concat(externalEventFrames())) add(f, f.mode, 'event');
  return out;
}

function priceForMode(pay, modeId) {
  if (pay.priceMode === 'perMode') {
    const v = pay.perMode && pay.perMode[modeId];
    return (v != null) ? v : pay.fixedPrice;
  }
  return pay.fixedPrice;
}

function buildVietQr(bank, amount, code) {
  if (!bank || !bank.bankCode || !bank.accountNumber) return null;
  const base = `https://img.vietqr.io/image/${encodeURIComponent(bank.bankCode)}-${encodeURIComponent(bank.accountNumber)}-compact2.png`;
  const q = `?amount=${amount}&addInfo=${encodeURIComponent(code)}&accountName=${encodeURIComponent(bank.accountName || '')}`;
  return base + q;
}

// Poll SePay for an incoming transfer matching the amount + order code.
async function sepayPaid(sepay, amount, code) {
  if (!sepay || !sepay.apiToken) return false;
  try {
    const resp = await fetch('https://my.sepay.vn/userapi/transactions/list?limit=20', {
      headers: { Authorization: 'Bearer ' + sepay.apiToken },
    });
    if (!resp.ok) return false;
    const j = await resp.json();
    const txs = j.transactions || j.data || [];
    return txs.some((t) => {
      const amt = Number(t.amount_in || t.amountIn || t.amount || 0);
      const content = String(t.transaction_content || t.content || t.description || '').toUpperCase();
      return amt >= amount && content.includes(String(code).toUpperCase());
    });
  } catch { return false; }
}

// ---- helpers -------------------------------------------------------------

function getLanIp() {
  const ifaces = os.networkInterfaces();
  // Prefer a private IPv4 (192.168.x / 10.x / 172.16-31.x)
  const candidates = [];
  for (const name of Object.keys(ifaces)) {
    for (const net of ifaces[name] || []) {
      if (net.family === 'IPv4' && !net.internal) {
        candidates.push(net.address);
      }
    }
  }
  const priv = candidates.find((a) =>
    a.startsWith('192.168.') || a.startsWith('10.') || /^172\.(1[6-9]|2\d|3[01])\./.test(a)
  );
  return priv || candidates[0] || '127.0.0.1';
}

function ensureCapturesDir() {
  if (!fs.existsSync(CAPTURES_DIR)) {
    fs.mkdirSync(CAPTURES_DIR, { recursive: true });
  }
}

// ---- window --------------------------------------------------------------

function createWindow() {
  const kioskOn = !!KIOSK.enabled;

  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 900,
    minHeight: 640,
    icon: path.join(__dirname, 'build', 'icon.ico'),
    backgroundColor: '#0b0b12',
    autoHideMenuBar: true,
    kiosk: kioskOn,          // full screen, hides taskbar
    fullscreen: kioskOn,
    frame: !kioskOn,         // frameless in kiosk (no title bar / close button)
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  mainWindow.setMenuBarVisibility(false);
  mainWindow.loadFile(path.join(__dirname, 'renderer', 'index.html'));

  // Nhật ký lỗi giao diện (userData/app-log.txt): lỗi JS / console.error của màn hình khách → dò lỗi khó tái hiện
  // (vd màn Trang trí trống). Giữ tối đa ~1 MB (quá thì cắt nửa cũ).
  const appLog = (line) => {
    try {
      const lf = path.join(app.getPath('userData'), 'app-log.txt');
      if (fs.existsSync(lf) && fs.statSync(lf).size > 1024 * 1024) fs.writeFileSync(lf, fs.readFileSync(lf, 'utf8').slice(-512 * 1024));
      fs.appendFileSync(lf, new Date().toISOString() + ' ' + line + '\r\n');
    } catch (_e) {}
  };
  mainWindow.webContents.on('console-message', (_e, level, message, line, sourceId) => {
    // bỏ thông báo khởi động của bộ dò mặt (MediaPipe/TensorFlow in "INFO: ..." ra kênh lỗi) — không phải lỗi
    if (level >= 3 && !/^(INFO|I\d{4}|W\d{4}):?\s|TensorFlow Lite/.test(String(message))) appLog('[loi] ' + message + ' @' + String(sourceId || '').split('/').pop() + ':' + line);
  });
  mainWindow.webContents.on('render-process-gone', (_e, d) => appLog('[renderer] ' + (d && d.reason)));

  // In kiosk mode, block every close attempt (Alt+F4, etc.) unless staff
  // triggered the secret exit shortcut.
  mainWindow.on('close', (e) => {
    if (kioskOn && !allowQuit) e.preventDefault();
  });

  // Uncomment for debugging:
  // mainWindow.webContents.openDevTools({ mode: 'detach' });
}

// ---- app lifecycle -------------------------------------------------------

// Tìm CameraControl.exe (digiCamControl) ở các vị trí cài phổ biến.
function findDccExe() {
  const CAM = (CFG.camera && CFG.camera.canon) || {};
  const LAD = process.env.LOCALAPPDATA || '';
  const PF = process.env['ProgramFiles'] || 'C:\\Program Files';
  const PF86 = process.env['ProgramFiles(x86)'] || 'C:\\Program Files (x86)';
  const candidates = [
    CAM.dccExe,
    path.join(PF86, 'digiCamControl', 'CameraControl.exe'),
    path.join(PF, 'digiCamControl', 'CameraControl.exe'),
    LAD && path.join(LAD, 'Programs', 'digiCamControl', 'CameraControl.exe'),
    'D:\\Young Booth\\CameraControl.exe',
    'D:\\digiCamControl\\CameraControl.exe',
    'C:\\digiCamControl\\CameraControl.exe',
  ].filter(Boolean);
  for (const p of candidates) {
    try { if (fs.existsSync(p)) return p; } catch (_e) {}
  }
  return null;
}

// Đảm bảo digiCamControl đang chạy (cầu nối tới máy ảnh Canon). Tự mở nếu chưa chạy.
async function ensureDccRunning() {
  const CAM = (CFG.camera && CFG.camera.canon) || {};
  if (!(CFG.camera && CFG.camera.source === 'canon' && CAM.provider === 'dcc')) return;
  if (CAM.dccAutoLaunch === false) return;
  try { if (await dcc.available()) return; } catch (_e) {}

  const exe = findDccExe();
  if (!exe) {
    console.warn('[dcc] Không tìm thấy CameraControl.exe để tự mở (hãy cài digiCamControl).');
    return;
  }
  try {
    console.log('[dcc] Đang mở digiCamControl:', exe);
    const child = spawn(exe, [], { detached: true, stdio: 'ignore', cwd: path.dirname(exe) });
    child.unref();
  } catch (e) {
    console.warn('[dcc] Không mở được digiCamControl:', e.message);
    return;
  }
  // Chờ webserver digiCamControl lên (tối đa ~25s).
  const deadline = Date.now() + 25000;
  while (Date.now() < deadline) {
    await new Promise((r) => setTimeout(r, 1500));
    try { if (await dcc.available()) { console.log('[dcc] digiCamControl sẵn sàng.'); return; } } catch (_e) {}
  }
  console.warn('[dcc] digiCamControl chưa phản hồi sau khi mở (kiểm tra Webserver đã bật + máy ảnh đã cắm).');
}

app.whenReady().then(async () => {
  ensureCapturesDir();

  // Tự mở digiCamControl (cầu nối Canon) nếu cấu hình dùng Canon qua dcc.
  ensureDccRunning().catch(() => {});

  // Auto-approve camera / microphone permission requests for the booth.
  session.defaultSession.setPermissionRequestHandler((wc, permission, callback) => {
    if (permission === 'media') return callback(true);
    return callback(false);
  });

  const lanIp = getLanIp();
  serverInfo = await startServer(lanIp, CAPTURES_DIR, 3737, {
    read: getSettings,
    save: saveSettings,
    publicView: settingsStore.publicView,
    merge: settingsStore.deepMerge,
    eventTemplate: settingsStore.EVENT_TEMPLATE,
    frames: frameCatalog,
    modes: () => (CFG.modes || []).map((m) => ({ id: m.id, name: m.name, kind: m.kind, mergeInto: m.mergeInto || '' })),
    framesDir: 'C:\\YoungBooth-Frames',
  });

  // Auto-start on Windows login (registers the installed executable).
  // Chỉ áp dụng cho bản đã ĐÓNG GÓI (cài qua installer) — bản dev (electron .) bỏ qua
  // để không đăng ký nhầm electron.exe vào khởi động cùng Windows.
  try {
    if (app.isPackaged) {
      app.setLoginItemSettings({
        openAtLogin: !!KIOSK.autoStart,
        path: process.execPath,
        args: [],
      });
    }
  } catch (_e) {}

  createWindow();

  if (KIOSK.enabled) {
    // Keep the display awake during an event.
    if (KIOSK.preventSleep !== false) {
      try { powerBlockerId = powerSaveBlocker.start('prevent-display-sleep'); } catch (_e) {}
    }
    // Secret staff exit shortcut.
    const combo = KIOSK.exitShortcut || 'CommandOrControl+Shift+Q';
    try {
      globalShortcut.register(combo, () => { allowQuit = true; app.quit(); });
    } catch (_e) {}
  }

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('will-quit', () => {
  try { globalShortcut.unregisterAll(); } catch (_e) {}
  try { if (powerBlockerId !== null && powerSaveBlocker.isStarted(powerBlockerId)) powerSaveBlocker.stop(powerBlockerId); } catch (_e) {}
});

app.on('before-quit', () => {
  allowQuit = true;
  try { canon.shutdown(); } catch (_e) {}
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

// ---- IPC handlers --------------------------------------------------------

/**
 * Save a data URL (PNG or GIF) into the captures folder, and return a
 * shareable LAN URL + a QR code (data URL) pointing to a download page.
 */
ipcMain.handle('booth:save', async (_evt, { dataUrl, kind }) => {
  ensureCapturesDir();
  const isGif = /^data:image\/gif/.test(dataUrl) || kind === 'gif';
  const ext = isGif ? 'gif' : 'png';
  const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  const filename = `${id}.${ext}`;
  const filePath = path.join(CAPTURES_DIR, filename);

  const base64 = dataUrl.replace(/^data:[^;]+;base64,/, '');
  fs.writeFileSync(filePath, Buffer.from(base64, 'base64'));

  let fileUrl = `${serverInfo.lanUrl}/captures/${filename}`;
  let pageUrl = `${serverInfo.lanUrl}/p/${filename}`;
  let cloud = false;

  // Prefer a cloud/public URL so the QR works off the local network.
  try {
    const publicUrl = await uploadToGallery(filePath, filename, isGif ? 'gif' : 'photo');
    if (publicUrl) { fileUrl = publicUrl; pageUrl = publicUrl; cloud = true; }
  } catch (e) {
    console.warn('[gallery] upload failed, falling back to LAN:', e.message);
  }

  const qrDataUrl = await QRCode.toDataURL(pageUrl, {
    margin: 1,
    width: 420,
    color: { dark: '#111827', light: '#ffffff' },
  });

  return { id, filename, fileUrl, pageUrl, qrDataUrl, cloud };
});

// Khách chọn công khai / riêng tư ở màn kết quả.
ipcMain.handle('booth:setPublic', async (_evt, { v }) => { SHARE_PUBLIC = !!v; return { ok: true, public: SHARE_PUBLIC }; });

// Tạo QR dataURL (để vẽ lên ảnh in).
ipcMain.handle('booth:makeQR', async (_evt, { text }) => {
  try {
    const dataUrl = await QRCode.toDataURL(String(text), { margin: 1, width: 420, color: { dark: '#1a1a2e', light: '#ffffff' } });
    return { ok: true, dataUrl };
  } catch (e) { return { ok: false, reason: e.message }; }
});

// Đẩy trọn 1 LƯỢT chụp (ảnh + GIF + Boomerang) lên Cloudinary, gắn tag theo mã lượt
// (sess-<id>) để trang gallery #/s/<id> đọc lại được. Ảnh công khai thêm tag gallery.
ipcMain.handle('booth:pushSession', async (_evt, { sessionId, files, isPublic, eventId }) => {
  try {
    if (!GALLERY.enabled) return { ok: false, reason: 'gallery disabled' };
    ensureCapturesDir();
    const ev = eventById(eventId);
    if (ev && !(ev.gallery && ev.gallery.public)) isPublic = false;   // sự kiện riêng tư → không lên gallery chung
    const sTag = 'sess-' + sessionId;
    const pubTag = (GALLERY.cloudinary && GALLERY.cloudinary.tags) || 'young-booth';
    let uploaded = 0;
    for (const f of (files || [])) {
      const isGif = /^data:image\/gif/.test(f.dataUrl);
      const isMp4 = /^data:video\/mp4/.test(f.dataUrl);   // bản MP4 của GIF / Boomerang (gửi sau, cùng tag lượt chụp)
      const ext = isMp4 ? 'mp4' : isGif ? 'gif' : 'png';
      const tgt = captureTarget(ev && ev.id, `${sessionId}-${f.role}.${ext}`);
      const fp = path.join(tgt.dir, tgt.name);
      fs.writeFileSync(fp, Buffer.from(f.dataUrl.replace(/^data:[^;]+;base64,/, ''), 'base64'));
      const tags = [sTag];
      if (ev) tags.push('event:' + ev.id);
      if (f.role === 'photo' && isPublic) tags.push(pubTag); // chỉ ảnh mới lên gallery chung
      try { if (await uploadToGallery(fp, tgt.name, isMp4 ? 'video' : isGif ? 'gif' : 'photo', tags, ev && ev.gallery && ev.gallery.folder)) uploaded++; }
      catch (e) { console.warn('[session] upload fail', f.role, e.message); }
    }
    // ok = ít nhất 1 file lên cloud (để renderer biết QR cloud có dùng được không).
    return { ok: uploaded > 0, uploaded, total: (files || []).length };
  } catch (e) { return { ok: false, reason: e.message }; }
});

// Đẩy ảnh (vd khi bấm IN) lên gallery cloud. Chạy ngầm, không chặn in.
ipcMain.handle('booth:galleryPush', async (_evt, { dataUrl, kind }) => {
  try {
    if (!GALLERY.enabled) return { ok: false, reason: 'gallery disabled' };
    const isGif = kind === 'gif';
    ensureCapturesDir();
    const id = Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
    const filename = `${id}.${isGif ? 'gif' : 'png'}`;
    const filePath = path.join(CAPTURES_DIR, filename);
    const b64 = String(dataUrl).replace(/^data:[^;]+;base64,/, '');
    fs.writeFileSync(filePath, Buffer.from(b64, 'base64'));
    const url = await uploadToGallery(filePath, filename, isGif ? 'gif' : 'photo');
    return { ok: !!url, url: url || null };
  } catch (e) { return { ok: false, reason: e.message }; }
});

// ================= ĐẾM LƯỢT IN + ALBUM TRÊN GALLERY (mọi luồng trừ Normal) =================
// Admin bấm "Bắt đầu" trong Cài đặt → Luồng chụp → từ đó MỖI LẦN IN ở luồng đang chạy được đếm (lần in, số tờ),
// và — trừ PhotoID — ảnh đã in được đẩy lên Cloudinary vào thư mục riêng (<tên> + <ngày>). "End" → ngừng.
// Mỗi luồng giữ album riêng (flowAlbums[luồng]); chỉ 1 luồng chạy tại một thời điểm.
// Trang Gallery đọc ảnh theo tag: ALB_TAG (mọi album) / tag của luồng (vd yb-wedding) + mã album (ảnh của 1 album).
// Thư mục Cloudinary nằm NGOÀI "young-booth/" để script dọn ảnh 3 ngày (cleanup-cloudinary.js) không xoá album.
// Trạng thái lưu trong booth-settings.json (flowAlbums, albumPending) → tắt mở app giữa buổi vẫn giữ số đếm.
// PhotoID chỉ đếm: ảnh thẻ là ảnh cá nhân, không đưa lên Gallery.
const ALB_TAG = 'yb-album';
const ALB_FLOWS = {
  wedding:  { prefix: 'wd', fallback: 'dam-cuoi', upload: true },
  wedding2: { prefix: 'wd', fallback: 'dam-cuoi', upload: true },   // Wedding 2: cùng kiểu album cưới (mã wd-…)
  birthday: { prefix: 'bd', fallback: 'sinh-nhat', upload: true },
  students: { prefix: 'st', fallback: 'hoc-tro', upload: true },
  event:    { prefix: 'ev', fallback: 'su-kien', upload: true },
  photoid:  { prefix: 'id', fallback: 'anh-the', upload: false },
};
const albTag = (flow) => 'yb-' + flow;                  // yb-wedding giữ nguyên như bản trước
const albFolder = (flow) => 'young-booth-' + flow;      // young-booth-wedding/<mã> …
const ALB_DIR = (flow) => path.join(CAPTURES_DIR, flow);   // captures/wedding/<mã>/ …
const todayIso = () => { const d = new Date(), p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };
// wedding, "Lan & Nam", 2026-12-20 → "wd-lan-nam-20261220" (bỏ dấu tiếng Việt, đ → d).
function albumKey(flow, title, date) {
  const f = ALB_FLOWS[flow];
  const slug = String(title || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd')
    .toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40) || f.fallback;
  return `${f.prefix}-${slug}-${date.replace(/-/g, '')}`;
}
const albCtx = (v) => String(v || '').replace(/([|=\\])/g, '\\$1');   // context Cloudinary: thoát | = \
// Bản trước chỉ có luồng Wedding (weddingAlbum / weddingPending) → chuyển sang flowAlbums.wedding / albumPending.
function albNorm(s) {
  s.flowAlbums = (s.flowAlbums && typeof s.flowAlbums === 'object') ? s.flowAlbums : {};
  if (s.weddingAlbum) { if (!s.flowAlbums.wedding) s.flowAlbums.wedding = s.weddingAlbum; delete s.weddingAlbum; }
  s.albumPending = Array.isArray(s.albumPending) ? s.albumPending : [];
  if (Array.isArray(s.weddingPending)) {
    s.albumPending = s.albumPending.concat(s.weddingPending.map((x) => Object.assign({ flow: 'wedding' }, x)));
    delete s.weddingPending;
  }
  return s;
}
const albSettings = () => albNorm(getSettings());
function albPublic(s, flow) {
  albNorm(s);
  const a = s.flowAlbums[flow];
  const base = ((CFG.galleryQR && CFG.galleryQR.galleryBase) || '').replace(/#.*$/, '');
  const pending = s.albumPending.filter((x) => (x.flow || 'wedding') === flow).length;
  const upload = !!(ALB_FLOWS[flow] && ALB_FLOWS[flow].upload);
  return a && a.key ? Object.assign({}, a, { flow, upload, pending, url: upload && base ? base + '#/w/' + a.key : '' })
    : { active: false, flow, upload, pending };
}
// Đẩy 1 ảnh đã lưu trên máy vào album. Trả về true nếu lên được cloud.
async function albUpload(item) {
  const flow = item.flow || 'wedding';
  const fp = path.join(ALB_DIR(flow), item.key, item.file);
  if (!fs.existsSync(fp)) return true;   // file đã mất → bỏ khỏi hàng chờ
  const pid = item.file.replace(/\.[a-z0-9]+$/i, '');
  const url = await uploadToGallery(fp, item.file, 'photo', [ALB_TAG, albTag(flow), item.key], `${albFolder(flow)}/${item.key}`,
    { public_id: pid, context: `alb=${albCtx(item.title)}|date=${albCtx(item.date)}|key=${item.key}|flow=${flow}` });
  return !!url;
}
// Ghi cài đặt KHÔNG báo giao diện (đếm in xảy ra liên tục, không cần dựng lại màn hình).
const albWrite = (fn) => { const s = albSettings(); fn(s); return settingsStore.write(SETTINGS_PATH, s); };
let _albFlushing = false;
// Đẩy lại các ảnh chờ (mất mạng lúc in). Chạy ngầm, 1 luồng tại một thời điểm.
async function albFlush() {
  if (_albFlushing || !GALLERY.enabled) return;
  _albFlushing = true;
  try {
    for (const item of albSettings().albumPending.slice()) {
      let ok = false;
      try { ok = await albUpload(item); } catch (e) { console.warn('[album] upload lỗi:', e.message); }
      if (!ok) break;   // vẫn mất mạng → để lần sau
      albWrite((s) => {
        s.albumPending = s.albumPending.filter((x) => x.file !== item.file);
        const a = s.flowAlbums[item.flow || 'wedding'];
        if (a && a.key === item.key) a.uploaded = (a.uploaded || 0) + 1;
      });
    }
  } finally { _albFlushing = false; }
}
setInterval(() => { if (albSettings().albumPending.length) albFlush(); }, 60000);

// flow = luồng (wedding, birthday, students, event, photoid)
// action: 'get' | 'start' (title = tên album: cô dâu & chú rể / tên bé / lớp / tên sự kiện; date = 'YYYY-MM-DD' hoặc trống = hôm nay) | 'end'
ipcMain.handle('booth:flowAlbum', async (_evt, { flow, action, title, date } = {}) => {
  if (!ALB_FLOWS[flow]) return { ok: false, reason: 'Luồng này không đếm lượt in.' };
  if (action === 'start') {
    const t = String(title || '').replace(/\s+/g, ' ').trim().slice(0, 40);
    if (!t) return { ok: false, reason: 'Chưa nhập tên cho album.' };
    const d = /^\d{4}-\d{2}-\d{2}$/.test(String(date || '')) ? String(date) : todayIso();
    const key = albumKey(flow, t, d);
    const s = albSettings();
    // Cùng tên + cùng ngày (vd lỡ bấm End) → mở lại đúng thư mục cũ, cộng tiếp số đếm.
    const old = s.flowAlbums[flow], keep = old && old.key === key ? old : {};
    s.flowAlbums[flow] = { key, title: t, date: d, active: true, startedAt: keep.startedAt || new Date().toISOString(), endedAt: '',
      prints: keep.prints || 0, sheets: keep.sheets || 0, uploaded: keep.uploaded || 0 };
    return { ok: true, album: albPublic(saveSettings(s), flow) };
  }
  if (action === 'end') {
    const s = albSettings(), a = s.flowAlbums[flow];
    if (a && a.active) { a.active = false; a.endedAt = new Date().toISOString(); }
    const saved = saveSettings(s);
    albFlush();   // ảnh in trước khi End mà còn chờ mạng vẫn được đẩy nốt
    return { ok: true, album: albPublic(saved, flow) };
  }
  const s = albSettings();
  if (s.albumPending.length) albFlush();
  return { ok: true, album: albPublic(s, flow) };
});

// Gọi sau MỖI lần in thành công ở luồng khác Normal. Album của luồng chưa bắt đầu / đã End → bỏ qua.
// dataUrl = ảnh đã in (chỉ gửi 1 lần cho mỗi tấm; in lại cùng tấm → dataUrl trống, chỉ đếm). PhotoID: chỉ đếm.
ipcMain.handle('booth:flowPrint', async (_evt, { flow, dataUrl, copies } = {}) => {
  const cfg = ALB_FLOWS[flow];
  const cur = cfg && albSettings().flowAlbums[flow];
  if (!cur || !cur.active) return { ok: false, reason: 'inactive' };
  const n = Math.max(1, Math.min(20, Number(copies) || 1));
  let item = null;
  if (cfg.upload && dataUrl && /^data:image\/(png|jpeg)/.test(dataUrl)) {
    const dir = path.join(ALB_DIR(flow), cur.key);
    if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
    const ext = /^data:image\/jpeg/.test(dataUrl) ? 'jpg' : 'png';
    const file = `${cur.key}__${Date.now()}-${Math.random().toString(36).slice(2, 6)}.${ext}`;
    fs.writeFileSync(path.join(dir, file), Buffer.from(dataUrl.replace(/^data:[^;]+;base64,/, ''), 'base64'));
    item = { flow, key: cur.key, title: cur.title, date: cur.date, file };
  }
  const saved = albWrite((s) => {
    const a = s.flowAlbums[flow];
    a.prints = (a.prints || 0) + 1;
    a.sheets = (a.sheets || 0) + n;
    if (item) s.albumPending = s.albumPending.concat(item);
  });
  if (item) albFlush();
  return { ok: true, album: albPublic(saved, flow) };
});

/**
 * Save a whole session (photo + gif + boomerang) under one id, and return a
 * QR pointing to a session page that lists all of them for download.
 */
ipcMain.handle('booth:saveSession', async (_evt, { files, eventId, sid: addTo }) => {
  ensureCapturesDir();
  const ev = eventById(eventId);
  // addTo = mã lượt đã có → thêm file vào cùng trang (bản MP4 của GIF / Boomerang làm xong sau).
  const sid = /^\d+-[a-z0-9]+$/.test(String(addTo || '')) ? String(addTo) : `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  const saved = [];
  let cloudAny = false;
  for (const f of (files || [])) {
    const isGif = /^data:image\/gif/.test(f.dataUrl);
    const isVideo = /^data:video\//.test(f.dataUrl);
    const ext = /^data:video\/mp4/.test(f.dataUrl) ? 'mp4' : isVideo ? 'webm' : isGif ? 'gif' : 'png';
    const tgt = captureTarget(ev && ev.id, `${sid}-${f.role}.${ext}`);
    const filename = tgt.name;
    const filePath = path.join(tgt.dir, filename);
    fs.writeFileSync(filePath, Buffer.from(f.dataUrl.replace(/^data:[^;]+;base64,/, ''), 'base64'));
    let url = `${serverInfo.lanUrl}/captures/${tgt.rel}`;
    if (!isVideo) { // video: chỉ tải qua LAN (Cloudinary preset dành cho ảnh)
      try {
        const evTags = ev ? ['event:' + ev.id] : undefined;
        const cloud = await uploadToGallery(filePath, filename, isGif ? 'gif' : 'photo', evTags, ev && ev.gallery && ev.gallery.folder);
        if (cloud) { url = cloud; cloudAny = true; }
      } catch (e) { console.warn('[gallery] session upload failed:', e.message); }
    }
    saved.push({ role: f.role, filename, url });
  }
  const pageUrl = `${serverInfo.lanUrl}/s/${sid}`;
  const qrDataUrl = await QRCode.toDataURL(pageUrl, { margin: 1, width: 420, color: { dark: '#111827', light: '#ffffff' } });
  return { sid, pageUrl, qrDataUrl, files: saved, cloud: cloudAny };
});

/** List installed printers so the UI can offer a picker. */
ipcMain.handle('booth:listPrinters', async () => {
  try {
    if (mainWindow && !mainWindow.isDestroyed()) {
      return await mainWindow.webContents.getPrintersAsync();
    }
  } catch (_e) {}
  return [];
});

/**
 * Hỏi driver: trang mặc định của máy in này DỌC hay NGANG (đọc qua System.Drawing).
 * DNP DS-RX1: hàng in thường = PR (4x6) dọc; hàng in bật 2inch cut = (6x4) ngang.
 * Kết quả lưu đệm 60s/máy in để không gọi PowerShell mỗi lần in.
 */
const _pageShapeCache = {};
ipcMain.handle('booth:pageShape', async (_evt, { printerName }) => {
  const key = printerName || '';
  const hit = _pageShapeCache[key];
  if (hit && Date.now() - hit.at < 60000) return hit.res;
  const { execFile } = require('child_process');
  const safe = key.replace(/'/g, "''");
  const ps = 'Add-Type -AssemblyName System.Drawing; $s = New-Object Drawing.Printing.PrinterSettings; ' +
    (safe ? `$s.PrinterName = '${safe}'; ` : '') +
    'if (-not $s.IsValid) { exit 2 }; $p = $s.DefaultPageSettings; $b = $p.Bounds; $r = $p.PrinterResolution; ' +
    'Write-Output ("{0} {1} {2} {3}" -f $b.Width, $b.Height, $r.X, $r.Y)';
  const res = await new Promise((resolve) => {
    execFile('powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command', ps],
      { timeout: 10000, windowsHide: true }, (err, stdout) => {
        const m = /(\d+)\s+(\d+)(?:\s+(-?\d+)\s+(-?\d+))?/.exec(String(stdout || ''));
        if (err || !m) return resolve({ ok: false, reason: err ? err.message : 'no-output' });
        const w = +m[1], h = +m[2];
        // độ phân giải driver (điểm/inch); giá trị âm = mức chất lượng (Draft/High…), không phải dpi → bỏ
        const dx = +m[3] > 0 ? +m[3] : 0, dy = +m[4] > 0 ? +m[4] : 0;
        resolve({ ok: true, width: w, height: h, landscape: w > h, dpiX: dx, dpiY: dy });
      });
  });
  if (res.ok) _pageShapeCache[key] = { at: Date.now(), res };
  return res;
});

/** Print a data URL by rendering it full-page in a hidden window. */
// In bằng Windows (System.Drawing / GDI) — dùng cho in thẳng tự động. Hỏi driver kích thước TỜ THẬT (đã theo chiều
// của hàng in), xoay ảnh nếu khác chiều, vẽ PHỦ KÍN tờ (giữ tỉ lệ, cắt phần thừa rất nhỏ nếu tỉ lệ lệch).
// Không qua Chromium: Chromium dựng trang cho máy DNP sai chiều → ảnh chỉ in được ~2/3 tờ (in thật 13/10/2026).
// ---- Cắt 2 inch tự động (chủ app 31/12/2026: chụp TrueLove thì tờ in được cắt thành 2 dải 2×6) ----
// Bật mục "cut" của driver máy in CHO RIÊNG lệnh in đó (PrintTicket → DEVMODE), không đổi mặc định của máy in →
// các kiểu khác vẫn in nguyên tờ. Driver không có mục cắt → in bình thường, nhật ký in ghi "cat=khong co muc cat".
const YB_CUT_CS = String.raw`using System;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Xml;
using System.Printing;
using System.Printing.Interop;
using System.Runtime.InteropServices;

// YoungBooth: bật "cắt 2 inch" của driver máy in CHO RIÊNG 1 lệnh in (không đổi cài đặt mặc định của máy in).
// Đọc PrintCapabilities của driver → tìm mục có tên chứa "cut" → chọn lựa chọn kiểu 2inch / Enable / On
// → ghi vào PrintTicket → đổi ra DEVMODE để System.Drawing in với DEVMODE đó.
public static class YbCut {
  const string PSF = "http://schemas.microsoft.com/windows/2003/08/printing/printschemaframework";
  const string PSK = "http://schemas.microsoft.com/windows/2003/08/printing/printschemakeywords";
  [DllImport("kernel32.dll")] static extern IntPtr GlobalLock(IntPtr h);
  [DllImport("kernel32.dll")] static extern bool GlobalUnlock(IntPtr h);
  [DllImport("kernel32.dll")] static extern UIntPtr GlobalSize(IntPtr h);
  [DllImport("kernel32.dll")] static extern IntPtr GlobalAlloc(uint flags, UIntPtr bytes);
  [DllImport("kernel32.dll")] static extern IntPtr GlobalFree(IntPtr h);

  public static byte[] Read(IntPtr h) {
    int n = (int)GlobalSize(h).ToUInt64();
    IntPtr p = GlobalLock(h);
    try { byte[] b = new byte[n]; Marshal.Copy(p, b, 0, n); return b; } finally { GlobalUnlock(h); }
  }
  public static IntPtr Alloc(byte[] b) {
    IntPtr h = GlobalAlloc(0x0042, (UIntPtr)(uint)b.Length);   // GHND
    IntPtr p = GlobalLock(h);
    try { Marshal.Copy(b, 0, p, b.Length); } finally { GlobalUnlock(h); }
    return h;
  }
  public static void Free(IntPtr h) { if (h != IntPtr.Zero) GlobalFree(h); }

  // hàng in theo tên (máy in mạng \\server\ten cũng được)
  static PrintQueue Queue(string printer) {
    if (printer.StartsWith(@"\\")) { int i = printer.IndexOf('\\', 2); return new PrintServer(printer.Substring(0, i)).GetPrintQueue(printer.Substring(i + 1)); }
    return new LocalPrintServer().GetPrintQueue(printer);
  }
  static string Disp(XmlElement el, XmlNamespaceManager ns) {
    foreach (XmlElement p in el.SelectNodes("psf:Property", ns)) {
      string n = p.GetAttribute("name");
      if (n.EndsWith(":DisplayName")) { XmlNode v = p.SelectSingleNode("psf:Value", ns); return v == null ? "" : v.InnerText; }
    }
    return "";
  }
  static string Uri(XmlElement ctx, string qname) {
    int i = qname.IndexOf(':');
    return i < 0 ? "" : (ctx.GetNamespaceOfPrefix(qname.Substring(0, i)) ?? "");
  }
  static string Local(string qname) { int i = qname.IndexOf(':'); return i < 0 ? qname : qname.Substring(i + 1); }
  // khối riêng của driver DNP: OEM_DMEXTRAHEADER { dwSize=124, dwSignature='MSFT' } trong phần đuôi DEVMODE.
  // Hộp thoại driver khi chọn "2inch cut = Enable" ghi DWORD +112 = 7 và DWORD +120 = 1.
  static bool DnpCut(byte[] dm) {
    if (dm == null || dm.Length < 72) return false;
    int ds = BitConverter.ToUInt16(dm, 68), dx = BitConverter.ToUInt16(dm, 70), hit = -1;
    for (int i = ds; i + 124 <= Math.Min(dm.Length, ds + dx); i += 4)
      if (BitConverter.ToUInt32(dm, i) == 124 && dm[i + 4] == (byte)'T' && dm[i + 5] == (byte)'F' && dm[i + 6] == (byte)'S' && dm[i + 7] == (byte)'M') hit = i;
    if (hit < 0) return false;
    Array.Copy(BitConverter.GetBytes(7), 0, dm, hit + 112, 4);
    Array.Copy(BitConverter.GetBytes(1), 0, dm, hit + 120, 4);
    return true;
  }
  static int Score(string featText, string optText, string optPat) {
    const RegexOptions I = RegexOptions.IgnoreCase;
    if (optPat != null && optPat.Length > 0) return Regex.IsMatch(optText, optPat, I) ? 9 : -1;
    if (Regex.IsMatch(optText, @"disable|\boff\b|none|\bno\b|kh[oô]ng|normal", I)) return -1;
    int s = 0;
    if (Regex.IsMatch(optText, @"2\s*-?\s*(inch|in\b|"")|2inch|50\s*mm|51\s*mm", I)) s = 4;
    else if (Regex.IsMatch(optText, @"enable|\bon\b|\byes\b|\bcut", I)) s = 3;
    if (s > 0 && Regex.IsMatch(featText, @"2\s*-?\s*(inch|in\b|"")|2inch", I)) s += 2;
    return s;
  }

  // Liệt kê mọi mục cài đặt driver (để chẩn đoán): "ns:Feature [Tên hiển thị] = lựa chọn hiện tại · các lựa chọn: ..."
  public static string List(string printer) {
    var sb = new StringBuilder();
    using (var conv = new PrintTicketConverter(printer, PrintTicketConverter.MaxPrintSchemaVersion)) {
      var q = Queue(printer);
      PrintTicket pt = q.UserPrintTicket ?? q.DefaultPrintTicket;
      var cx = new XmlDocument(); cx.Load(q.GetPrintCapabilitiesAsXml(pt));
      var tx = new XmlDocument(); tx.Load(pt.GetXmlStream());
      var ns = new XmlNamespaceManager(cx.NameTable); ns.AddNamespace("psf", PSF);
      var tns = new XmlNamespaceManager(tx.NameTable); tns.AddNamespace("psf", PSF);
      foreach (XmlElement f in cx.SelectNodes("//psf:Feature", ns)) {
        string fn = f.GetAttribute("name"), cur = "";
        foreach (XmlElement tf in tx.SelectNodes("//psf:Feature", tns))
          if (Local(tf.GetAttribute("name")) == Local(fn) && Uri(tf, tf.GetAttribute("name")) == Uri(f, fn)) {
            var o = tf.SelectSingleNode("psf:Option", tns) as XmlElement; if (o != null) cur = o.GetAttribute("name");
          }
        sb.Append(fn).Append(" [").Append(Disp(f, ns)).Append("] = ").Append(cur).Append("  ·  ");
        foreach (XmlElement o in f.SelectNodes("psf:Option", ns)) sb.Append(o.GetAttribute("name")).Append(" [").Append(Disp(o, ns)).Append("]; ");
        sb.Append("\r\n");
      }
    }
    return sb.ToString();
  }

  // Bật cắt trên DEVMODE devIn → devOut. Trả về mô tả ("ns:Cut=ns:Cut2inch") hoặc "" nếu driver không có mục cắt.
  // featPat / optPat: biểu thức tìm mục / lựa chọn (mặc định: mục chứa "cut", lựa chọn kiểu 2inch / Enable / On).
  public static string Apply(string printer, byte[] devIn, string featPat, string optPat, out byte[] devOut) {
    devOut = null;
    if (featPat == null || featPat.Length == 0) featPat = "cut";
    using (var conv = new PrintTicketConverter(printer, PrintTicketConverter.MaxPrintSchemaVersion)) {
      PrintTicket pt = conv.ConvertDevModeToPrintTicket(devIn);
      var cx = new XmlDocument(); cx.Load(Queue(printer).GetPrintCapabilitiesAsXml(pt));
      var ns = new XmlNamespaceManager(cx.NameTable); ns.AddNamespace("psf", PSF);
      XmlElement bf = null, bo = null; int best = 0;
      foreach (XmlElement f in cx.SelectNodes("//psf:Feature", ns)) {
        string ft = f.GetAttribute("name") + " " + Disp(f, ns);
        if (!Regex.IsMatch(ft, featPat, RegexOptions.IgnoreCase)) continue;
        foreach (XmlElement o in f.SelectNodes("psf:Option", ns)) {
          if (o.GetAttribute("name").Length == 0) continue;
          int s = Score(ft, o.GetAttribute("name") + " " + Disp(o, ns), optPat);
          if (s > best) { best = s; bf = f; bo = o; }
        }
      }
      if (bf == null) return "";
      string fUri = Uri(bf, bf.GetAttribute("name")), fLoc = Local(bf.GetAttribute("name"));
      string oUri = Uri(bo, bo.GetAttribute("name")), oLoc = Local(bo.GetAttribute("name"));
      var tx = new XmlDocument(); tx.Load(pt.GetXmlStream());
      var tns = new XmlNamespaceManager(tx.NameTable); tns.AddNamespace("psf", PSF);
      XmlElement root = tx.DocumentElement;
      Func<string, string> pfx = (u) => {
        string p = root.GetPrefixOfNamespace(u);
        if (string.IsNullOrEmpty(p)) { p = "ybc" + Math.Abs(u.GetHashCode() % 1000); root.SetAttribute("xmlns:" + p, u); }
        return p;
      };
      XmlElement tf = null;
      foreach (XmlElement e in tx.SelectNodes("//psf:Feature", tns))
        if (Local(e.GetAttribute("name")) == fLoc && Uri(e, e.GetAttribute("name")) == fUri) { tf = e; break; }
      if (tf == null) {
        tf = tx.CreateElement(root.GetPrefixOfNamespace(PSF), "Feature", PSF);
        tf.SetAttribute("name", pfx(fUri) + ":" + fLoc);
        root.AppendChild(tf);
      }
      foreach (XmlNode old in tf.SelectNodes("psf:Option", tns)) tf.RemoveChild(old);
      XmlElement opt = tx.CreateElement(root.GetPrefixOfNamespace(PSF), "Option", PSF);
      opt.SetAttribute("name", pfx(oUri) + ":" + oLoc);
      tf.InsertBefore(opt, tf.FirstChild);
      var ms = new MemoryStream(); tx.Save(ms); ms.Position = 0;
      devOut = conv.ConvertPrintTicketToDevMode(new PrintTicket(ms), BaseDevModeType.UserDefault);
      // đọc lại: driver có giữ lựa chọn không
      var back = new XmlDocument(); back.Load(conv.ConvertDevModeToPrintTicket(devOut).GetXmlStream());
      bool kept = back.OuterXml.Contains(":" + oLoc + "\"");
      // DNP DS-RX1: bộ vẽ của DNP đọc "cắt 2 inch" từ khối riêng 'MSFT' trong DEVMODE (chỉ hộp thoại driver ghi vào),
      // không đọc mục chuẩn của Windows → ghi y như hộp thoại (in thử 31/12/2026: có khối này thì máy mới cắt)
      bool dnp = fLoc.ToUpperInvariant().Contains("CUTTERCONTROL") && oLoc.ToUpperInvariant().Contains("2INCH") && DnpCut(devOut);
      return bf.GetAttribute("name") + "=" + bo.GetAttribute("name") + (kept ? "" : " (driver khong giu)") + (dnp ? "+dnp" : "");
    }
  }
}
`;
const YB_CUT_VER = 2;   // đổi khi sửa YB_CUT_CS → biên dịch lại DLL
// đoạn PowerShell nạp lớp YbCut (biên dịch 1 lần ra DLL trong thư mục tạm, lần sau nạp thẳng)
const YB_CUT_LOAD_PS = `function Import-YbCut([string]$Src, [string]$Dll) {
  Add-Type -AssemblyName ReachFramework, System.Printing
  if (-not ('YbCut' -as [type])) {
    if (-not (Test-Path $Dll)) {
      $refs = @([System.Printing.PrintQueue].Assembly.Location, [System.Printing.Interop.PrintTicketConverter].Assembly.Location, [System.Xml.XmlDocument].Assembly.Location)
      Add-Type -Path $Src -ReferencedAssemblies $refs -OutputAssembly $Dll -OutputType Library
    }
    Add-Type -Path $Dll
  }
}
`;
function ybCutFiles() {
  const tmp = app.getPath('temp');
  const src = path.join(tmp, `yb-cut-${YB_CUT_VER}.cs`), dll = path.join(tmp, `yb-cut-${YB_CUT_VER}.dll`);
  if (!fs.existsSync(src)) fs.writeFileSync(src, YB_CUT_CS, 'utf8');
  return { src, dll };
}
const GDI_PRINT_PS = `param([string]$Printer, [string]$Image, [int]$Copies = 1, [string]$DocName = 'YoungBooth', [switch]$Cut, [string]$CutSrc = '', [string]$CutDll = '')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
${YB_CUT_LOAD_PS}
$img = [Drawing.Image]::FromFile($Image)
try {
  $doc = New-Object Drawing.Printing.PrintDocument
  if ($Printer) { $doc.PrinterSettings.PrinterName = $Printer }
  if (-not $doc.PrinterSettings.IsValid) { Write-Output "ERR khong thay may in '$Printer'"; exit 3 }
  $cutInfo = 'khong'
  if ($Cut) {
    # bật cắt 2 inch cho RIÊNG lệnh in này (lỗi → vẫn in, không cắt)
    try {
      Import-YbCut $CutSrc $CutDll
      $h = $doc.PrinterSettings.GetHdevmode(); $din = [YbCut]::Read($h); [YbCut]::Free($h)
      $dout = $null
      $r = [YbCut]::Apply($doc.PrinterSettings.PrinterName, $din, '', '', [ref]$dout)
      if ($dout) {
        $h2 = [YbCut]::Alloc($dout)
        $doc.PrinterSettings.SetHdevmode($h2); $doc.DefaultPageSettings.SetHdevmode($h2)
        [YbCut]::Free($h2)
        $cutInfo = $r
      } else { $cutInfo = 'khong-co-muc-cat' }
    } catch { $cutInfo = 'loi-' + ($_.Exception.Message -replace '[ \t\r\n]+', '-') }
  }
  $doc.PrintController = New-Object Drawing.Printing.StandardPrintController
  $doc.DocumentName = $DocName
  $doc.PrinterSettings.Copies = [int16][Math]::Max(1, $Copies)
  $doc.DefaultPageSettings.Margins = New-Object Drawing.Printing.Margins 0, 0, 0, 0
  $pb0 = $doc.DefaultPageSettings.Bounds
  $rot = 'khong'
  if (($pb0.Width -gt $pb0.Height) -ne ($img.Width -gt $img.Height)) { $img.RotateFlip([Drawing.RotateFlipType]::Rotate90FlipNone); $rot = 'co' }
  $st = @{ dev = 0 }
  $doc.add_PrintPage({
    param($s, $e)
    $pb = $e.PageBounds
    $e.Graphics.TranslateTransform(-$e.PageSettings.HardMarginX, -$e.PageSettings.HardMarginY)
    $e.Graphics.PixelOffsetMode = [Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    # TỜ GIẤY THẬT = trang driver bỏ phần in tràn mép (DNP 6x4: trang 6.15x4.13 inch) → làm tròn xuống bội 0.5 inch.
    # Trước đây ảnh phủ kín cả trang tràn mép → ~20 px sát mỗi mép thiết kế rơi ra ngoài tờ (chủ app 31/12/2026).
    $nw = [Math]::Floor($pb.Width / 50) * 50; $nh = [Math]::Floor($pb.Height / 50) * 50
    if ($nw -le 0 -or $nw -lt $pb.Width * 0.9) { $nw = $pb.Width }
    if ($nh -le 0 -or $nh -lt $pb.Height * 0.9) { $nh = $pb.Height }
    # 1) lót phần tràn mép bằng chính ảnh phủ kín trang (không lộ viền trắng nếu máy in lệch vài điểm)
    $kb = [Math]::Max($pb.Width / $img.Width, $pb.Height / $img.Height)
    $e.Graphics.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $e.Graphics.DrawImage($img, [single](($pb.Width - $img.Width * $kb) / 2), [single](($pb.Height - $img.Height * $kb) / 2), [single]($img.Width * $kb), [single]($img.Height * $kb))
    # 2) TRỌN ảnh nằm vừa tờ giấy thật, giữa trang — mọi hoạ tiết sát lề đều lên giấy
    $k = [Math]::Min($nw / $img.Width, $nh / $img.Height)
    $w = $img.Width * $k; $h = $img.Height * $k
    # tỉ lệ điểm ảnh ảnh → điểm ảnh máy in. App đã dựng đúng cỡ tờ (≈1:1) → chép thẳng, KHÔNG nội suy (giữ nét)
    $st.dev = $k * $e.Graphics.DpiX / 100
    $e.Graphics.InterpolationMode = if ([Math]::Abs($st.dev - 1) -lt 0.004) { [Drawing.Drawing2D.InterpolationMode]::NearestNeighbor } else { [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic }
    $e.Graphics.DrawImage($img, [single](($pb.Width - $w) / 2), [single](($pb.Height - $h) / 2), [single]$w, [single]$h)
    $e.HasMorePages = $false
  })
  $doc.Print()
  Write-Output ("OK {0} {1}x{2} xoay={3} kho={4} anh={5}x{6} tyle={7:0.0000} cat={8}" -f $doc.PrinterSettings.PrinterName, $pb0.Width, $pb0.Height, $rot, $doc.DefaultPageSettings.PaperSize.PaperName, $img.Width, $img.Height, $st.dev, $cutInfo)
} finally { $img.Dispose() }
`;
function printViaGdi(dataUrl, opts) {
  const { execFile } = require('child_process');
  const tmp = app.getPath('temp');
  const id = `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
  const ps1 = path.join(tmp, 'yb-print-gdi.ps1');
  const png = path.join(tmp, `yb-print-${id}.png`);
  fs.writeFileSync(ps1, '﻿' + GDI_PRINT_PS, 'utf8');
  fs.writeFileSync(png, Buffer.from(String(dataUrl).replace(/^data:[^;]+;base64,/, ''), 'base64'));
  const cutArgs = [];
  if (opts.cut) { try { const c = ybCutFiles(); cutArgs.push('-Cut', '-CutSrc', c.src, '-CutDll', c.dll); } catch (_e) {} }
  return new Promise((resolve) => {
    execFile('powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', ps1,
      '-Printer', opts.printerName || '', '-Image', png, '-Copies', String(Math.max(1, parseInt(opts.copies, 10) || 1)), '-DocName', 'YoungBooth', ...cutArgs],
    { timeout: 90000, windowsHide: true }, (err, stdout, stderr) => {
      try { fs.unlinkSync(png); } catch (_e) {}
      const out = String(stdout || '').trim();
      const ok = !err && /^OK /m.test(out);
      const reason = ok ? '' : ((out.match(/ERR .*/) || [])[0] || String(stderr || (err && err.message) || 'loi in').split('\n')[0]);
      try {
        const lf = path.join(app.getPath('userData'), 'print-log.txt');
        fs.appendFileSync(lf, [new Date().toISOString(), ok ? 'OK' : 'LOI ' + reason, 'cach=windows', 'may=' + (opts.printerName || '(mac dinh)'),
          ok ? out.replace(/^OK /, 'driver: ') : '', 'ban=' + (opts.copies || 1)].join(' | ') + '\r\n');
      } catch (_e) {}
      resolve({ success: ok, reason });
    });
  });
}

// Cài đặt → "Kiểm tra cắt 2 inch": đọc các mục cài đặt của driver máy in, cho biết app có bật được cắt không
// (không in gì). Kết quả đầy đủ ghi vào userData/cut-check.txt để gửi cho người hỗ trợ.
ipcMain.handle('booth:cutCheck', async (_evt, { printerName }) => {
  const { execFile } = require('child_process');
  let name = printerName || '';
  if (!name) { try { const def = (await mainWindow.webContents.getPrintersAsync()).find((p) => p.isDefault); if (def) name = def.name; } catch (_e) {} }
  const c = ybCutFiles();
  const ps1 = path.join(app.getPath('temp'), 'yb-cut-check.ps1');
  fs.writeFileSync(ps1, '\ufeff' + `param([string]$Printer, [string]$CutSrc, [string]$CutDll)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Drawing
${YB_CUT_LOAD_PS}
try {
  Import-YbCut $CutSrc $CutDll
  $s = New-Object Drawing.Printing.PrinterSettings; $s.PrinterName = $Printer
  if (-not $s.IsValid) { Write-Output "ERR khong thay may in '$Printer'"; exit 3 }
  $h = $s.GetHdevmode(); $din = [YbCut]::Read($h); [YbCut]::Free($h)
  $dout = $null
  Write-Output ("CUT " + [YbCut]::Apply($Printer, $din, '', '', [ref]$dout))
  Write-Output ([YbCut]::List($Printer))
} catch { Write-Output ("ERR " + $_.Exception.Message) }
`, 'utf8');
  return new Promise((resolve) => {
    execFile('powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', ps1, '-Printer', name, '-CutSrc', c.src, '-CutDll', c.dll],
      { timeout: 90000, windowsHide: true, encoding: 'utf8' }, (err, stdout, stderr) => {
        const out = String(stdout || '').trim();
        const errLine = (out.match(/^ERR .*/m) || [])[0] || (err ? String(stderr || err.message).split('\n')[0] : '');
        const cut = ((out.match(/^CUT (.*)$/m) || [])[1] || '').trim();
        const file = path.join(app.getPath('userData'), 'cut-check.txt');
        try { fs.writeFileSync(file, `${new Date().toISOString()}\r\nMay in: ${name}\r\n${out}\r\n${stderr || ''}`, 'utf8'); } catch (_e) {}
        resolve({ ok: !errLine && !!cut, printer: name, cut, error: errLine.replace(/^ERR /, ''), file });
      });
  });
});

ipcMain.handle('booth:print', async (_evt, { dataUrl, opts }) => {
  opts = opts || {};
  if (opts.engine === 'gdi') {
    if (!opts.printerName) {
      try { const def = (await mainWindow.webContents.getPrintersAsync()).find((p) => p.isDefault); if (def) opts.printerName = def.name; } catch (_e) {}
    }
    return printViaGdi(dataUrl, opts);
  }
  const printWin = new BrowserWindow({ show: false, webPreferences: { offscreen: false } });
  // Khung ảnh = ĐÚNG kích thước trang driver cấp (inch), đặt ở góc trên-trái; ảnh vừa khít trong khung.
  // Không dùng %/vw/vh: khi in, Chromium tính chúng theo cửa sổ ẩn (800×600) → ảnh to/lệch khỏi trang.
  // Trừ 0.02in để không tràn sang trang thứ 2 do làm tròn. Không có kích thước → khung theo trang mặc định cũ.
  const pg = opts.pageIn && opts.pageIn.w > 0 && opts.pageIn.h > 0
    ? `width:${(opts.pageIn.w - 0.02).toFixed(3)}in;height:${(opts.pageIn.h - 0.02).toFixed(3)}in;`
    : 'width:100%;height:100%;';
  const html = `<!doctype html><html><head><meta charset="utf-8"><style>
    @page { margin: 0; }
    html,body{margin:0;padding:0;background:#fff;overflow:hidden;}
    .pg{position:absolute;left:0;top:0;${pg}}
    .pg img{display:block;width:100%;height:100%;object-fit:contain;}
  </style></head><body><div class="pg"><img src="${dataUrl}"></div></body></html>`;
  // Write to a temp file (data: URLs are too short for a full-res image → ERR_INVALID_URL).
  const tmpHtml = path.join(app.getPath('temp'), `yb-print-${Date.now()}-${Math.random().toString(36).slice(2, 6)}.html`);
  try { fs.writeFileSync(tmpHtml, html, 'utf8'); } catch (e) { printWin.close(); return { success: false, reason: e.message }; }
  await printWin.loadFile(tmpHtml);

  // Make sure the image has actually decoded before printing (avoid blank pages).
  try {
    await printWin.webContents.executeJavaScript(
      'new Promise((r)=>{const i=document.querySelector("img");' +
      'if(i&&i.complete&&i.naturalWidth)return r();' +
      'i.addEventListener("load",r);i.addEventListener("error",r);setTimeout(r,1500);});'
    );
  } catch (_e) {}

  // Luôn in vào máy in ĐÍCH DANH (thiếu tên → máy in mặc định của Windows) để dùng đúng khổ trang của driver.
  if (!opts.printerName) {
    try { const def = (await mainWindow.webContents.getPrintersAsync()).find((p) => p.isDefault); if (def) opts.printerName = def.name; } catch (_e) {}
  }
  const printOpts = {
    silent: !!opts.silent,
    printBackground: true,
    margins: { marginType: 'none' },
    copies: Math.max(1, parseInt(opts.copies, 10) || 1),
  };
  if (opts.printerName) printOpts.deviceName = opts.printerName;

  // Force the paper size so it lands on the right photo paper (microns).
  const MIC = 25400; // microns per inch
  const CM = 10000; // microns per cm
  const PAPER = {
    '4x6': { width: Math.round(4 * MIC), height: Math.round(6 * MIC) }, // = 4R dọc
    '6x4': { width: Math.round(6 * MIC), height: Math.round(4 * MIC) }, // = 4R ngang
    '2x6': { width: Math.round(2 * MIC), height: Math.round(6 * MIC) },
    '5.5x15.5': { width: Math.round(5.5 * CM), height: Math.round(15.5 * CM) },   // dải sự kiện
    '10.5x15.5': { width: Math.round(10.5 * CM), height: Math.round(15.5 * CM) }, // ảnh cưới
    // các khổ NGANG (khi xoay 90° cho giấy nằm ngang)
    '6x2': { width: Math.round(6 * MIC), height: Math.round(2 * MIC) },
    '15.5x5.5': { width: Math.round(15.5 * CM), height: Math.round(5.5 * CM) },
    '15.5x10.5': { width: Math.round(15.5 * CM), height: Math.round(10.5 * CM) },
    'a4': 'A4',
    'letter': 'Letter',
  };
  const paper = (opts.paper || '').toLowerCase();
  if (paper === '4x6') {
    // Driver DNP đã đặt khổ PR (4x6) DỌC. Dùng THẲNG khổ mặc định của driver —
    // KHÔNG ép custom pageSize (ép microns làm driver hiểu nhầm → ra tờ NGANG + mảng đen).
    printOpts.landscape = false;
  } else if (PAPER[paper]) {
    printOpts.pageSize = PAPER[paper];
    // Trang ngang (width>height) → in landscape.
    printOpts.landscape = (typeof printOpts.pageSize === 'object' && printOpts.pageSize.width > printOpts.pageSize.height);
  }

  return new Promise((resolve) => {
    printWin.webContents.print(printOpts, (success, reason) => {
      printWin.close();
      try { fs.unlinkSync(tmpHtml); } catch (_e) {}
      // Nhật ký in (userData/print-log.txt): máy in, khổ trang driver, có xoay không → dò lỗi in sai khổ.
      try {
        const line = [new Date().toISOString(), success ? 'OK' : 'LOI ' + (reason || ''), 'may=' + (printOpts.deviceName || '(mac dinh)'),
          'kho=' + (opts.paper || ''), 'trang=' + (opts.pageIn ? opts.pageIn.w + 'x' + opts.pageIn.h + 'in' : '?'),
          'xoay=' + (opts.rotated ? 'co' : 'khong'), 'ban=' + printOpts.copies].join(' | ');
        const lf = path.join(app.getPath('userData'), 'print-log.txt');
        fs.appendFileSync(lf, line + '\r\n');
        if (fs.statSync(lf).size > 512 * 1024) fs.writeFileSync(lf, fs.readFileSync(lf, 'utf8').split('\r\n').slice(-500).join('\r\n'));
      } catch (_e) {}
      resolve({ success, reason });
    });
  });
});

ipcMain.handle('booth:info', async () => {
  return { lanUrl: serverInfo ? serverInfo.lanUrl : null };
});

// Đọc 1 file ảnh ngoài (file:// hoặc đường dẫn tuyệt đối) → dataURL cho renderer.
ipcMain.handle('booth:readImage', async (_evt, { src }) => {
  try {
    let p = String(src || '');
    if (/^file:/i.test(p)) p = decodeURIComponent(p.replace(/^file:\/\/\/?/i, ''));
    const buf = fs.readFileSync(p);
    const ext = path.extname(p).toLowerCase();
    const mime = (ext === '.jpg' || ext === '.jpeg') ? 'image/jpeg'
      : ext === '.webp' ? 'image/webp' : 'image/png';
    return { ok: true, dataUrl: `data:${mime};base64,` + buf.toString('base64') };
  } catch (e) { return { ok: false, reason: e.message }; }
});

ipcMain.handle('booth:openExternal', async (_evt, { url }) => {
  // Only allow safe schemes.
  if (/^(https?:|mailto:)/i.test(url)) {
    await shell.openExternal(url);
    return { ok: true };
  }
  return { ok: false };
});

// ---- Canon EDSDK ----
ipcMain.handle('canon:available', async () => canon.moduleAvailable());
ipcMain.handle('canon:init', async () => canon.init(CAPTURES_DIR));
ipcMain.handle('canon:startLiveView', async (_evt, { fps }) => {
  return canon.startLiveView((dataUrl) => {
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send('canon:liveview', dataUrl);
    }
  }, fps || 15);
});
ipcMain.handle('canon:stopLiveView', async () => { canon.stopLiveView(); return { ok: true }; });
ipcMain.handle('canon:capture', async () => canon.capture());
ipcMain.handle('canon:getSettings', async () => canon.getSettings());
ipcMain.handle('canon:setSetting', async (_evt, { key, value }) => canon.setSetting(key, value));
ipcMain.handle('canon:shutdown', async () => { canon.shutdown(); return { ok: true }; });

// ---- digiCamControl (DSLR Canon) ----
ipcMain.handle('dcc:available', async () => dcc.available());
ipcMain.handle('dcc:liveFrame', async () => dcc.liveFrame());
ipcMain.handle('dcc:startLiveView', async () => { await dcc.startLiveView(); return { ok: true }; });
ipcMain.handle('dcc:capture', async () => dcc.capture());

// ---- Payment ----
ipcMain.handle('booth:getSettings', async () => settingsStore.publicView(getSettings()));

ipcMain.handle('pay:createOrder', async (_evt, { modeId, eventId }) => {
  const pay = getSettings().payment;
  const ev = eventById(eventId);
  const on = ev ? !!(ev.payment && ev.payment.enabled) : pay.enabled;
  if (!on) return { enabled: false };
  const amount = priceForMode(pay, modeId);
  const code = 'YB' + Date.now().toString().slice(-7);
  const orderId = `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
  return {
    enabled: true, orderId, amount, code, currency: pay.currency,
    method: pay.method, allowStaffOverride: pay.allowStaffOverride !== false,
    qrUrl: buildVietQr(pay.bank, amount, code),
    bank: pay.bank,
  };
});

ipcMain.handle('pay:check', async (_evt, { amount, code }) => {
  const pay = getSettings().payment;
  if (pay.method === 'sepay') {
    const paid = await sepayPaid(pay.sepay, amount, code);
    return { paid };
  }
  return { paid: false }; // manual → staff confirms in the app
});

// Cài đặt RIÊNG từng máy của giao diện (localStorage: máy in, khổ in, nguồn ảnh, chữ trên khung…) được sao vào
// booth-settings.json → chép file này sang máy mới là app tự nạp lại (xem renderer seedLocalSettings).
const LOCAL_KEYS = ['booth.print', 'booth.source', 'booth.brand', 'booth.frameText', 'booth.frameTextV', 'booth.frameGroups', 'booth.frameHidden'];
ipcMain.on('booth:localSeed', (e) => { try { e.returnValue = getSettings().local || null; } catch (_e) { e.returnValue = null; } });
ipcMain.handle('booth:saveLocal', async (_evt, { data }) => {
  const clean = {};
  for (const k of LOCAL_KEYS) if (data && typeof data[k] === 'string') clean[k] = data[k];
  const id = require('crypto').createHash('sha1').update(JSON.stringify(clean)).digest('hex').slice(0, 12);
  const s = getSettings();
  if (!s.local || s.local.id !== id) { s.local = { id, savedAt: new Date().toISOString(), data: clean }; settingsStore.write(SETTINGS_PATH, s); }
  return { ok: true, id };
});

// Cài đặt trong app (đã qua PIN): bật/tắt luồng sự kiện + chọn sự kiện đang chạy.
ipcMain.handle('booth:setEventMode', async (_evt, { enabled, activeEventId }) => {
  const s = getSettings();
  s.eventMode = { enabled: !!enabled, activeEventId: safeId(activeEventId) };
  const saved = saveSettings(s);
  return { ok: true, settings: settingsStore.publicView(saved) };
});

// Cài đặt trong app (đã qua PIN): Luồng chụp (spec mục 11) — luồng mặc định + bật/tắt từng luồng.
// Luồng Event = hồ sơ sự kiện: bật/tắt + sự kiện đang chạy lưu ở eventMode (webadmin dùng chung).
ipcMain.handle('booth:setFlows', async (_evt, { def, enabled, activeEventId, names, dates, photoid }) => {
  const ids = ['normal', 'birthday', 'event', 'wedding', 'wedding2', 'students', 'photoid'];
  const on = {};
  ids.forEach((id) => { on[id] = !!(enabled && enabled[id]); });
  const d = ids.includes(def) ? def : 'normal';
  on[d] = true;   // luồng mặc định luôn bật
  const s = getSettings();
  s.flows = Object.assign({}, s.flows || {}, { default: d, enabled: { normal: on.normal, birthday: on.birthday, wedding: on.wedding, wedding2: on.wedding2, students: on.students, photoid: on.photoid } });
  // Tên hiện ở màn chọn kiểu: Sinh nhật = tên bé · Đám cưới = tên cô dâu & chú rể
  if (names && typeof names === 'object') {
    const clean = (v) => String(v || '').replace(/\s+/g, ' ').trim().slice(0, 40);
    s.flows.names = { birthday: clean(names.birthday), wedding: clean(names.wedding), wedding2: clean(names.wedding2), students: clean(names.students) };
    delete s.flows.birthdayName;
  }
  // Ngày cưới hiện ở màn chờ Wedding ('YYYY-MM-DD' hoặc trống)
  if (dates && typeof dates === 'object') {
    const iso = (v) => { const d = String(v || '').trim(); return /^\d{4}-\d{2}-\d{2}$/.test(d) ? d : ''; };
    s.flows.dates = { wedding: iso(dates.wedding), wedding2: iso(dates.wedding2) };
  }
  // Luồng PhotoID (ảnh thẻ): kiểu chụp Nam / Nữ + nền Trắng / Xanh nào đang mở cho khách. Mỗi nhóm luôn còn ít nhất 1 lựa chọn.
  if (photoid && typeof photoid === 'object') {
    const pick = (src, keys) => {
      const o = {};
      keys.forEach((k) => { o[k] = !!(src && src[k]); });
      if (!keys.some((k) => o[k])) keys.forEach((k) => { o[k] = true; });
      return o;
    };
    s.flows.photoid = { genders: pick(photoid.genders, ['male', 'female']), backgrounds: pick(photoid.backgrounds, ['white', 'blue']) };
  }
  s.eventMode = { enabled: on.event, activeEventId: safeId(activeEventId) };
  const saved = saveSettings(s);
  return { ok: true, settings: settingsStore.publicView(saved) };
});

// Cài đặt trong app (đã qua PIN): Màu ảnh của một luồng (spec mục 15) — Màu chuẩn + từng bộ lọc (15 thanh) + mịn da mặc định.
const COLOR_KEYS = ['exposure', 'brilliance', 'highlights', 'shadows', 'contrast', 'brightness', 'blackPoint', 'saturation', 'vibrance', 'warmth', 'tint', 'sharpness', 'definition', 'noise', 'vignette'];
const COLOR_POSITIVE = ['sharpness', 'definition', 'noise'];   // thanh 0…100
ipcMain.handle('booth:setColor', async (_evt, { flow, cfg }) => {
  if (!['normal', 'birthday', 'event', 'wedding', 'wedding2', 'students'].includes(flow)) return { ok: false, reason: 'luồng không hợp lệ' };
  const clean = (o) => {
    const r = {};
    COLOR_KEYS.forEach((k) => {
      const v = Math.round(Number(o && o[k]));
      if (!Number.isFinite(v) || !v) return;
      r[k] = Math.max(COLOR_POSITIVE.includes(k) ? 0 : -100, Math.min(100, v));
      if (!r[k]) delete r[k];
    });
    return r;
  };
  const filters = {};
  Object.keys((cfg && cfg.filters) || {}).forEach((id) => { if (/^[a-z0-9-]{1,24}$/.test(id)) filters[id] = clean(cfg.filters[id]); });
  const sm = Math.max(0, Math.min(2, Math.round(Number(cfg && cfg.smoothDefault)) || 0));
  const s = getSettings();
  const entry = { base: clean(cfg && cfg.base), filters, smoothDefault: sm };
  const df = String((cfg && cfg.defaultFilter) || '');
  if (/^[a-z0-9-]{1,24}$/.test(df)) entry.defaultFilter = df;   // bộ lọc khách thấy được chọn sẵn đầu lượt
  s.color = Object.assign({}, s.color || {}, { [flow]: entry });
  const saved = saveSettings(s);
  return { ok: true, settings: settingsStore.publicView(saved) };
});

// Nhân viên xác nhận "Đã thanh toán" bằng PIN quản trị (khách không tự bấm được).
ipcMain.handle('pay:verifyPin', async (_evt, { pin }) => {
  const s = getSettings();
  return { ok: String(pin || '') !== '' && String(pin) === String(s.adminPin || '') };
});
