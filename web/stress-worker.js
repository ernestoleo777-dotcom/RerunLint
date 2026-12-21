importScripts("pyodide.js");
(async () => {
  const py = await loadPyodide();
  const src = await fetch("stress.py");
  if (!src.ok) throw Error();
  py.FS.writeFile("stress.py", await src.text());
  py.runPython("from stress import stress, matrix, groups_for\nimport json, csv");
  onmessage = ({ data: { id, args } }) => {
    py.globals.set("payload", JSON.stringify(args));
    const output = py.runPython(`
try:
    params = json.loads(payload)
    models, tasks, values = matrix(params["text"])
    ans = stress(**params)
    ans["matrix"] = dict(zip(models, [[v / 10**9 for v in row] for row in values]))
    ans["columns"] = tasks
except (ValueError, csv.Error) as exc:
    ans = {"error":str(exc)}
json.dumps(ans)
`);
    postMessage({ id, result: JSON.parse(output) });
  };
  postMessage({ ready: true });
})().catch(() => postMessage({ failed: true }));
