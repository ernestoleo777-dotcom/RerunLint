// SPDX-License-Identifier: Apache-2.0
const $ = (id) => document.getElementById(id);
const basic = String.raw`\begin{tabular}{lrr}
\toprule
Model & Accuracy & F1 \\
\midrule
Base & 80.0 & 78.2 \\
Ours & \textbf{83.0} & 81.5 \\
\bottomrule
\end{tabular}`;
const samples = {
  pullm: [
    String.raw`\begin{tabular}{lr}
Model & AUC \\
Naive & ${paperCase.printed} \\
\end{tabular}`,
    "Model,AUC\nNaive," + paperCase.summary.values.join("±"),
  ],
  basic: [basic, "Model,Accuracy,F1\nBase,80.0,78.2\nOurs,81.0,81.5"],
  group: [
    String.raw`\begin{tabular}{lrr}
\toprule
Model & \multicolumn{2}{c}{Test} \\
& Accuracy $\uparrow$ & Time $\downarrow$ \\
\midrule
Base & $81.0 \pm 0.3$ & \textbf{12} \\
Ours & $\textbf{83.0 \pm 0.2}$ & 14 \\
\bottomrule
\end{tabular}`,
    "Model,Test/Accuracy,Test/Time\nBase,81±0.3,12\nOurs,80.5±0.4,14",
  ],
  missing: [basic, "Model,Accuracy,F1\nBase,80,78.2"],
  empty: ["", ""],
};
let cells = [],
  revision = 0,
  submitted = 0,
  busy = false,
  ready = false,
  limit = 80;
