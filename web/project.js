// SPDX-License-Identifier: Apache-2.0
const $ = (id) => document.getElementById(id);
const url = new URL(location.href);
let pref = url.searchParams.get("lang");
try {
  pref ||= localStorage.getItem("rerunlint-language");
} catch {}
let zh = pref ? pref === "zh" : navigator.language.startsWith("zh");
const tr = (en, cn) => (zh ? cn : en);
const labels = [...document.querySelectorAll("[data-zh]")].map((node) => [node, node.textContent]);
const worker = new Worker("project-worker.js");
let items = sample,
  current = demoReport,
  selected = demoReport.report.cells.find((c) => c.status !== "MATCH"),
  filter = false,
  ready = false,
  error = false,
  failed = false;
let serial = 0,
  results = "",
  preview = {},
  loading = false;
function node(tag, text) {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
}
function download(name, source) {
  const a = node("a", "");
  a.href = URL.createObjectURL(new Blob([source], { type: "application/octet-stream" }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
function render() {
  for (const [el, en] of labels) el.textContent = zh ? el.dataset.zh : en;
  document.documentElement.lang = zh ? "zh-CN" : "en";
  document.title = tr("RerunLint · Check your paper", "RerunLint · 论文自动核对");
  for (const a of document.querySelectorAll("nav a:not(.utility a)")) {
    const link = new URL(a.href);
    link.searchParams.set("lang", zh ? "zh" : "en");
    a.href = link;
  }
  $("lang").textContent = tr("中文", "English");
  $("workspace").hidden = $("exports").hidden = !current;
  $("results").disabled = !current;
  $("source").textContent = Object.keys(preview).length
    ? tr("Copy preview", "副本预览")
    : items === sample
      ? tr("Sample project", "示例项目")
      : tr("Local project", "本地项目");
  $("state").textContent = failed
    ? tr("Engine unavailable · Reload", "引擎不可用，请刷新")
    : error
      ? tr("Check inputs", "请检查输入")
      : !ready
        ? tr("Starting local engine…", "正在启动本地引擎…")
        : !current
          ? tr("Checking…", "核对中…")
          : tr("● Checked locally", "● 本地核对完成");
  $("issue").textContent = error
    ? tr(
        "Choose UTF-8 LaTeX tables and CSV results. Up to 100 files, 2 MB each and 10 MB total. Check ZIP and duplicate paths.",
        "请选择 UTF-8 的 LaTeX 表格和 CSV。最多 100 个文件，单个 2 MB、共 10 MB，请检查 ZIP 及重名路径。",
      )
    : "";
  $("results").replaceChildren(new Option(tr("Auto-detect", "自动识别"), ""));
  if (!current) return;
  const {
    report: { cells, issues, code },
    copies,
    sources,
  } = current;
  for (const n of sources) $("results").add(new Option(n, n));
  $("results").value = results;
  if (code === 2)
    $("issue").textContent =
      tr(
        "Incomplete · Select a CSV for overlapping runs. ∅ means no matching labels. ",
        "核对不完整 · 多个来源重叠时请选择 CSV。∅ 表示未匹配标签。 ",
      ) + issues.join(" · ");
  const review = cells.filter((c) => c.status !== "MATCH");
  $("stats").replaceChildren();
  for (const [label, count] of [
    [tr("Cells", "单元格"), cells.length],
    [tr("Matched", "一致"), cells.length - review.length],
    [tr("Review", "待复核"), review.length],
  ]) {
    const block = node("div", "");
    block.append(node("small", label), node("strong", count));
    $("stats").append(block);
  }
  $("filter").textContent = filter ? tr("Show all", "显示全部") : tr("Review only", "只看问题");
  $("filter").disabled = !review.length;
  const list = filter ? review : cells;
  $("rows").replaceChildren();
  $("trace").hidden = !selected;
  const names = {
    MATCH: tr("Match", "一致"),
    MISMATCH: tr("Drift", "不一致"),
    UNRESOLVED: tr("Unknown", "未解析"),
    WRONG_BOLD: tr("Bold", "加粗错误"),
  };
  for (const c of list) {
    const b = node("button", "");
    b.className = "entry" + (c.status === "MATCH" ? "" : " review");
    b.setAttribute("aria-pressed", String(c === selected));
    for (const value of [c.row + " / " + c.metric, c.printed, c.result || "—", names[c.status]])
      b.append(node("span", value));
    b.onclick = () => {
      selected = c;
      $("rows").querySelector('[aria-pressed="true"]')?.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-pressed", "true");
      trace();
      if (matchMedia("(max-width:940px)").matches) $("trace").scrollIntoView({ block: "nearest" });
    };
    $("rows").append(b);
  }
  if (selected) trace();
}
function trace() {
  const c = selected;
  $("metric").textContent = c.row + " / " + c.metric;
  $("pair").replaceChildren();
  $("pair").className = c.status === "MATCH" ? "same" : "";
  for (const [path, line, value] of [
    [c.paper, c.line, c.printed],
    [c.csv, c.csv_line, c.result],
  ]) {
    const div = node("div", path + ":" + (line || "—"));
    div.append(node("b", value || "—"));
    $("pair").append(div);
  }
  const fixes = current.report.cells.filter((x) => x.paper === c.paper && x.replacement);
  $("reason").textContent = c.replacement
    ? tr("Rechecked change · ", "副本已复核 · ") + c.printed + " → " + c.replacement
    : c.status === "MATCH"
      ? tr("Matches at printed precision.", "按论文精度核对一致。")
      : tr("Review manually. No automatic edit for this cell.", "请手动复核，本格不自动修改。");
  $("copy").hidden = !fixes.length;
  $("copy").textContent = tr("Save .tex copy", "下载 .tex 副本") + " (" + fixes.length + ") ↓";
  $("copy").onclick = () => download("checked-" + c.paper.split("/").pop(), current.copies[c.paper]);
  $("preview").hidden = !Object.keys(current.copies).length && !Object.keys(preview).length;
  $("preview").textContent = Object.keys(preview).length
    ? tr("Back to original", "返回原稿")
    : tr("Recheck all copies →", "重新核对全部副本 →");
}
function run() {
  serial++;
  error = false;
  current = null;
  filter = false;
  render();
  if (ready && !loading) worker.postMessage({ items, id: serial, results, preview });
}
worker.onerror = () => {
  failed = true;
  render();
};
worker.onmessage = ({ data }) => {
  if (data.ready) {
    ready = true;
    if (!loading && !error && !current) run();
    else render();
    return;
  }
  if (data.failed) {
    failed = true;
    render();
    return;
  }
  if (data.id !== serial) return;
  current = data.result;
  error = data.error;
  if (current)
    selected = current.report.cells.find((c) => c.status !== "MATCH") || current.report.cells[0];
  render();
};
async function openFiles(files, folder) {
  if (!files.length) return;
  const token = ++serial;
  current = null;
  loading = true;
  error = false;
  items = [];
  results = "";
  preview = {};
  render();
  try {
    const list = [];
    let total = 0;
    for (const f of files) {
      const path = folder ? f.webkitRelativePath.split("/").slice(1).join("/") : f.name;
      if (folder && /(^|\/)(\.|(?:node_modules|build|dist|venv|__pycache__|__MACOSX)\/)/.test(path))
        continue;
      if (!/\.(tex|csv)$/i.test(path) && (folder || !path.toLowerCase().endsWith(".zip"))) continue;
      total += f.size;
      if (list.length >= 100 || total > 20000000 || (!/\.zip$/i.test(path) && f.size > 2000000))
        throw Error();
      const encoded = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1]);
        reader.onerror = reject;
        reader.readAsDataURL(f);
      });
      if (token !== serial) return;
      list.push([path, encoded]);
    }
    items = list;
    loading = false;
    run();
  } catch {
    if (token === serial) {
      error = true;
      loading = false;
      render();
    }
  }
}
for (const [button, input] of [
  ["open", "folder"],
  ["pick", "files"],
]) {
  $(button).onclick = () => $(input).click();
  $(input).onchange = (e) => {
    openFiles([...e.target.files], input === "folder");
    e.target.value = "";
  };
}
document.ondragover = (e) => e.preventDefault();
document.ondrop = (e) => {
  e.preventDefault();
  openFiles([...e.dataTransfer.files], false);
};
$("lang").onclick = () => {
  zh = !zh;
  url.searchParams.set("lang", zh ? "zh" : "en");
  try {
    localStorage.setItem("rerunlint-language", zh ? "zh" : "en");
  } catch {}
  history.replaceState(null, "", url);
  render();
};
$("reset").onclick = () => {
  items = sample;
  results = "";
  preview = {};
  loading = false;
  run();
};
$("filter").onclick = () => {
  filter = !filter;
  if (filter) selected = current.report.cells.find((c) => c.status !== "MATCH");
  render();
};
$("results").onchange = (e) => {
  results = e.target.value;
  preview = {};
  run();
};
$("preview").onclick = () => {
  preview = Object.keys(preview).length ? {} : current.copies;
  run();
};
$("html").onclick = () => download("rerunlint.html", zh ? current.zh : current.en);
$("markdown").onclick = () => download("rerunlint.md", zh ? current.cn : current.markdown);
$("json").onclick = () => download("rerunlint.json", JSON.stringify(current.report, null, 2));
render();
