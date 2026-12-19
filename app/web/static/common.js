// Dispetçer və kuryer səhifələrinin ortaq funksiyaları
const STATUS = {
  created: "Yaradılıb", assigned: "Təyin olunub", picked_up: "Götürülüb",
  in_transit: "Yoldadır", on_hold: "Gözləmədə", delivered: "Çatdırılıb", failed: "Uğursuz cəhd",
  returned: "Qaytarılıb", cancelled: "Ləğv olunub",
};
const ACTIVE = ["assigned", "picked_up", "in_transit", "on_hold", "failed"];

// Düymənin yazısı: hazırkı statusdan asılıdır (failed -> in_transit = "Təkrar cəhd")
function actionLabel(from, to) {
  if (from === "failed" && to === "in_transit") return "Təkrar cəhd";
  if (from === "on_hold" && to === "in_transit") return "Davam et";
  return { picked_up: "Götürdüm", in_transit: "Yola çıxdım", delivered: "Çatdırdım",
           failed: "Çatdıra bilmədim", returned: "Anbara qaytarıldı", cancelled: "Ləğv et",
           on_hold: "Gözlət" }[to];
}

const $ = (id) => document.getElementById(id);
const fmt = (d) => { const x = new Date(d), p = (n) => String(n).padStart(2, "0");
  return `${p(x.getDate())}.${p(x.getMonth() + 1)}.${x.getFullYear()} ${p(x.getHours())}:${p(x.getMinutes())}`; };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function toast(msg, kind = "ok") {
  const t = $("toast");
  t.textContent = msg; t.className = `show ${kind}`;
  clearTimeout(t._h); t._h = setTimeout(() => (t.className = ""), 3500);
}

async function api(path, options = {}) {
  const resp = await fetch(path, {
    headers: { "Content-Type": "application/json" }, ...options,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join("; ") : data.detail;
    throw new Error(detail || `Xəta: ${resp.status}`);
  }
  return data;
}

// Tarixçə hüceyrəsini doldurur (sifariş cədvəlinin altındakı sətir)
async function loadHistory(orderId) {
  const cell = $(`h-${orderId}`);
  if (!cell) return;
  const events = await api(`/orders/${orderId}/history`);
  cell.innerHTML = events.length ? `<ol>${events.map((e) =>
    `<li>${fmt(e.created_at)}:
      ${STATUS[e.from_status]} → <b>${STATUS[e.to_status]}</b>
      <span class="muted">(${e.actor === "courier" ? "kuryer" : "dispetçer"})</span>${
      e.note ? ` <span class="muted">· ${esc(e.note)}</span>` : ""}</li>`
  ).join("")}</ol>` : `<span class="muted">Hələ status dəyişikliyi olmayıb.</span>`;
}
