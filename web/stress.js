// SPDX-License-Identifier: Apache-2.0
const $ = (id) => document.getElementById(id);
const url = new URL(location.href);
let language = url.searchParams.get("lang");
try {
  language ||= localStorage.getItem("rerunlint-language");
} catch {}
let zh = language ? language === "zh" : navigator.language.startsWith("zh");
const tr = (en, cn) => (zh ? cn : en);
const strings = [...document.querySelectorAll("[data-zh]")].map((el) => [el, el.textContent]);
let ready = false,
  failed = false,
  pending = false,
  serial = 0,
  timer,
  uploadToken = 0;
let source = "",
  text = sampleCSV,
  base = initialBoard,
  report = base,
  expanded = false;
let mode = "macro",
  weights = {},
  omit = [],
  lower = false;
const worker = new Worker("stress-worker.js");
const el = (tag, value, cls = "") => {
  const node = document.createElement(tag);
  node.textContent = value;
  node.className = cls;
  return node;
};
function status(error = "") {
  $("state").className = error ? "error" : "";
  $("state").textContent =
    error ||
    (failed
      ? tr("Engine unavailable · Reload", "计算引擎不可用，请刷新")
      : !ready
        ? tr("Starting local engine…", "正在启动本地引擎…")
        : pending
          ? tr("Recomputing…", "重算中…")
          : tr("● Computed locally", "● 本地计算"));
  for (const key of ["share", "json", "picture", "md", "apply"])
    $(key).disabled = pending || failed || !report;
  $("share").hidden = !!source;
  $("upload").disabled = !ready;
  for (const key of ["direction", "macro", "task", "restore", "more"]) {
    $(key).disabled = !report || (key === "restore" && !omit.length);
  }
  $("sliders").inert = !report;
}
function compute(delay = 0) {
  serial++;
  pending = true;
  clearTimeout(timer);
  status();
  if (!ready) return;
  timer = setTimeout(
    () => worker.postMessage({ id: serial, args: { text, mode, weights, omit, lower } }),
    delay,
  );
}
worker.onerror = () => {
  failed = true;
  status();
};
worker.onmessage = ({ data }) => {
  if (data.failed) {
    failed = true;
    status();
    return;
  }
  if (data.ready) {
    ready = true;
    if (pending) compute();
    else status();
    return;
  }
  if (data.id !== serial) return;
  pending = false;
  if (data.result.error) {
    const error = data.result.error;
    loadDemo(false);
    status(
      tr(error + " · Demo restored", "输入无效，已恢复示例。请检查列名、缺失值、重复项和数量限制。"),
    );
    return;
  }
  report = data.result;
  if (!base) base = report;
  render();
};
function loadDemo(shared) {
  serial++;
  uploadToken++;
  clearTimeout(timer);
  source = "";
  text = sampleCSV;
  report = base = initialBoard;
  mode = "macro";
  weights = {};
  omit = [];
  lower = false;
  pending = false;
  expanded = false;
  if (shared && location.hash.startsWith("#scenario=")) {
    try {
      const s = JSON.parse(decodeURIComponent(location.hash.slice(10)));
      if (
        !["macro", "task"].includes(s.mode) ||
        typeof s.lower !== "boolean" ||
        !Array.isArray(s.omit) ||
        !s.omit.every((t) => base.columns.includes(t)) ||
        !s.weights ||
        Array.isArray(s.weights) ||
        typeof s.weights !== "object" ||
        !Object.entries(s.weights).every(
          ([k, w]) => Object.hasOwn(base.weights, k) && Number.isInteger(w) && w > 0 && w <= 100,
        )
      )
        throw Error();
      ({ mode, weights, omit, lower } = s);
      compute();
    } catch {
      mode = "macro";
      weights = {};
      omit = [];
      lower = false;
    }
  }
  render();
}
function address() {
  const u = new URL(location.href);
  u.hash =
    source || (!omit.length && !Object.keys(weights).length && !lower && mode === "macro")
      ? ""
      : "scenario=" + encodeURIComponent(JSON.stringify({ mode, weights, omit, lower }));
  history.replaceState(null, "", u);
}
function render() {
  const r = report;
  if (!r) return;
  $("source").textContent =
    source || tr("Embedder’s Dilemma · 12205e1 snapshot", "Embedder’s Dilemma · 历史快照 12205e1");
  $("origin").hidden = !!source;
  $("demo").hidden = !source;
  $("shape").textContent = tr(
    r.ranking.length + " models · " + r.tasks.length + " tasks",
    r.ranking.length + " 个模型 · " + r.tasks.length + " 个任务",
  );
  $("winner").textContent = r.winners.join(" / ");
  const before = Object.fromEntries(base.ranking.map((x) => [x.model, x.rank]));
  $("changed").textContent =
    r.ranking.filter((x) => before[x.model] !== x.rank).length + " / " + r.ranking.length;
  $("flips").textContent = r.loo.filter((x) => x.displaced).length + " / " + r.loo.length;
  $("direction").value = lower ? "min" : "max";
  $("ranking").replaceChildren();
  const lo = r.ranking.at(-1).score,
    hi = r.ranking[0].score;
  for (const row of r.ranking.slice(0, expanded ? undefined : 7)) {
    const delta = before[row.model] - row.rank;
    const line = el("div", "", "rank" + (row.rank === 1 ? " lead" : ""));
    const bar = el("div", row.score.toFixed(4), "track");
    const fill = el("i", "");
    fill.style.width = (lo === hi ? 100 : 12 + (88 * (row.score - lo)) / (hi - lo)) + "%";
    bar.append(fill);
    const name = el("b", row.model);
    name.title = row.model;
    line.append(
      el("span", row.rank),
      name,
      bar,
      el(
        "span",
        delta ? (delta > 0 ? "↑" : "↓") + Math.abs(delta) : "–",
        delta > 0 ? "up" : delta < 0 ? "down" : "",
      ),
      el("span", row.rank_range.join("–")),
    );
    $("ranking").append(line);
  }
  $("more").hidden = r.ranking.length <= 7;
  $("more").textContent = expanded ? tr("Top 7", "收起") : tr("All models", "全部模型") + " ↓";
  $("legend").textContent = tr(
    "95% rank range · 400 paired task resamples",
    "95% 名次区间 · 400 次配对任务重采样",
  );
  const min = r.minimum;
  $("apply").hidden = !min;
  $("headline").textContent = min
    ? tr(
        "Remove " + min.count + " · " + min.ranking[0].model + " leads",
        "移除 " + min.count + " 项，" + min.ranking[0].model + " 领先",
      )
    : r.winners.length > 1
      ? tr("Tied for first", "榜首并列")
      : tr("No strict reversal", "无法严格反超");
  $("story").textContent = min
    ? tr("Drop ", "移除 ") +
      min.tasks.join(", ") +
      tr(". Keep at least one task in each group.", "。每组至少保留一个任务。")
    : tr(
        "Search requires a unique winner and preserves each active group.",
        "搜索要求榜首唯一，且每组至少保留一项。",
      );
  for (const key of ["macro", "task"]) $(key).setAttribute("aria-pressed", String(mode === key));
  const sum = Object.values(r.weights).reduce((a, b) => a + b, 0);
  const controls = $("sliders");
  controls.replaceChildren();
  if (Object.keys(r.weights).length > 1)
    for (const [key, w] of Object.entries(r.weights)) {
      const label = el("label", key);
      const input = el("input", "");
      input.type = "range";
      input.min = 1;
      input.max = 100;
      input.value = Object.hasOwn(weights, key) ? w : 20;
      const out = el("output", ((100 * w) / sum).toFixed(1) + "%");
      input.oninput = () => {
        const all = [...controls.querySelectorAll("input")];
        weights = Object.fromEntries(all.map((x, i) => [Object.keys(r.weights)[i], +x.value]));
        const total = all.reduce((a, b) => a + Number(b.value), 0);
        all.forEach((x) => (x.nextSibling.textContent = ((100 * x.value) / total).toFixed(1) + "%"));
        compute(250);
      };
      label.append(input, out);
      controls.append(label);
    }
  const t = r.tie_threshold;
  $("distance").textContent = t
    ? tr("Move ", "转移 ") +
      (100 * t.distance).toFixed(2) +
      tr("% of total group weight to tie with ", "% 的总权重即可与 ") +
      t.challenger +
      tr(" at the closest boundary.", " 追平。")
    : tr(
        "No group-weight reversal under this rule. Try dropping tasks below.",
        "当前规则下无分组权重反转示例，可在下方尝试移除任务。",
      );
  $("omitted").textContent = omit.length
    ? tr("Removed · ", "已移除 · ") + omit.join(", ")
    : tr(
        "Select a task to remove it. Amber marks a strict change at the top.",
        "点击移除任务。橙色表示原榜首被严格反超。",
      );
  $("restore").disabled = !omit.length;
  $("influence").replaceChildren();
  for (const x of [...r.loo].sort((a, b) => b.margin - a.margin)) {
    const b = el(
      "button",
      "− " + x.task + (x.displaced ? " → " + x.winners.join(" / ") : ""),
      x.displaced ? "flip" : "",
    );
    b.onclick = () => {
      if (!pending) {
        omit.push(x.task);
        compute();
      }
    };
    $("influence").append(b);
  }
  $("point").textContent = "";
  $("heatmap").replaceChildren();
  if (document.querySelector("details").open) heat();
  if (!pending) address();
  status();
}
function heat() {
  const table = el("table", "");
  const rows = report.ranking.map(({ model }) => {
    const row = el("tr", "");
    row.append(el("th", model));
    table.append(row);
    return row;
  });
  for (const task of report.tasks) {
    const k = report.columns.indexOf(task);
    const scores = report.ranking.map((r) => report.matrix[r.model][k]);
    const min = Math.min(...scores),
      max = Math.max(...scores);
    scores.forEach((v, i) => {
      const td = el("td", ""),
        b = el("button", "");
      b.title = report.ranking[i].model + " · " + task + " · " + v;
      b.setAttribute("aria-label", b.title);
      b.style.background =
        "rgba(83,65,210," + (0.1 + (0.9 * (lower ? max - v : v - min)) / (max - min || 1)) + ")";
      b.onclick = b.onfocus = () => {
        $("point").textContent = b.title;
      };
      td.append(b);
      rows[i].append(td);
    });
  }
  $("heatmap").replaceChildren(table);
}
function translate() {
  document.documentElement.lang = zh ? "zh-CN" : "en";
  document.title = tr("RerunLint · Stress-test your leaderboard", "RerunLint · 科研结论压力测试");
  for (const [node, en] of strings) node.textContent = zh ? node.dataset.zh : en;
  $("lang").textContent = zh ? "English" : "中文";
  for (const a of document.querySelectorAll("nav a:not(.utility a)")) {
    const u = new URL(a.href);
    u.searchParams.set("lang", zh ? "zh" : "en");
    a.href = u;
  }
  render();
}
$("lang").onclick = () => {
  zh = !zh;
  const u = new URL(location.href);
  u.searchParams.set("lang", zh ? "zh" : "en");
  history.replaceState(null, "", u);
  try {
    localStorage.setItem("rerunlint-language", zh ? "zh" : "en");
  } catch {}
  translate();
};
$("upload").onchange = async (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f) return;
  const token = ++uploadToken;
  if (f.size > 1000000) {
    status(tr("Maximum 1 MB", "文件不能超过 1 MB"));
    return;
  }
  const raw = await f.text();
  if (token !== uploadToken) return;
  text = raw;
  source = f.name;
  base = null;
  report = null;
  expanded = false;
  mode = "macro";
  lower = false;
  weights = {};
  omit = [];
  address();
  compute();
};
$("demo").onclick = () => loadDemo(false);
$("reset").onclick = () => {
  if (!base) return;
  serial++;
  clearTimeout(timer);
  pending = false;
  weights = {};
  mode = "macro";
  omit = [];
  lower = false;
  report = base;
  render();
};
$("direction").onchange = (e) => {
  lower = e.target.value === "min";
  compute();
};
for (const key of ["macro", "task"])
  $(key).onclick = () => {
    mode = key;
    weights = {};
    omit = [];
    compute();
  };
