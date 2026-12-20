// SPDX-License-Identifier: Apache-2.0
async function start() {
  importScripts("pyodide.js");
  const py = await loadPyodide();
  const source = await fetch("paper.py");
  if (!source.ok) throw Error("Checker unavailable");
  py.FS.writeFile("paper.py", await source.text());
  py.runPython("from paper import compare\nimport json, csv");
  onmessage = ({ data }) => {
    py.globals.set("payload", JSON.stringify(data));
    try {
      const result = py.runPython(`
try:
    report = dict(cells=compare(**json.loads(payload)))
except (ValueError, csv.Error) as exc:
    report = dict(error=str(exc))
json.dumps(report)
`);
      postMessage(JSON.parse(result));
    } catch {
      postMessage({ error: "Could not check this input." });
    }
  };
  postMessage({ ready: true });
}
start().catch(() => postMessage({ failed: true }));
