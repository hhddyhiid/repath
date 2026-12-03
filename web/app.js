// Repath — vanilla client. No build step, no framework, no external calls.

const $ = (sel) => document.querySelector(sel);
const state = { profile: "seoul", last: null, lastBatch: null };

const esc = (value) =>
  String(value).replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));

async function api(path, options) {
  const response = await fetch(path, options);
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload?.error?.message || `Request failed (${response.status})`);
  }
  return payload;
}

// ---------------------------------------------------------------- bootstrap
async function boot() {
  repathApplyLanguage(repathInitialLanguage());
  try {
    const [catalog, demo] = await Promise.all([api("/api/catalog"), api("/api/demo")]);
    const profile = $("#profile");
    profile.innerHTML = catalog.profiles
      .map((p) => `<option value="${esc(p.id)}" title="${esc(p.note)}">${esc(p.name)}</option>`)
      .join("");
    profile.value = state.profile;
    profile.addEventListener("change", () => {
      state.profile = profile.value;
      refreshStats();
    });
    $("#examples").innerHTML = demo.items
      .slice(0, 6)
      .map((item) => `<button type="button" class="chip" data-item="${esc(item)}">${esc(item)}</button>`)
      .join("");
    $("#examples").addEventListener("click", (event) => {
      const chip = event.target.closest(".chip");
      if (!chip) return;
      $("#item").value = chip.dataset.item;
      runAnalyze();
    });
  } catch (error) {
    $("#result").hidden = false;
    $("#result").innerHTML = `<div class="error">Could not load the catalog: ${esc(error.message)}</div>`;
  }
  refreshStats();
}

// ------------------------------------------------------------------ analyze
async function runAnalyze(extra = {}) {
  const item = $("#item").value.trim();
  if (!item) return;
  const result = $("#result");
  result.hidden = false;
  result.innerHTML = `<p class="loading">${esc(t("loading"))}</p>`;

  const body = {
    item,
    profile: state.profile,
    condition: $("#condition").value || undefined,
    kg: $("#mass").value ? Number($("#mass").value) : undefined,
    ...extra,
  };

  try {
    const data = await api("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    state.last = data;
    render(data);
    refreshStats();
  } catch (error) {
    result.innerHTML = `<div class="error">${esc(error.message)}</div>`;
  }
}

function render(data) {
  const impact = data.impact;
  const confidencePct = Math.round(data.confidence * 100);
  const warnings = [];
  if (data.unknown) warnings.push(`<span class="pill warn">${esc(t("notRecognised"))}</span>`);
  if (data.confidence < 0.5 && !data.unknown) warnings.push(`<span class="pill warn">${esc(t("lowConfidence"))}</span>`);

  const steps = data.route.steps.map((step) => `<li>${esc(step)}</li>`).join("");
  const prep = data.route.prep?.length
    ? `<p class="prep"><strong>${esc(t("prep"))}</strong> ${esc(data.route.prep.join(" "))}</p>`
    : "";
  const where = data.route.where
    ? `<p class="where"><strong>${esc(t("where"))}</strong>${esc(data.route.where)}</p>`
    : "";

  const reasoning = data.reasoning
    .map((row) => `<li>${esc(row.note)} <code>${esc(row.rule)}</code></li>`)
    .join("");

  const alternatives = data.alternatives.length
    ? `<div class="alternatives">${data.alternatives
        .map((alt) => `<span class="alt">${esc(categoryLabel(alt.category, alt.label))} · ${Math.round(alt.p * 100)}%</span>`)
        .join("")}</div>`
    : "";

  const clarify = data.clarify
    ? `<div class="clarify">
         <p><strong>${esc(t("oneQuestion"))}</strong> ${esc(data.clarify.question)}</p>
         <div class="options">
           ${data.clarify.options
             .map(
               (option, index) =>
                 `<button type="button" data-category="${esc(option.category)}" data-index="${index}">${esc(
                   categoryLabel(option.category, option.label)
                 )}</button>`
             )
             .join("")}
         </div>
       </div>`
    : "";

  $("#result").innerHTML = `
    <article class="card">
      <div class="card-head">
        <span class="kicker">${esc(categoryLabel(data.category, data.category_label))} · ${esc(data.profile_name)}</span>
        <h2>${esc(data.route.label)}</h2>
        <div class="meta">
          <span class="pill route">${esc(data.route.kind)}</span>
          <span>${esc(t("conditionPrefix"))}: ${data.condition_assumed ? esc(t("notStated")) : esc(data.condition)}</span>
          ${warnings.join("")}
        </div>
        <div class="confidence">
          <span>${confidencePct}% ${esc(t("match"))}</span>
          <span class="meter" role="img" aria-label="classification confidence ${confidencePct} percent"><span class="meter-fill"></span></span>
        </div>
      </div>
      <div class="card-body">
        <div class="card-main">
          ${where}
          <ol class="timeline">${steps}</ol>
          ${prep}
          <p class="caution">${esc(data.route.caution)}</p>
          ${clarify}
        </div>
        <aside class="card-side">
          <div class="side-block">
            <h3>${esc(t("whyThisRoute"))}</h3>
            <ul class="why">${reasoning}</ul>
          </div>
          <div class="side-block stack">
            <h3>${esc(t("whatItSaves"))}</h3>
            <div class="impact">
              <div><b>${impact.kg} kg</b><small>${esc(t("item"))}</small></div>
              <div><b>${impact.diverted_kg} kg</b><small>${esc(t("diverted"))}</small></div>
              <div><b>${impact.co2e_kg} kg</b><small>${esc(t("co2e"))} (${impact.co2e_low}–${impact.co2e_high})</small></div>
            </div>
            <p class="fineprint tight">${esc(impact.basis)}</p>
          </div>
          ${
            alternatives
              ? `<div class="side-block stack"><h3>${esc(t("modelAlso"))}</h3>${alternatives}</div>`
              : ""
          }
        </aside>
      </div>
    </article>`;

  const meter = $("#result .meter-fill");
  if (meter) meter.style.width = `${confidencePct}%`;

  $("#result")
    .querySelectorAll(".clarify button")
    .forEach((button) =>
      button.addEventListener("click", () => runAnalyze({ category: button.dataset.category }))
    );
}

// -------------------------------------------------------------------- batch
async function runBatch() {
  const text = $("#batch").value.trim();
  const target = $("#batch-result");
  if (!text) {
    target.innerHTML = `<div class="error">Add at least one item first.</div>`;
    return;
  }
  target.innerHTML = `<p class="loading">${esc(t("loading"))}</p>`;
  try {
    const data = await api("/api/batch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, profile: state.profile }),
    });
    state.lastBatch = data;
    renderBatch(data);
    refreshStats();
  } catch (error) {
    target.innerHTML = `<div class="error">${esc(error.message)}</div>`;
  }
}

