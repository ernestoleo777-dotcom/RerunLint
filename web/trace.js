// SPDX-License-Identifier: Apache-2.0
function initTrace() {
  const {files, refs, cases} = evidenceIndex;
  const tr = (en, cn) => zh ? cn : en;
  const sources = {
    "pullm/runs": ["PULLM · runs", "PULLM · 逐次记录"],
    "pullm/summary": ["PULLM · summary", "PULLM · 作者汇总"],
    "world-models/runs": ["World Models · seeds", "World Models · 种子"],
    "embedders-dilemma/tasks": ["Embedder’s Dilemma · tasks", "Embedder’s Dilemma · 任务"],
    "crc/seeds": ["CRC-GAD · seeds", "CRC-GAD · 种子"],
    "copula/summary": ["Copula · summary", "Copula · 作者汇总"],
  };
  const states = {
    MATCH: ["Match", "一致"], MISMATCH: ["Different", "有差异"], UNRESOLVED: ["Unresolved", "无法判定"],
  };
  const methods = {
    population: ["5 seeds · Mean ± population SD", "5 个种子 · 均值 ± 总体标准差"],
    max_abs: ["Maximum absolute gap across 5 seeds and 4 levels", "5 个种子、4 个水平的最大绝对偏差"],
    sample: ["10 saved scores · Mean ± sample SD", "10 次已舍入成绩 · 均值 ± 样本标准差"],
    summary: ["Author summary only · No run-level recomputation", "仅核对作者汇总，未从逐次记录重算"],
    unavailable: ["Unavailable · Missing or NaN values are never counted as matches.", "源字段缺失或为 NaN，未计作匹配。"],
    macro: ["Unweighted mean of 5 category means × 100", "5 个类别均值的等权平均 × 100"],
    percent: ["Mean across tasks × 100", "各任务均值 × 100"],
    hedges: ["Hedges’ g · Two groups of 5, pooled SD and correction 28/31", "Hedges’ g · 两组各 5 次，合并标准差，校正系数 28/31"],
    welch: ["Two-sided Welch test · Two groups of 5", "双侧 Welch 检验 · 两组各 5 次"],
    count: ["Group sizes · Slash-separated counts need manual review.", "分组样本量 · 斜线分隔的计数需人工核对。"],
  };
  const rows = Object.entries(cases).map(([uid, data]) => {
    const [dataset, table, line, row, metric, printed, value, status, operation, inputs, precision] = data;
    const cut = uid.lastIndexOf("/");
    const route = uid.slice(0, cut), anchor = uid.slice(cut + 1);
    const search = [route, dataset, table, row, metric, printed, ...inputs.map(i => {
      const [,path,l,field] = refs[i];
      return path + (l ? "#L" + l : "") + " " + field;
    })].join(" ").toLowerCase();
    return {uid, route, anchor, dataset, table, line, row, metric, printed, value, status, operation, inputs, precision, search};
  });
  const project = $("project"), dataset = $("dataset"), outcome = $("outcome"), query = $("query");
  const perPage = 6;
  let selected = location.hash.startsWith("#evidence/") ? location.hash.slice(10) : "";
  const name = r => tr(...sources[r.route]);
  function node(tag, text, cls = "") {
    const el = document.createElement(tag);
    el.textContent = text;
    el.className = cls;
    return el;
  }
  function button(text, fn) {
    const b = node("button", text);
    b.onclick = fn;
    return b;
  }
  function link(text, href) {
    const a = node("a", text + " ↗");
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener";
    return a;
  }
  function options(select, label, pairs) {
    const prev = select.value;
    select.replaceChildren(new Option(label, ""), ...pairs.map(([k,v]) => new Option(v,k)));
    if (pairs.some(([k]) => k === prev)) select.value = prev;
  }
  function show(r) {
    const panel = $("detail");
    panel.replaceChildren();
    const hash = "#evidence" + (r ? "/" + r.uid : "");
    history.replaceState(null, "", location.pathname + location.search + hash);
    if (!r) {
      panel.append(node("h2", tr("No matching evidence", "没有符合条件的证据")));
      return;
    }
    const meta = files[r.route];
    const base = "https://github.com/" + meta.repo + "/blob/" + meta.commit + "/";
    const texURL = base + meta.tex + "#L" + r.line;
    const inputs = r.inputs.map(i => {
      const [,file,line,field] = refs[i];
      return {file,line,field,sha256:meta.sha256[file],url:base + file + (line ? "#L" + line : "")};
    });
    const top = node("div", "", "answer-top");
    const exportCase = () => {
      const {search, inputs: ids, ...claim} = r;
      download({claim, inputs, commit:meta.commit, tex:texURL, sha256:meta.sha256[meta.tex]}, "rerunlint-trace.json");
    };
    const copy = button(tr("Copy link", "复制链接"), async () => {
      try {
        await navigator.clipboard.writeText(location.href);
        copy.textContent = tr("Copied", "已复制");
      } catch { copy.textContent = tr("Copy address bar", "请复制地址栏"); }
    });
    top.append(node("b", name(r)), copy, button("↓ JSON", exportCase));
    const pair = node("div", "", "trace-values");
    for (const [key,val] of [[tr("Printed", "论文值"), r.printed.replaceAll("$\\pm$", " ± ")],
                              [tr("Reference", "参考值"), r.value.replace(/(\.\d*?[1-9])0+(?=±|$)/g, "$1").replace("±"," ± ") || "—"]]) {
      const box = node("div", "");
      box.append(node("small", key), node("code", val));
      pair.append(box);
    }
    panel.append(top, node("h2", [...new Set([r.dataset,r.row,r.metric])].join(" · ")), pair,
      node("b",tr(...states[r.status]),r.status), node("p",tr(...methods[r.operation])));
    if (r.precision === "COMPATIBLE") panel.append(node("p", tr(
      "Rounding can explain the difference. The original precision is unknown.",
      "舍入可以解释这处差异，实际原因仍需原始精度数据确认。")));
    const other = rows.find(x => x.anchor === r.anchor && x.uid !== r.uid);
    if (other) panel.append(button(tr("Same cell · ", "同一格 · ") + name(other) + " →", () => reset(other.uid)));
    panel.append(node("h3",tr("Paper source", "论文出处")), link(r.table + " · L" + r.line, texURL),
      node("h3",tr("Evidence", "证据记录") + " · " + inputs.length),
      node("code", inputs[0].file + " · " + meta.commit.slice(0,8)));
    const list = node("div","","source-list");
    for (const input of inputs) {
      const loc = input.line ? "L" + input.line : input.file.split("/").slice(1,3).join("/");
      list.append(link(loc + " · " + input.field,input.url));
    }
    panel.append(list);
  }
  function reset(uid = "") {
    project.value = dataset.value = outcome.value = query.value = "";
    selected = uid;
    refresh();
  }
  function refresh() {
    options(project,tr("All sources","全部来源"),Object.entries(sources).map(([k,v]) => [k,tr(...v)]));
    options(outcome,tr("All results","全部结果"),Object.entries(states).map(([k,v]) => [k,tr(...v)]));
    query.placeholder = tr("Model or file#L12","模型或文件名#L12");
    const scope = rows.filter(r => !project.value || project.value === r.route);
    const groups = [...new Set(scope.map(r => r.dataset))].sort();
    options(dataset,tr("All groups","全部分组"),groups.map(x => [x,x]));
    const terms = query.value.toLowerCase().trim().split(/\s+/);
    const matches = scope.filter(r => (!dataset.value || r.dataset === dataset.value)
      && (!outcome.value || r.status === outcome.value) && terms.every(term =>
        r.search.includes(/#l\d+$/.test(term) ? term + " " : term)));
    const count = new Set(matches.map(r => r.anchor)).size;
    $("totals").textContent = zh ? count + " 格 · " + matches.length + " 次比较"
      : count + " cells · " + matches.length + " checks";
    const current = selected ? matches.find(r => r.uid === selected) : matches[0];
    if (current) selected = current.uid;
    const page = Math.floor(Math.max(0, matches.indexOf(current)) / perPage);
    const start = page * perPage;
    const pick = r => {selected = r.uid; refresh();};
    const list = $("routes");
    list.replaceChildren();
    for (const r of matches.slice(start,start + perPage)) {
      const b = button("", () => pick(r));
      b.setAttribute("aria-pressed",String(r === current));
      b.append(node("small",name(r) + " · " + r.dataset),node("b",r.row + " · " + r.metric),
        node("span",tr(...states[r.status]),r.status));
      list.append(b);
    }
    $("pageNo").textContent = (matches.length ? page+1 : 0) + " / " + Math.ceil(matches.length / perPage);
    $("prev").disabled = !page;
    $("next").disabled = start + perPage >= matches.length;
    $("prev").onclick = () => pick(matches[start - perPage]);
    $("next").onclick = () => pick(matches[start + perPage]);
    show(current);
  }
  $("resetTrace").onclick = () => reset();
  for (const el of [project,dataset,outcome,query]) el.oninput = () => {
    if (el === project) dataset.value = "";
    selected = "";
    refresh();
  };
  return {refresh, reset};
}
