importScripts("pyodide.js");
(async () => {
  const py = await loadPyodide();
  for (const name of ["paper.py", "project.py", "browser_project.py"]) {
    const response = await fetch(name);
    if (!response.ok) throw Error();
    py.FS.writeFile(name, await response.text());
  }
  py.runPython("from browser_project import run");
  onmessage = ({ data: { items, results, preview, id } }) => {
    try {
      py.globals.set("payload", JSON.stringify({ items, results, preview }));
      const out = py.runPython("run(payload)");
      postMessage({ id, result: JSON.parse(out) });
    } catch {
      postMessage({ id, error: true });
    }
  };
  postMessage({ ready: true });
})().catch(() => postMessage({ failed: true }));
