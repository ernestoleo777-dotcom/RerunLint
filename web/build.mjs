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
  "style.css",
  "language.js",
  "app.js",
  "precision.js",
  "trace.js",
  "worker.js",
])
  await copyFile(file, "_site/" + file);
await copyFile("../src/research_audit_kit/precision.py", "_site/precision.py");
await copyFile("../src/research_audit_kit/paper.py", "_site/paper.py");
await copyFile("../LICENSE", "_site/LICENSE");
await writeFile("_site/.nojekyll", "");

// Ship only the public example and the three allowlisted skill files.
const {readFile, rm} = await import("node:fs/promises");
const {execFileSync} = await import("node:child_process");
const {createHash} = await import("node:crypto");
const {gunzipSync} = await import("node:zlib");
const index = JSON.parse(gunzipSync(await readFile("evidence.json.gz")));
await writeFile("_site/evidence.js", "const evidenceIndex = " + JSON.stringify(index) + ";\n");
const fixture = JSON.parse(await readFile("../tools/pullm_case.json", "utf8"));
await writeFile("_site/case.js", "const paperCase = " + JSON.stringify(fixture) + ";\n");
await copyFile("preview.png", "_site/preview.png");
await rm("_site/rak-paper.zip", {force:true});
execFileSync("python3", ["-ISB", "../tools/package_skill.py", "_site/rak-paper.zip"]);
const hash = createHash("sha256").update(await readFile("_site/rak-paper.zip")).digest("hex");
await writeFile("_site/rak-paper.sha256", hash + "  rak-paper.zip\n");
const revision = execFileSync("git", ["rev-parse", "HEAD"], {encoding:"utf8"}).trim();
if (!/^[0-9a-f]{40}$/.test(revision)) throw Error("Expected a full commit ID");
const workflow = await readFile("rerunlint.yml", "utf8");
await writeFile("_site/rerunlint.yml", workflow.replace("PINNED_REVISION", revision));

const icon = (await readFile("icon.svg")).toString("base64");
const html = await readFile("index.html", "utf8");
await writeFile("_site/checker.html", html.replace('href="icon.svg"', 'href="data:image/svg+xml;base64,' + icon + '"'));
await copyFile("../docs/pullm-demo.mp4", "_site/pullm-demo.mp4");
await copyFile("pullm-preview.png", "_site/pullm-preview.png");

for (const f of ["stress-worker.js","route.js","stress.js","stress.css"])
  await copyFile(f, "_site/" + f);
async function page(input, output) {
  const source = await readFile(input, "utf8");
  await writeFile("_site/" + output, source.replaceAll('"icon.svg"', '"data:image/svg+xml;base64,' + icon + '"'));
}
await page("stress.html","stress.html");
await copyFile("../examples/stress/embedding.csv", "_site/embedding.csv");
await copyFile("../src/research_audit_kit/stress.py", "_site/stress.py");
execFileSync("python3", ["-ISB","build_stress.py"]);
for (const f of ["project-worker.js","project.js","project.css"])
  await copyFile(f,"_site/"+f);
await page("project.html","index.html");
await copyFile("../src/research_audit_kit/project.py","_site/project.py");
await writeFile("_site/project-check.yml",(await readFile("project-check.yml","utf8")).replace("PINNED_REVISION",revision));
await copyFile("browser_project.py","_site/browser_project.py");
execFileSync("python3",["-ISB","browser_project.py"]);
for(const name of ["stress-preview.png","project-preview.png"])
  await copyFile(name,"_site/"+name);
