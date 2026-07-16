const DOC_TYPE_LABELS = {
  manual: "Maintenance Manual",
  repair_history: "Repair History",
  log: "Machine Log",
  sensor_alert: "Sensor Alert",
  sop: "Employee SOP",
};

const statusBadge = document.getElementById("statusBadge");
const statusText = document.getElementById("statusText");
const dashboard = document.getElementById("dashboard");
const queryForm = document.getElementById("queryForm");
const queryInput = document.getElementById("queryInput");
const askButton = document.getElementById("askButton");
const resultsArea = document.getElementById("resultsArea");
const exampleRow = document.getElementById("exampleRow");

function setStatus(state, text) {
  const dot = statusBadge.querySelector(".dot");
  dot.className = "dot dot--" + state;
  statusText.textContent = text;
}

async function loadStatus() {
  try {
    const res = await fetch("/api/status");
    const data = await res.json();

    if (!data.pipeline_ready) {
      setStatus("error", "index not built - run src/ingest.py");
      askButton.disabled = true;
      return;
    }

    const backendLabel =
      data.embedding_backend === "TfidfFallbackBackend"
        ? "offline TF-IDF embeddings"
        : "sentence-transformer embeddings";
    setStatus("ok", `index ready \u00b7 ${backendLabel}`);

    const counts = data.doc_type_counts || {};
    Object.keys(DOC_TYPE_LABELS).forEach((docType) => {
      const el = document.getElementById("count-" + docType);
      if (el) el.textContent = counts[docType] ?? 0;
    });
  } catch (err) {
    setStatus("error", "cannot reach server");
    askButton.disabled = true;
  }
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// Turns the assistant's plain-text answer (which uses "1) ..." style
// headers per our prompt template, or "### Heading" from the extractive
// fallback) into lightly structured HTML so section labels stand out,
// without pulling in a full markdown parser dependency.
function formatAnswer(text) {
  const escaped = escapeHtml(text);
  const withHeadings = escaped.replace(
    /^(#{1,3}\s*.+|^\d\)\s*[A-Z][^\n]+)$/gm,
    (m) => `<h3>${m.replace(/^#{1,3}\s*/, "").replace(/^\d\)\s*/, "")}</h3>`
  );
  return withHeadings;
}

function renderSourceChip(source) {
  const label = DOC_TYPE_LABELS[source.doc_type] || source.doc_type;
  return `
    <span class="source-chip" data-doctype="${source.doc_type}">
      <span class="source-chip__tag">${escapeHtml(label)}</span>
      ${escapeHtml(source.source_file)} :: ${escapeHtml(source.location)}
    </span>`;
}

function renderResult(result) {
  const modeClass = result.generation_mode.startsWith("local-llm")
    ? "result__mode--llm"
    : "result__mode--fallback";
  const modeLabel = result.generation_mode.startsWith("local-llm")
    ? result.generation_mode.replace("local-llm:", "Local LLM: ")
    : "Extractive (no local LLM detected)";

  const sourcesHtml = (result.sources || []).map(renderSourceChip).join("");

  const card = document.createElement("div");
  card.className = "result";
  card.innerHTML = `
    <div class="result__header">
      <span class="result__question">${escapeHtml(result.query)}</span>
      <span class="result__mode ${modeClass}">${escapeHtml(modeLabel)}</span>
    </div>
    <div class="result__answer">${formatAnswer(result.answer)}</div>
    <div class="result__sources">
      <div class="result__sources-label">Retrieved sources (hybrid search + reciprocal rank fusion)</div>
      ${sourcesHtml}
    </div>
  `;
  resultsArea.prepend(card);
}

function renderError(message) {
  const banner = document.createElement("div");
  banner.className = "error-banner";
  banner.style.marginBottom = "16px";
  banner.textContent = message;
  resultsArea.prepend(banner);
}

function renderLoading() {
  const loading = document.createElement("div");
  loading.className = "result";
  loading.id = "loadingCard";
  loading.innerHTML = `<div class="loading"><span class="spinner"></span> Running hybrid search and generating answer&hellip;</div>`;
  resultsArea.prepend(loading);
  return loading;
}

async function askQuestion(query) {
  askButton.disabled = true;
  const loadingCard = renderLoading();

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });
    const data = await res.json();
    loadingCard.remove();

    if (!res.ok) {
      renderError(data.error || "Something went wrong.");
      return;
    }
    renderResult(data);
  } catch (err) {
    loadingCard.remove();
    renderError("Could not reach the server. Is webapp.py still running?");
  } finally {
    askButton.disabled = false;
  }
}

queryForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const query = queryInput.value.trim();
  if (!query) return;
  askQuestion(query);
});

exampleRow.addEventListener("click", (e) => {
  const btn = e.target.closest(".chip--example");
  if (!btn) return;
  queryInput.value = btn.textContent;
  askQuestion(btn.textContent);
});

loadStatus();
