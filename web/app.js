"use strict";
const $ = (selector) => document.querySelector(selector);
const main = $("#main");
const esc = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const paths = {
  left: "M15 5l-7 7 7 7",
  right: "M9 5l7 7-7 7",
  listen: "M4 14v-4m4 8V6m4 15V3m4 15V6m4 8v-4",
  out: "M6 18L18 6M7 6h11v11",
  stop: "M5 5h14v14H5z",
  run: "M6 4l13 8-13 8z",
  save: "M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4",
};
const icon = (name) =>
  `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
const art = `<svg class="art" aria-hidden="true" viewBox="0 0 160 138" fill="none" stroke-width="1.65" stroke="#94cfbd" stroke-linejoin="round" stroke-linecap="round">
<circle cx="80" cy="70" r="60" stroke-dasharray="2 6" opacity=".5"/>
<g transform="rotate(-12 75 70)"><rect x="39" y="21" width="74" height="94" rx="6" fill="#104846"/><path d="M52 36h38M52 45h20"/></g>
<g transform="rotate(9 85 70)"><rect x="52" y="19" width="73" height="96" rx="6" fill="#125451"/><path d="M64 33h22M64 41h40M64 57h47M64 65h47M64 73h24M64 99h22"/>
<circle cx="110" cy="91" r="17" fill="#14504e" stroke="#ffdf9c" stroke-width="2.4"/><path stroke="#ffdf9c" stroke-width="4" d="M122 104l15 15"/><path d="m103 91 5 5 9-10" stroke="#ffdf9c" stroke-width="2.3"/></g>
<path d="M24 82v10m-5-5h10M136 35v10m-5-5h10"/></svg>`;
let data,
  ids,
  current = "S01",
  follow = "",
  page = "explainer",
  epoch = 0,
  report,
  split = "all";
let utterance;
const money = (n) =>
  n.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
const announce = (text) => ($("#announce").textContent = text);
async function request(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw Error(
      body.detail ||
        "Unable to load this view. Check that the server is running.",
    );
  }
  return response.json();
}
function citation(c) {
  const name = c.name.startsWith("IRS Topic") ? c.name : "IRS CP2000 series";
  return `<a class="link" href="${esc(c.url)}" target="_blank" rel="noopener noreferrer">${name} · ${esc(c.section)} ${icon("out")}</a>`;
}
function stopReading() {
  if (utterance) {
    utterance = null;
    window.speechSynthesis.cancel();
  }
  if ($("#listen")) $("#listen").innerHTML = icon("listen") + " Listen";
}
function readAloud(text) {
  if (utterance) return stopReading();
  const synth = window.speechSynthesis;
  const voice = synth
    ?.getVoices()
    .find((v) => v.localService && v.lang.startsWith("en"));
  if (!voice) {
    $("#audioMsg").textContent =
      "No local English voice is available. Try Safari with an English system voice installed.";
    return;
  }
  const u = new SpeechSynthesisUtterance(text);
  u.voice = voice;
  u.rate = 0.95;
  u.onend = () => {
    if (utterance === u) stopReading();
  };
  u.onerror = () => {
    if (utterance === u) {
      stopReading();
      $("#audioMsg").textContent = "Playback stopped. Check your system voice.";
    }
  };
  utterance = u;
  $("#listen").innerHTML = icon("stop") + " Stop";
  synth.speak(u);
}
function render() {
  stopReading();
  epoch++;
  document.querySelectorAll("[data-page]").forEach((el) => {
    if (el.dataset.page === page) el.setAttribute("aria-current", "page");
    else el.removeAttribute("aria-current");
  });
  if (page === "explainer") explorer();
  if (page === "sources") sources();
  if (page === "evaluation") results();
}
function explorer() {
  const c = data.cases[current],
    pos = ids.indexOf(current),
    amounts = c.amounts;
  const before = $("#cases")?.scrollTop || 0;
  main.innerHTML = `<div class="layout">
    <aside><h2>Practice cases <span class="count">${ids.length}</span></h2>
    <div id="cases">${ids.map((k) => `<button class="case" data-case="${k}" ${k === current ? 'aria-current="true"' : ""}><code>${k}</code>${esc(data.cases[k].title)}</button>`).join("")}</div></aside>
    <section><select class="mob" aria-label="Choose practice case">${ids.map((k) => `<option value="${k}" ${k === current ? "selected" : ""}>${k} · ${esc(data.cases[k].title)}</option>`).join("")}</select>
    <div class="titleline"><div><div class="eyebrow">${c.notice} &nbsp;/&nbsp; Case ${current}</div><h1>${esc(c.title)}</h1></div>
    <div class="actions"><button class="btn" data-case="${ids[pos - 1]}" ${pos === 0 ? "disabled" : ""}>${icon("left")} Previous</button>
    <button class="btn" data-case="${ids[pos + 1]}" ${pos === ids.length - 1 ? "disabled" : ""}>Next case ${icon("right")}</button></div></div>
    <div class="statement"><div class="eyedark">Fictional notice</div><p>${esc(c.facts)}</p>
    ${amounts ? `<div class="amounts"><div>Bank reported<b>${money(amounts.payer)}</b></div><div>Return shows<b>${money(amounts.reported)}</b></div><div>Difference<b>${money(amounts.payer - amounts.reported)}</b></div></div>${art}` : ""}</div>
    <div id="result"></div></section></div>`;
  $(".mob").onchange = (e) => choose(e.target.value);
  const list = $("#cases"),
    selected = $(".case[aria-current]");
  list.scrollTop = before;
  if (
    selected.offsetTop < list.scrollTop ||
    selected.offsetTop + selected.offsetHeight >
      list.scrollTop + list.clientHeight
  )
    list.scrollTop = selected.offsetTop - list.clientHeight / 2;
  answer(false);
}
function choose(key) {
  current = key;
  follow = "";
  page = "explainer";
  render();
  window.scrollTo(0, 0);
  const selected = $(".case[aria-current]");
  if (selected?.offsetWidth) selected.focus({ preventScroll: true });
  else $(".mob")?.focus({ preventScroll: true });
}
function trace(r, showExport = true) {
  const used = r.claims.map((c) => c.id);
  return `<details class="trace"><summary>Inspect retrieval <small>${r.retrieved.length} cards · ${r.calls} model calls · ${r.ms} ms ${r.cached ? "· cached" : ""}</small></summary>
    <p class="small">${r.mode === "agent" ? esc(data.model) + " selected a plan." : "Local rules selected a plan."} ${r.searches.length ? "The search ranks shared words by rarity. Scores are relative weights, not confidence levels." : "The scope check stopped this request before retrieval."}</p>
    ${r.searches
      .map(
        (
          hits,
          i,
        ) => `<h3>Search ${i + 1} ${i ? "· Additional evidence" : "· Question and facts"}</h3>
      <div class="scroll"><table><thead><tr><th>Evidence</th><th>Score</th><th>Shared words</th><th>Used</th></tr></thead>
      <tbody>${hits.map((h) => `<tr class="${used.includes(h.id) ? "selected" : ""}"><td><code>${esc(h.id)}</code></td><td>${h.score.toFixed(2)}</td><td>${esc(h.terms.join(", "))}</td><td>${used.includes(h.id) ? "Yes" : "—"}</td></tr>`).join("")}</tbody></table></div>`,
      )
      .join("")}
    <p class="small">Decision &nbsp; <code>${esc(r.actions.join(" → ") || r.status)}</code> · ${r.claims.length} cited statements</p>
    ${showExport ? `<button id="export" class="btn">${icon("save")} Save trace</button>` : ""}</details>`;
}
function download(value, file) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
async function answer(live) {
  stopReading();
  const token = ++epoch;
  const path = current + (follow ? "/" + follow : "");
  $("#result").innerHTML =
    `<div class="panel qa" role="status">${live ? "Requesting an OpenAI plan…" : "Checking the sources…"}</div>`;
  try {
    const r = await request(
      "/api/" + (live ? "live" : "explain") + "/" + path,
      live ? { method: "POST", headers: { "X-Lab-Action": "run" } } : undefined,
    );
    if (token !== epoch) return;
    const enabled = r.status !== "out_of_scope";
    const amounts = data.cases[current].amounts;
    const context =
      amounts && !follow && enabled
        ? `The bank reported ${money(amounts.payer - amounts.reported)} more in interest than the return shows.`
        : "";
    const status = {
      answered: "Explanation",
      abstain: "Insufficient evidence",
      out_of_scope: "Outside the lab’s scope",
    }[r.status];
    $("#result").innerHTML = `<section class="panel qa">
      <div class="eyebrow">${follow ? "Follow-up question" : "Practice question"}</div><p class="question">${esc(r.question)}</p>
      <div class="rule"></div><div class="row"><h2>${status}</h2><div class="actions"><span class="badge">${live ? esc(data.model) + (r.cached ? " · cached" : "") : "Local rules"}</span>
      <button class="btn" id="listen">${icon("listen")} Listen</button></div></div><div role="status" id="audioMsg" class="small"></div>
      ${context ? `<p class="context">${context}</p>` : ""}
      ${r.claims.map((c, i) => `<div class="answer"><span class="num">${i + 1}</span><div><h3>${esc(c.title)}</h3><p>${esc(c.text)}</p>${citation(c)}</div></div>`).join("")}
      ${r.reason ? `<div class="hint">${esc(r.reason)}</div>` : ""}
      ${data.live && enabled ? `<div class="rule"></div><button id="switch" class="btn">${live ? "Show local answer" : "Run with OpenAI · may incur charges"}</button>` : ""}
      </section>${trace(r)}
      ${
        enabled
          ? `<section class="follow"><h2>Ask a follow-up</h2><p class="small">Choose a question about this same example.</p><div class="actions">
        ${follow ? '<button class="btn solid" data-q="">Original question</button>' : ""}
        ${Object.entries(data.questions)
          .filter(([k, q]) => k !== follow && q !== r.question)
          .map(
            ([k, q]) => `<button class="btn" data-q="${k}">${esc(q)}</button>`,
          )
          .join("")}</div></section>`
          : ""
      }`;
    $("#listen").onclick = () =>
      readAloud(
        [
          r.facts,
          r.question,
          status,
          context,
          r.reason,
          ...r.claims.map((c) => c.text),
        ].join(" "),
      );
    $("#export").onclick = () => download(r, current + "-" + r.mode + ".json");
    if ($("#switch"))
      $("#switch").onclick = () => {
        if (
          live ||
          confirm(
            "Send this fictional case and retrieved guidance to OpenAI? Up to two paid requests.",
          )
        )
          answer(!live);
      };
    announce(
      current + ". " + status + ". " + r.claims.length + " cited statements.",
    );
  } catch (err) {
    if (token !== epoch) return;
    $("#result").innerHTML =
      `<div class="hint" role="alert">${esc(err.message)} <button class="btn" id="retry">Reload local answer</button></div>`;
    $("#retry").onclick = () => answer(false);
  }
}
function sources() {
  main.innerHTML = `<div class="eyebrow">Evidence library</div><h1>IRS sources</h1>
    <p class="intro">${Object.keys(data.cards).length} plain-language statements from two public IRS pages. Reviewed ${esc(data.reviewed)}. Each link opens the source page. Find the section indicated to check the wording. These saved statements do not update automatically.</p>
    <select aria-label="Filter by source" id="filter"><option value="">Both sources</option><option value="series">CP2000 series</option><option value="topic">IRS Topic 652</option></select><div class="grid"></div>`;
  function list() {
    const value = $("#filter").value;
    $(".grid").innerHTML = Object.values(data.cards)
      .filter(
        (c) => !value || c.url.includes(value === "topic" ? "tc652" : "series"),
      )
      .map(
        (c) =>
          `<article class="panel pad"><code>${esc(c.id)}</code><h2>${esc(c.title)}</h2><p>${esc(c.text)}</p>${citation(c)}</article>`,
      )
      .join("");
  }
  $("#filter").onchange = list;
  list();
}
const fmt = (r) =>
  r.status === "answered" ? r.actual.join(", ") : r.status.replaceAll("_", " ");
async function results() {
  const token = ++epoch;
  main.innerHTML = `<div class="eyebrow">Developer view</div><h1>Evaluations</h1>
    <p class="intro">Compare the top search hit alone with the local planner. A match requires the expected decision, the exact evidence set and intact citation metadata. These are fixed regression cases. They do not measure general tax accuracy or live AI performance.</p>
    <div class="actions"><select aria-label="Case set" id="split"><option value="all">All cases</option><option value="practice">Practice cases</option><option value="challenge">Challenge cases</option></select>
    <button class="btn solid" id="run">${icon("run")} Run again</button><button class="btn" id="save" disabled>${icon("save")} Save report</button></div>
    <div id="scores" role="status">Scoring…</div>`;
  $("#split").value = split;
  $("#split").onchange = (e) => {
    split = e.target.value;
    results();
  };
  $("#run").onclick = results;
  try {
    const next = await request("/api/evaluation/" + split);
    if (token !== epoch) return;
    report = next;
    const a = report.local.totals,
      b = report.baseline.totals;
    $("#save").disabled = false;
    $("#save").onclick = () => download(report, "cp2000-" + split + ".json");
    $("#scores").innerHTML = `<div class="metrics">
     <div class="panel"><h3>Exact decisions</h3><strong>${a.exact} / ${a.cases}</strong><small>Baseline ${b.exact} / ${b.cases}</small></div>
     <div class="panel"><h3>First search recall</h3><strong>${a.found} / ${a.needed}</strong><small>Required cards in the first five hits</small></div>
     <div class="panel"><h3>Citation coverage</h3><strong>${a.cited} / ${a.claims}</strong><small>Selected statements with source details</small></div></div>
     <div class="panel pad"><div class="row"><h2>Case comparison</h2><small>${a.calls} model calls · ${new Date(report.local.utc).toLocaleTimeString()}</small></div>
     <p class="small">Answers ${a.answered.join("/")} · Abstentions ${a.abstain.join("/")} · Scope rejections ${a.out_of_scope.join("/")}</p>
     <div id="drill"></div><div class="scroll"><table><thead><tr><th>Case</th><th>Expected</th><th>Baseline</th><th>Local planner</th><th>Searches</th></tr></thead>
     <tbody>${report.local.rows
       .map((r, i) => {
         const base = report.baseline.rows[i];
         const cell = (x) =>
           `<td class="${x.exact ? "ok" : "miss"}">${x.exact ? "✓" : "✗"} ${esc(fmt(x))}</td>`;
         return `<tr><td><button class="link" data-drill="${r.id}">${r.id}</button></td>
         <td>${esc(fmt({ ...r.expected, actual: r.expected.ids }))}</td>${cell(base)}${cell(r)}<td>${r.searches}</td></tr>`;
       })
       .join("")}</tbody></table></div></div>`;
  } catch (err) {
    if (token === epoch) $("#scores").textContent = err.message;
  }
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b || !data) return;
  if (b.dataset.page) {
    page = b.dataset.page;
    render();
  }
  if (b.dataset.case) choose(b.dataset.case);
  if (b.dataset.drill) {
    const row = report.local.rows.find((r) => r.id === b.dataset.drill);
    const r = row.trace;
    $("#drill").innerHTML =
      `<div class="rule"></div><h3>${row.id} · ${esc(r.question)}</h3>
      <p class="dim">${esc(r.facts)}</p>
      ${r.claims.map((c) => `<p>${esc(c.text)}</p>${citation(c)}`).join("")}
      ${esc(r.reason)}${trace(r, false)}<div class="rule"></div>`;
    $("#drill details").open = true;
    $("#drill").scrollIntoView({ block: "start" });
  }
  if (b.hasAttribute("data-q")) {
    follow = b.dataset.q;
    answer(false);
    $("#result").scrollIntoView({ block: "start" });
  }
});
$("#large").onclick = () => {
  const active = document.documentElement.classList.toggle("large");
  $("#large").setAttribute("aria-pressed", String(active));
};
window.speechSynthesis?.getVoices();
window.addEventListener("pagehide", stopReading);
request("/api/catalog")
  .then((d) => {
    data = d;
    ids = Object.keys(data.cases);
    $("#mode").textContent = data.live ? "AI enabled" : "Offline";
    render();
  })
  .catch((err) => (main.textContent = err.message));
