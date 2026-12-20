// SPDX-License-Identifier: Apache-2.0
async function start() {
  importScripts("pyodide.js");
  const py = await loadPyodide();
  const source = await fetch("paper.py");
  if (!source.ok) throw Error("Checker unavailable");
  py.FS.writeFile("paper.py", await source.text());
  const precision = await fetch("precision.py");
  if (!precision.ok) throw Error("Precision audit unavailable");
  py.FS.writeFile("precision.py", await precision.text());
  py.runPython("from precision import audit\nfrom paper import compare\nimport json, csv, re, statistics\nfrom decimal import Decimal, ROUND_HALF_UP");
  onmessage = ({ data }) => {
    py.globals.set("payload", JSON.stringify(data));
    try {
      if (data.precision) {
        const output = py.runPython(`
try:
    params = json.loads(payload)
    del params["precision"]
    answer = audit(**params)
except ValueError as exc:
    answer = dict(error=str(exc))
json.dumps(answer)
`);
        postMessage({precision:true, ...JSON.parse(output)});
        return;
      }
      const result = py.runPython(`
try:
    args = json.loads(payload)
    report = {}
    if args["seeds"]:
        if args["published"]:
            mean, sd = map(Decimal, args["summary"])
            reason = "The saved summary matches the paper at three decimal places."
            title = "Published summary"
        else:
            if not all(re.fullmatch(r"(?:0(?:[.][0-9]+)?|1(?:[.]0+)?)", x) for x in args["seeds"]):
                raise ValueError("Enter AUC values from 0 to 1, such as 0.082.")
            values = list(map(Decimal, args["seeds"]))
            mean, sd = statistics.mean(values), statistics.stdev(values)
            edited = args["seeds"] != args["original"]
            title = "Edited scenario" if edited else "Rounded runs"
            reason = ("You changed the inputs. Reset seeds to replay the published records." if edited
                      else "The sample SD rounds to 0.018. The paper shows 0.017. The saved runs are rounded, so this alone cannot establish a paper error.")
        args["data"] = f"Model,AUC\\nNaive,{mean.normalize():f}±{sd:.16f}".rstrip("0").rstrip(".")
        rounded = sd.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        report.update(reference=args["data"], explanation=reason,
                      stat=f"{title} · Mean {mean:.6f} · Sample SD {sd:.7f} → {rounded}")
    report["cells"] = compare(args["tex"], args["data"], args["percent"])
except (ValueError, csv.Error) as exc:
    report = dict(error=str(exc))
json.dumps(report)
`);
      postMessage(JSON.parse(result));
    } catch {
      postMessage({ precision: data.precision, error: "Could not check this input." });
    }
  };
  postMessage({ ready: true });
}
start().catch(() => postMessage({ failed: true }));