$("apply").onclick = () => {
  omit.push(...report.minimum.tasks);
  compute();
};
$("restore").onclick = () => {
  omit = [];
  compute();
};
$("more").onclick = () => {
  expanded = !expanded;
  render();
};
document.querySelector("details").ontoggle = (e) => {
  if (e.target.open && report) heat();
};
$("share").onclick = async () => {
  try {
    await navigator.clipboard.writeText(location.href);
    $("state").textContent = tr("Link copied", "已复制链接");
  } catch {
    $("state").textContent = tr("Copy the address bar", "请复制地址栏");
  }
};
function download(blob, ext) {
  const a = el("a", "");
  a.href = URL.createObjectURL(blob);
  a.download = "rerunlint." + ext;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
$("json").onclick = () => download(new Blob([JSON.stringify(report, null, 2)]), "json");
$("md").onclick = () => {
  const lines = [
    tr("Leaderboard", "排行榜"),
    report.sha256,
    JSON.stringify(report.weights),
    tr("Removed ", "已移除 ") + JSON.stringify(omit),
    tr("Minimum reversal ", "最小反例 ") + JSON.stringify(report.minimum?.tasks || null),
    ...report.ranking.map((r) => [r.rank, r.model, r.score, r.rank_range.join("–")].join("   ")),
  ];
  download(new Blob([lines.map((s) => "    " + s).join("\n")]), "md");
};
$("picture").onclick = () => {
  const c = el("canvas", "");
  c.width = 1200;
  c.height = 690;
  const g = c.getContext("2d");
  g.fillStyle = "#211b50";
  g.fillRect(0, 0, 1200, 690);
  g.fillStyle = "white";
  g.font = "bold 38px sans-serif";
  g.fillText("RerunLint   /   " + $("source").textContent, 54, 70, 1080);
  g.font = "bold 46px sans-serif";
  g.fillText($("headline").textContent, 54, 157, 1080);
  g.font = "24px sans-serif";
  g.fillText($("story").textContent, 54, 206, 1080);
  report.ranking.slice(0, 5).forEach((r, i) => {
    g.fillStyle = i ? "#dedafc" : "#9cf3df";
    g.fillText(r.rank + "     " + r.model, 54, 290 + i * 58, 855);
    g.fillText(r.score.toFixed(5), 985, 290 + i * 58);
  });
  g.fillStyle = "white";
  g.font = "20px sans-serif";
  g.fillText(
    [
      mode,
      lower ? "↓" : "↑",
      report.tasks.length + tr(" tasks", " 项任务"),
      JSON.stringify(report.weights),
    ].join(" · "),
    54,
    602,
    1090,
  );
  g.fillText("github.com/ernestoleo777-dotcom/RerunLint · " + report.sha256.slice(0, 12), 54, 650);
  c.toBlob((blob) => download(blob, "png"));
};
loadDemo(true);
translate();
