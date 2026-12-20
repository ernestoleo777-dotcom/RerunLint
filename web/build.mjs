// SPDX-License-Identifier: Apache-2.0
import { copyFile, mkdir, writeFile } from "node:fs/promises";
await mkdir("_site", { recursive: true });
for (const file of [
  "pyodide.js",
  "pyodide.asm.js",
  "pyodide.asm.wasm",
  "python_stdlib.zip",
  "pyodide-lock.json",
]) {
  await copyFile("node_modules/pyodide/" + file, "_site/" + file);
}
for (const file of [
  "icon.svg",
  "index.html",
  "style.css",
  "app.js",
  "worker.js",
])
  await copyFile(file, "_site/" + file);
await copyFile("../src/research_audit_kit/paper.py", "_site/paper.py");
await copyFile("../LICENSE", "_site/LICENSE");
await writeFile("_site/.nojekyll", "");