function renderBatch(data) {
  const rows = data.items
    .map(
      (row) => `<tr>
          <td>${esc(row.item)}</td>
          <td>${esc(categoryLabel(row.category, row.category_label))}</td>
          <td class="route-cell">${esc(row.route.label)}</td>
          <td>${row.impact.diverted_kg} kg</td>
          <td>${row.impact.co2e_kg} kg</td>
        </tr>`
    )
    .join("");
  $("#batch-result").innerHTML = `
      <div class="batch-summary">
        <span><strong>${data.count}</strong> ${esc(t("batchItems"))}</span>
        <span><strong>${data.diverted_kg} kg</strong> ${esc(t("batchDiverted"))}</span>
        <span><strong>${data.co2e_kg} kg</strong> ${esc(t("batchCo2"))}</span>
      </div>
      <table>
        <thead><tr><th>${esc(t("tableItem"))}</th><th>${esc(t("tableMaterial"))}</th><th>${esc(t("tableRoute"))}</th><th>${esc(t("tableDiverted"))}</th><th>${esc(t("tableCo2"))}</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>`;
}

// -------------------------------------------------------------------- stats
async function refreshStats() {
  try {
    const stats = await api("/api/stats");
    $("#stat-decisions").textContent = stats.decisions;
    $("#stat-diverted").textContent = `${stats.kg_diverted} kg`;
    $("#stat-co2e").textContent = `${stats.co2e_kg_avoided} kg`;
  } catch (error) {
    /* the counter is decoration; a failed refresh must not break the app */
  }
}

async function resetDemo() {
  try {
    await api("/api/reset", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    });
    $("#batch-result").innerHTML = "";
    $("#result").hidden = true;
    state.last = null;
    state.lastBatch = null;
    await refreshStats();
  } catch (error) {
    $("#batch-result").innerHTML = `<div class="error">${esc(error.message)}</div>`;
  }
}

// ------------------------------------------------------------------- wiring
$("#analyze-form").addEventListener("submit", (event) => {
  event.preventDefault();
  runAnalyze();
});
$("#batch-run").addEventListener("click", runBatch);
$("#batch-fill").addEventListener("click", () => {
  $("#batch").value = [
    "dead AA batteries",
    "greasy pizza box",
    "torn t-shirt",
    "empty shampoo bottle",
    "broken ceramic plate",
    "bagged fallen leaves",
  ].join("\n");
});
$("#reset").addEventListener("click", resetDemo);
$("#language").addEventListener("click", () => {
  repathApplyLanguage(repathLang() === "ko" ? "en" : "ko");
});

// Re-render whatever is on screen in the new language, so the answer card does not
// stay half-English after a switch.
document.addEventListener("repath:language", () => {
  if (state.last) render(state.last);
  if (state.lastBatch) renderBatch(state.lastBatch);
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {
      /* offline shell is a bonus, not a requirement */
    });
  });
}

boot();