function clear(message) {
  cells = [];
  label("summary", message);
  $("results").replaceChildren();
  $("save").disabled = $("issues").disabled = $("more").hidden = true;
}
function dirty() {
  revision++;
  $("example").value = "custom";
  $("case").hidden = true;
  $("openCase").hidden = false;
  if (location.hash === "#pullm") history.replaceState(null, "", location.pathname + location.search);
  clear("Inputs changed · Run again to compare");
}
const editors = ["LaTeX table", "CSV results"].map((name, i) => {
  const box = $("editor").content.firstElementChild.cloneNode(true);
  const area = box.querySelector("textarea"),
    gutter = box.querySelector("pre");
  box.querySelector("b").textContent = name;
  area.setAttribute("aria-label", name);
  const file = box.querySelector("input");
  file.accept = i ? ".csv" : ".tex";
  box.querySelector("button").onclick = () => file.click();
  file.onchange = async () => {
    const item = file.files[0];
    file.value = "";
    if (!item) return;
    if (item.size > 2000000) return alert(t("Choose a file up to 2 MB."));
    try {
      area.value = new TextDecoder("utf-8", { fatal: true }).decode(
        await item.arrayBuffer(),
      );
      area.dispatchEvent(new Event("input"));
    } catch {
      alert(t("Could not read this UTF-8 file."));
    }
  };
  area.oninput = () => {
    dirty();
    const count = Math.min(10000, area.value.split("\n", 10000).length);
    gutter.textContent = Array.from({ length: count }, (_, j) => j + 1).join(
      "\n",
    );
  };
  area.onscroll = () => {
    gutter.scrollTop = area.scrollTop;
  };
  $("editors").append(box);
  return area;
});
function jump(area, line) {
  const rows = area.value.split("\n");
  const start = rows.slice(0, line - 1).reduce((n, s) => n + s.length + 1, 0);
  area.focus({ preventScroll: true });
  area.setSelectionRange(start, start + rows[line - 1].length);
  area.scrollTop = (line - 3) * parseFloat(getComputedStyle(area).lineHeight);
  area.scrollIntoView({ block: "nearest" });
}
function grid(labels, cell) {
  const row = document.createElement(cell ? "button" : "div");
  row.className = cell ? "grid" : "grid head";
  for (const label of labels) {
    const span = document.createElement("span");
    span.textContent = cell ? label : t(label);
    row.append(span);
  }
  if (cell) {
    row.firstChild.className = cell.status;
    row.onclick = () => jump(editors[0], cell.line);
    if (cell.csv_line) {
      const csv = document.createElement("button");
      csv.textContent = "CSV " + cell.csv_line;
      csv.onclick = () => jump(editors[1], cell.csv_line);
      row.lastChild.textContent = "TeX " + cell.line;
      const group = document.createElement("div");
      group.className = "pair";
      group.append(row, csv);
      return group;
    }
  }
  return row;
}
function render() {
  const issues = cells.filter((c) => c.status !== "MATCH");
  const view =
    $("issues").getAttribute("aria-pressed") === "true" ? issues : cells;
  $("summary").textContent =
    zh ? "已核对 " + cells.length + " 格 · " + issues.length + " 格待复核" :
    cells.length + (cells.length === 1 ? " cell checked · " : " cells checked · ") + issues.length + " to review";
  const results = $("results");
  results.replaceChildren(
    grid(["Status", "Row", "Metric", "Printed", "CSV value", "Source"]),
  );
  for (const c of view.slice(0, limit)) {
    results.append(
      grid(
        [
          t(c.status.toLowerCase().replace("_", " ")),
          c.row,
          c.metric,
          c.printed,
          c.result || "—",
          "TeX " + c.line,
        ],
        c,
      ),
    );
  }
  if (!view.length)
    results.replaceChildren(
      Object.assign(document.createElement("p"), {
        textContent: t("No issues to review."),
      }),
    );
  $("more").hidden = view.length <= limit;
  $("save").disabled = $("issues").disabled = false;
}
$("more").onclick = () => {
  limit += 80;
  render();
};
$("issues").onclick = () => {
  $("issues").setAttribute(
    "aria-pressed",
    String($("issues").getAttribute("aria-pressed") !== "true"),
  );
  limit = 80;
  render();
};
$("save").onclick = () => download(cells, "rerunlint.json");
function download(data, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
function sample(name) {
  editors.forEach((area, i) => {
    area.value = samples[name][i];
    area.dispatchEvent(new Event("input"));
  });
  $("example").value = name;
  $("percent").checked = false;
  $("issues").setAttribute("aria-pressed", "false");
  $("case").hidden = name !== "pullm";
  $("openCase").hidden = name === "pullm";
  if (name === "pullm") {
    label("stat", "");
    label("explain", "");
    history.replaceState(null, "", "#pullm");
    resetSeeds();
  }
  if (name === "empty") clear("Paste a table and CSV to start");
  else if (ready && !busy) run();
  else clear("Preparing example…");
}
$("example").onchange = (e) => sample(e.target.value);
$("percent").onchange = dirty;
let engine, timer;
function controls() {
  $("run").disabled = busy || !ready;
  label("run", busy
    ? "Checking…"
    : ready
      ? "▶  Run check"
      : "Loading Python…");
  $("example").disabled = busy;
  $("traceMode").disabled = $("labMode").disabled = $("tablesMode").disabled = $("preset").disabled = busy;
  $("assess").disabled = busy || !ready;
  label("assess", busy ? "Checking…" : ready ? "Check rounding" : "Loading Python…");
  for (const el of document.querySelectorAll("#case button")) el.disabled = busy || !ready;
  $("openCase").disabled = busy;
}
function failure() {
  clearTimeout(timer);
  engine.terminate();
  ready = busy = false;
  controls();
  clear("Engine unavailable or timed out. Retry or use the CLI.");
  $("run").disabled = false;
  label("run", "Retry");
  $("assess").disabled = false;
  label("assess", "Retry");
  clearLab("Engine unavailable or timed out. Retry or use the CLI.");
}
function start() {
  controls();
  engine = new Worker("worker.js");
  engine.onerror = failure;
  timer = setTimeout(failure, 90000);
  engine.onmessage = ({ data }) => {
    clearTimeout(timer);
    if (data.failed) return failure();
    if (data.ready) {
      ready = true;
      controls();
      if (!lab.hidden) assess();
      else if ($("atlas").hidden && $("example").value !== "empty") run();
      return;
    }
    busy = false;
    controls();
    if (data.precision) return displayLab(data);
    if (submitted !== revision) return;
    if (data.error) {
      label("stat", "");
      return clear(data.error);
    }
    if (data.reference) {
      editors[1].value = data.reference;
      label("stat", data.stat);
      label("explain", data.explanation);
    }
    cells = data.cells;
    limit = 80;
    render();
  };
}
function run() {
  if (busy) return;
  if (!ready) return start();
  if (editors.some((area) => new Blob([area.value]).size > 2000000))
    return clear("Max 2 MB per input");
  submitted = revision;
  busy = true;
  controls();
  clear("Checking…");
  timer = setTimeout(failure, 15000);
  if (!$("case").hidden) {
    label("stat", "Computing…");
    editors[1].value = "";
    label("explain", "");
  }
  engine.postMessage({
    seeds: $("case").hidden ? null : seedInputs.map(el => el.value),
    published: $("published").getAttribute("aria-pressed") === "true",
    original: paperCase.runs.values,
    summary: paperCase.summary.values,
    tex: editors[0].value,
    data: editors[1].value,
    percent: $("percent").checked,
  });
}
$("run").onclick = run;
document.onkeydown = (e) => {
  if (!$("atlas").hidden) return;
  if ((e.metaKey || e.ctrlKey) && e.key === "Enter") $(lab.hidden ? "run" : "assess").click();
};
const upstream = "https://github.com/kapacc/pullm/blob/" + paperCase.commit + "/";
$("paperLink").href = upstream + "paper/supplement.tex#L" + paperCase.line;
$("summaryLink").href = upstream + paperCase.summary.file + "#L" + paperCase.summary.lines[0];
const seedInputs = paperCase.runs.lines.map((line, i) => {
  const box = document.createElement("div");
  const link = document.createElement("a");
  link.href = upstream + paperCase.runs.file + "#L" + line;
  link.target = "_blank";
  link.rel = "noopener";
  link.textContent = "Seed " + (i + 1) + " ↗";
  const input = document.createElement("input");
  input.inputMode = "decimal";
  input.maxLength = 8;
  input.setAttribute("aria-label", "Seed " + (i + 1) + " AUC");
  input.oninput = () => {
    revision++;
    label("stat", "Edited seeds · Click Run check to recompute");
    label("explain", "");
    editors[1].value = "";
    clear("Seeds changed · Run again to compare");
  };
  box.append(link, input);
  $("seeds").append(box);
  return input;
});
function chooseSource(published) {
  $("published").setAttribute("aria-pressed", String(published));
  $("runs").setAttribute("aria-pressed", String(!published));
  for (const input of seedInputs) input.disabled = published;
}
function resetSeeds() {
  seedInputs.forEach((input, i) => input.value = paperCase.runs.values[i]);
  chooseSource(false);
}
$("openCase").onclick = () => {
  if ($("example").value !== "custom" || confirm(t("Replace the current inputs with the public example?"))) sample("pullm");
};
$("reset").onclick = () => { resetSeeds(); run(); };
$("runs").onclick = () => { chooseSource(false); run(); };
$("published").onclick = () => { chooseSource(true); run(); };
const messages = new Map();
function label(id, text) {
  messages.set(id, text);
  $(id).textContent = t(text);
}
const translateStatic = bindInterface();
$("lang").onclick = () => {
  zh = !zh;
  const language = zh ? "zh" : "en";
  try { localStorage.setItem("rerunlint-language", language); } catch {}
  const url = new URL(location.href);
  url.searchParams.set("lang", language);
  history.replaceState(null, "", url);
  translateStatic();
  for (const [id, text] of messages) $(id).textContent = t(text);
  if (cells.length) render();
  if (!$("atlas").hidden) traceView.refresh();
};
translateStatic();
sample(location.hash === "#pullm" ? "pullm" : "basic");
const traceView = initTrace();
initLab();
start();
