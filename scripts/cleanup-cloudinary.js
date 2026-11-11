#!/usr/bin/env node
/**
 * Xoá ảnh/GIF cũ trên Cloudinary để ở lại free tier lâu.
 * Bản GỐC vẫn nằm trên máy booth (thư mục captures) → không mất ảnh.
 *
 * Cần credentials (KHÔNG lưu vào code) — đặt biến môi trường:
 *   CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET
 *
 * Cách chạy (PowerShell):
 *   $env:CLOUDINARY_CLOUD_NAME="youngbooth"
 *   $env:CLOUDINARY_API_KEY="123..."
 *   $env:CLOUDINARY_API_SECRET="abc..."
 *   node scripts/cleanup-cloudinary.js --days 3 --folder young-booth
 *
 *   Thêm --dry để CHỈ liệt kê, chưa xoá.
 */

const CLOUD = process.env.CLOUDINARY_CLOUD_NAME;
const KEY = process.env.CLOUDINARY_API_KEY;
const SECRET = process.env.CLOUDINARY_API_SECRET;

function arg(name, def) {
  const i = process.argv.indexOf('--' + name);
  if (i === -1) return def;
  const v = process.argv[i + 1];
  return v && !v.startsWith('--') ? v : true;
}

const DAYS = parseInt(arg('days', '3'), 10);
const FOLDER = arg('folder', 'young-booth');
const DRY = !!arg('dry', false);

if (!CLOUD || !KEY || !SECRET) {
  console.error('Thiếu biến môi trường CLOUDINARY_CLOUD_NAME / API_KEY / API_SECRET.');
  process.exit(1);
}

const AUTH = 'Basic ' + Buffer.from(`${KEY}:${SECRET}`).toString('base64');
const BASE = `https://api.cloudinary.com/v1_1/${CLOUD}`;
const cutoff = Date.now() - DAYS * 24 * 60 * 60 * 1000;

// Ảnh/GIF nằm ở loại "image"; bản MP4 của GIF / Boomerang nằm ở loại "video" → dọn cả hai.
const TYPES = ['image', 'video'];

async function listAll(rtype) {
  const items = [];
  let cursor = null;
  do {
    const url = new URL(`${BASE}/resources/${rtype}`);
    url.searchParams.set('type', 'upload');
    url.searchParams.set('prefix', FOLDER + '/');
    url.searchParams.set('max_results', '500');
    if (cursor) url.searchParams.set('next_cursor', cursor);
    const r = await fetch(url, { headers: { Authorization: AUTH } });
    if (!r.ok) throw new Error('List HTTP ' + r.status + ' — ' + (await r.text()));
    const j = await r.json();
    (j.resources || []).forEach((res) => items.push(res));
    cursor = j.next_cursor;
  } while (cursor);
  return items;
}

async function deleteBatch(rtype, publicIds) {
  // Cloudinary cho xoá tối đa 100 public_id / lần.
  for (let i = 0; i < publicIds.length; i += 100) {
    const chunk = publicIds.slice(i, i + 100);
    const url = new URL(`${BASE}/resources/${rtype}/upload`);
    chunk.forEach((id) => url.searchParams.append('public_ids[]', id));
    const r = await fetch(url, { method: 'DELETE', headers: { Authorization: AUTH } });
    if (!r.ok) throw new Error('Delete HTTP ' + r.status + ' — ' + (await r.text()));
    console.log(`  Đã xoá ${chunk.length} ${rtype === 'video' ? 'video' : 'ảnh'}.`);
  }
}

(async () => {
  console.log(`Quét thư mục "${FOLDER}/" trên cloud "${CLOUD}", xoá ảnh + video cũ hơn ${DAYS} ngày...`);
  const lists = {};
  for (const t of TYPES) lists[t] = await listAll(t);
  const olds = {};
  TYPES.forEach((t) => { olds[t] = lists[t].filter((r) => new Date(r.created_at).getTime() < cutoff); });
  const total = TYPES.reduce((n, t) => n + lists[t].length, 0), nOld = TYPES.reduce((n, t) => n + olds[t].length, 0);
  console.log(`Tổng ${total} ảnh, trong đó ${nOld} ảnh quá hạn (gồm ${lists.video.length} video, ${olds.video.length} video quá hạn).`);
  if (!nOld) return console.log('Không có gì để xoá.');
  if (DRY) {
    console.log('(--dry) Danh sách sẽ xoá:');
    TYPES.forEach((t) => olds[t].forEach((r) => console.log('  -', t, r.public_id, r.created_at)));
    return;
  }
  for (const t of TYPES) if (olds[t].length) await deleteBatch(t, olds[t].map((r) => r.public_id));
  console.log('Xong. Bản gốc vẫn còn trong thư mục captures trên máy booth.');
})().catch((e) => { console.error('LỖI:', e.message); process.exit(1); });
