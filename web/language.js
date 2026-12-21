// SPDX-License-Identifier: Apache-2.0
// Translate interface strings only. Editor contents and reports retain source values.
const chinese = {
  "Scan project":"扫描项目",
  "Stress test":"压力测试",
  "Evidence":"证据溯源",
  "Trace a paper number":"追溯论文里的数字",
  ".":"。",
  "Five public projects · Follow a table cell back to its sources.":"五个公开项目 · 从表格单元格追溯到实验记录或作者汇总。",
  "Evidence source":"证据来源",
  "Dataset or group":"数据集或分组",
  "Comparison result":"比较结果",
  "Search evidence":"搜索证据",
  "Reset filters":"重置筛选",
  "Table checker":"表格核对",
  "Rounding lab":"舍入实验室",
  "Could it be rounding":"差异能用舍入解释吗",
  "?":"？",
  "Test the printed mean and sample SD together, using the same runs.":"用同一组实验记录，判断论文中的均值和样本标准差能否同时成立。",
  "Choose rounding example":"选择舍入示例",
  "PULLM · 10 runs":"PULLM · 十次实验",
  "Matching example":"直接匹配示例",
  "Altered SD · control":"修改标准差 · 对照组",
  "Rounded scores":"已舍入的逐次成绩",
  "Paste 2–64 values from 0 to 1, separated by commas or spaces.":"输入 2 至 64 个介于 0 和 1 之间的成绩，用逗号或空格分隔。",
  "Mean":"均值",
  "Sample SD":"样本标准差",
  "Decimals":"小数位数",
  "Equal weights · Common decimal precision · Half-up rounding":"各次权重相同 · 统一小数位数 · 四舍五入",
  "Possible SD bounds":"样本标准差上下界",
  "Printed SD interval":"论文标准差对应的舍入区间",
  "Shared scale · Bounds conditioned on the printed mean":"两条使用相同刻度，已考虑论文均值的约束",
  "Inspect one compatible set of scores":"展开一组可行的高精度示例",
  "Illustrative only. These are not recovered measurements.":"仅用于说明数学上的可行性，不能视为恢复的原始数据。",
  "Method, assumptions & validation ↗":"方法、假设和验证 ↗",
  "PULLM source ↗":"PULLM 原文 ↗",
  "Check rounding":"检查舍入影响",
  "Direct match":"直接匹配",
  "The saved scores already reproduce both printed values.":"保存的成绩可以直接复现两个论文数值。",
  "Rounding is possible":"舍入可以解释差异",
  "One set of scores rounds to all your inputs and reproduces both statistics. This does not establish what actually happened.":"找到一组高精度示例，舍入后符合每次成绩，也能复现这两个统计量。实际原因仍需原始数据确认。",
  "Rounding alone is insufficient":"仅靠舍入无法解释",
  "The printed mean is unreachable. Check units, weights and which runs were included.":"无法得到论文中的均值，请检查单位、权重和参与计算的实验记录。",
  "The SD is outside the range allowed by the printed mean. Check the aggregation and SD convention.":"标准差超出论文均值允许的范围，请核对聚合方式和标准差定义。",
  "Inconclusive":"无法判定",
  "Bounds alone cannot confirm a match. Request more precise scores.":"仅凭边界不能确认可行性，需要更高精度的成绩。",
  "Check inputs":"请检查输入",
  "Use 2–64 scores and 1–6 decimal places.":"请输入 2 至 64 个成绩，小数位数应在 1 至 6 之间。",
  "Use scores, mean and SD from 0 to 1 at the selected precision.":"请按所选小数位数输入成绩、均值和标准差，范围为 0 至 1。",
  ".":"。",
  "Guide ↗":"指南 ↗",
  "Check your table":"核对论文表格",
  "Compare LaTeX with your latest CSV. Select a finding to jump to the source.":"对照最新 CSV 检查 LaTeX 表格。点击结果可跳转到对应源码行。",
  "Load example":"加载示例",
  "Example · Stale result":"示例 · 过期数值",
  "Example · Mean ± SD":"示例 · 均值 ± 标准差",
  "Example · Missing row":"示例 · 缺少数据行",
  "Real paper · PULLM":"真实论文 · PULLM",
  "Clear both editors":"清空两个编辑框",
  "Custom inputs":"自定义输入",
  "Explore a real paper · One number, ten seeds →":"复验真实论文 · 一个数字，十次实验 →",
  "PULLM case study":"PULLM 复验案例",
  "PULLM · ISAP corpus · Naive AUC at 0.2":"PULLM · ISAP 语料库 · Naive 方法在 0.2 下的 AUC",
  "One cell adapted from":"此单元格改编自",
  "supplement, line 35 ↗":"补充材料第 35 行 ↗",
  ". Switch the reference or edit a seed.":"。可切换参考来源，或修改某次实验的数值。",
  "10 rounded runs":"十次已舍入的记录",
  "Published summary":"作者汇总表",
  "Reset seeds":"恢复原始记录",
  "Summary CSV, line 15 ↗":"汇总 CSV 第 15 行 ↗",
  "Method & limits ↗":"方法与局限 ↗",
  "Source files":"输入文件",
  "LaTeX table":"LaTeX 表格",
  "CSV results":"CSV 实验结果",
  "Open file…":"打开文件…",
  "Loading Python…":"正在加载 Python…",
  "CSV fractions → %":"将 CSV 小数转换为百分数",
  "On-device only · No uploads":"仅在本地运行 · 不上传文件",
  "Comparison results":"核对结果",
  "Issues only":"只看待复核项",
  "Show more":"显示更多",
  "Use this check in your project":"在你的项目中使用",
  "Save":"将",
  "in":"保存到",
  ". Set the two input paths before opening a pull request. Review the pinned action first. CI annotations can include cell values.":"。请先检查固定版本的 Action，在提交 PR 前设置两个文件路径。CI 注释可能包含单元格数值。",
  "For WorkBuddy, Codex or Claude Code, download the":"在 WorkBuddy、Codex 或 Claude Code 中使用，请下载",
  "rak-paper skill ↓":"rak-paper 技能包 ↓",
  "Setup guide ↗":"安装指南 ↗",
  "Literal tables only · 2 MB per file · Ctrl / ⌘ + Enter to run":"仅支持直接写出的表格 · 每个文件上限 2 MB · Ctrl / ⌘ + Enter 运行",
  "Powered by":"运行环境",
  "source":"源码",
  ") and the":") 和",
  "RerunLint CLI engine":"RerunLint 命令行引擎",
  "Choose a file up to 2 MB.":"请选择不超过 2 MB 的文件。",
  "Could not read this UTF-8 file.":"无法读取文件，请使用 UTF-8 编码。",
  "Inputs changed · Run again to compare":"输入已变更，请重新核对",
  "Status":"状态", "Row":"行名", "Metric":"指标", "Printed":"论文数值", "CSV value":"CSV 数值", "Source":"来源",
  "match":"一致", "mismatch":"不一致", "unresolved":"无法判定", "wrong bold":"加粗有误",
  "No issues to review.":"没有待复核项。",
  "Paste a table and CSV to start":"请粘贴表格和 CSV 数据",
  "Preparing example…":"正在准备示例…",
  "Checking…":"正在核对…",
  "▶  Run check":"▶  开始核对",
  "Engine unavailable or timed out. Retry or use the CLI.":"引擎不可用或运行超时，请重试或使用命令行。",
  "Retry":"重试",
  "Max 2 MB per input":"每个输入最多 2 MB",
  "Computing…":"正在计算…",
  "Edited seeds · Click Run check to recompute":"实验记录已修改，点击「开始核对」重新计算",
  "Seeds changed · Run again to compare":"实验记录已变更，请重新核对",
  "Replace the current inputs with the public example?":"要用公开示例替换当前输入吗？",
  "The saved summary matches the paper at three decimal places.":"作者汇总表与论文数值在小数点后三位一致。",
  "You changed the inputs. Reset seeds to replay the published records.":"你已修改输入。点击「恢复原始记录」即可复验公开数据。",
  "The sample SD rounds to 0.018. The paper shows 0.017. The saved runs are rounded, so this alone cannot establish a paper error.":"样本标准差舍入后为 0.018，论文中为 0.017。单次记录已经舍入，仅凭这处差异无法断定论文有误。",
  "Enter AUC values from 0 to 1, such as 0.082.":"请输入 0 到 1 之间的 AUC 数值，例如 0.082。",
  "Could not check this input.":"无法核对当前输入。",
  "CSV headers must fit within 512 characters":"CSV 列名最多 512 个字符",
  "Expected a unique CSV header and at least one metric":"CSV 列名必须唯一，且至少包含一个指标",
  "CSV fields must fit within 512 characters":"CSV 字段最多 512 个字符",
  "Invalid brace nesting":"花括号嵌套有误",
  "Oversize cell or row":"单元格或行超出限制",
  "Unclosed cell group":"单元格分组未闭合",
  "Unsupported span":"不支持这种合并单元格的写法",
  "Unsupported span size or nesting":"合并单元格的跨度或嵌套方式不受支持",
  "Invalid header span":"表头跨度有误",
  "Overlapping row span":"跨行范围重叠",
  "Ambiguous numeric header":"数字表头含义不明确",
  "Header exceeds four levels":"表头超过四层",
  "Overlapping column span":"跨列范围重叠",
  "Invalid header width":"表头列数与列定义不符",
  "Possible body row in grouped header":"分组表头中疑似包含数据行",
  "Ambiguous first column":"首列含义不明确",
  "Missing or duplicate metric":"指标名缺失或重复",
  "Unsupported column specification":"暂不支持这种列定义",
  "Invalid column count":"列数有误",
  "Invalid section heading":"分区标题有误",
  "Invalid body width":"数据行列数不符",
  "Merged body cells are ambiguous":"正文合并单元格的含义不明确",
  "Overlapping row group":"行分组重叠",
  "Empty row group":"行分组为空",
  "Missing row key":"缺少行名",
  "Incomplete row group or section":"行分组或分区不完整",
  "Deeply nested table":"表格嵌套过深",
  "Unbalanced table":"表格起止标记不匹配",
  "Expected a single stacked column":"仅支持单列嵌套表格",
  "Ambiguous stacked cell":"多行单元格含义不明确",
  "Unclosed table":"表格未闭合",
  "Expected literal tabular or longtable blocks":"请提供直接写出的 tabular 或 longtable 表格",
  "Unbalanced or nested tables":"表格未闭合或包含不支持的嵌套",
  "Unexpected width argument":"表格宽度参数有误",
  "Unsupported repeated header":"不支持这种重复表头",
  "Repeated header differs":"重复表头不一致",
  "Ambiguous direct and split metric columns":"同一指标同时出现合并列和拆分列",
  "Too many table cells":"表格单元格过多",
  "unexpected end of data":"CSV 数据意外结束，请检查引号",
};
const languageURL = new URL(location.href);
let preferred = languageURL.searchParams.get("lang");
try { preferred ||= localStorage.getItem("rerunlint-language"); } catch {}
let zh = preferred === "zh" || (!preferred && navigator.language.startsWith("zh"));
function t(text) {
  if (!zh) return text;
  if (Object.hasOwn(chinese, text)) return chinese[text];
  return text
    .replace(/^Seed (\d+)/, "种子 $1")
    .replace(/^Rounded runs · Mean /, "已舍入的记录 · 均值 ")
    .replace(/^Published summary · Mean /, "作者汇总表 · 均值 ")
    .replace(/^Edited scenario · Mean /, "模拟情景 · 均值 ")
    .replace(" · Sample SD ", " · 样本标准差 ")
    .replace(/^Ambiguous or malformed CSV row at line (\d+)$/, "CSV 第 $1 行格式有误或行名重复")
    .replace(/^Unsupported or duplicate row at line (\d+)$/, "第 $1 行不受支持或行名重复")
    .replace(/^Empty table (\d+)$/, "第 $1 个表格为空");
}

// Bind static text once, before loading any example or file.
function bindInterface() {
  const labels = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const key = node.data.trim().replace(/\s+/g, " ");
    if (Object.hasOwn(chinese, key) || /^Seed \d+ ↗$/.test(key)) {
      const original = node.data;
      labels.push(() => { node.data = zh ? original.replace(original.trim(), t(key)) : original; });
    }
  }
  for (const el of document.querySelectorAll("[aria-label]")) {
    const key = el.getAttribute("aria-label");
    labels.push(() => el.setAttribute("aria-label", t(key)));
  }
  return () => {
    document.documentElement.lang = zh ? "zh-CN" : "en";
    document.title = zh ? "RerunLint · 对照 CSV 核对 LaTeX 表格" : "RerunLint · Check LaTeX tables against CSV";
    document.getElementById("lang").textContent = zh ? "English" : "中文";
    for (const update of labels) update();
  };
}
