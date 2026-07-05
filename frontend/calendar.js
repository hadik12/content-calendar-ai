"use strict";

const PLATFORM_CLASS = {
  Instagram: "ig", LinkedIn: "li", TikTok: "tt", "Twitter/X": "tw",
};
const DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
let currentPosts = [];

function $(id) { return document.getElementById(id); }

function isoLocal(d) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

(function initStart() {
  const d = new Date();
  d.setDate(d.getDate() + ((8 - d.getDay()) % 7 || 7));
  $("start").value = isoLocal(d);
})();

function selectedPlatforms() {
  return [...document.querySelectorAll('.chk input:checked')].map((c) => c.value);
}

function fmtDate(iso) {
  return new Date(iso + "T00:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

async function generate() {
  const platforms = selectedPlatforms();
  if (!platforms.length) { setStatus("Pick at least one platform.", true); return; }
  const body = {
    brand_guide: $("brand").value.trim(),
    platforms,
    posts_per_week: +$("ppw").value,
    weeks: +$("weeks").value,
    start_date: $("start").value || null,
  };
  setStatus("Generating a month of posts… (one AI call)");
  $("generate").disabled = true;
  try {
    const res = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) { setStatus(data.error || "Something went wrong.", true); return; }
    currentPosts = data.posts;
    renderCalendar(data.start_date, data.weeks, data.posts);
    $("export").disabled = currentPosts.length === 0;
    setStatus(`${currentPosts.length} posts generated. Click any day to read them.`);
  } catch (e) {
    setStatus("Could not reach the backend. Is it running?", true);
  } finally {
    $("generate").disabled = false;
  }
}

function mondayOf(iso) {
  const d = new Date(iso + "T00:00:00");
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  return d;
}

function renderCalendar(startISO, weeks, posts) {
  const byDate = {};
  posts.forEach((p) => (byDate[p.date] = byDate[p.date] || []).push(p));

  const gridStart = mondayOf(startISO);
  const maxISO = posts.reduce((m, p) => (p.date > m ? p.date : m), startISO);
  const spanDays = Math.ceil((new Date(maxISO + "T00:00:00") - gridStart) / 86400000) + 1;
  const rows = Math.max(weeks, Math.ceil(spanDays / 7));

  const cal = $("calendar");
  cal.hidden = false;
  cal.innerHTML =
    `<div class="grid head">${DOW.map((d) => `<div class="dow">${d}</div>`).join("")}</div>` +
    `<div class="grid body">${buildCells(gridStart, rows, byDate)}</div>`;

  cal.querySelectorAll(".cell.has-posts").forEach((el) => {
    el.addEventListener("click", () => showDay(el.dataset.date, byDate[el.dataset.date]));
  });
  $("detail").hidden = true;
}

function buildCells(gridStart, rows, byDate) {
  let html = "";
  for (let i = 0; i < rows * 7; i++) {
    const d = new Date(gridStart);
    d.setDate(d.getDate() + i);
    const iso = isoLocal(d);
    const posts = byDate[iso] || [];
    const chips = posts
      .map((p) => `<span class="chip ${PLATFORM_CLASS[p.platform] || ""}">${p.platform}</span>`)
      .join("");
    html +=
      `<div class="cell ${posts.length ? "has-posts" : ""}" data-date="${iso}">` +
      `<div class="daynum">${d.getDate()}</div>${chips}</div>`;
  }
  return html;
}

function showDay(iso, posts) {
  const el = $("detail");
  el.hidden = false;
  el.innerHTML =
    `<h2>${new Date(iso + "T00:00:00").toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}</h2>` +
    posts
      .map((p) => {
        const tags = p.hashtags.map((h) => `#${h}`).join(" ");
        return (
          `<article class="post">` +
          `<div class="post-head"><span class="chip ${PLATFORM_CLASS[p.platform] || ""}">${p.platform}</span>` +
          `<strong>${escapeHtml(p.topic)}</strong></div>` +
          `<p class="caption">${escapeHtml(p.caption)}</p>` +
          (tags ? `<p class="tags">${escapeHtml(tags)}</p>` : "") +
          `</article>`
        );
      })
      .join("");
  el.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function exportCsv() {
  const header = ["Date", "Platform", "Topic", "Caption", "Hashtags"];
  const rows = currentPosts.map((p) => [
    p.date, p.platform, p.topic, p.caption, p.hashtags.map((h) => "#" + h).join(" "),
  ]);
  const csv = [header, ...rows]
    .map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(","))
    .join("\r\n");
  const blob = new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "content_calendar.csv";
  a.click();
  URL.revokeObjectURL(a.href);
}

function setStatus(msg, isError) {
  const s = $("status");
  s.textContent = msg;
  s.className = isError ? "err" : "";
}

function escapeHtml(s) {
  return s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

$("generate").addEventListener("click", generate);
$("export").addEventListener("click", exportCsv);
