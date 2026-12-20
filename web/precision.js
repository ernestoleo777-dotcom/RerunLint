// SPDX-License-Identifier: Apache-2.0
// All calculations are done in the same Python worker as the table comparison.
let labResult = null;
let inputRevision = 0;
let pendingRevision = 0;
const lab = document.getElementById("lab");
const formIds = ["scores", "mean", "sd", "digits"];

function clearLab(text) {
  labResult = null;
  inputRevision++;
  label("verdict", text);
  label("why", "");
  $("verdict").className = "";
  $("bands").hidden = $("exampleValues").hidden = $("proof").disabled = true;
  $("exampleValues").open = false;
  $("witness").textContent = "";
}

function displayLab({precision, ...data}) {
  if (pendingRevision !== inputRevision) return;
  if (data.error) {
    clearLab("Check inputs");
    label("why", data.error);
    return;
  }
  labResult = data;
  $("proof").disabled = false;
  const messages = {
    DIRECT: ["Direct match", "The saved scores already reproduce both printed values."],
    COMPATIBLE: ["Rounding is possible", "One set of scores rounds to all your inputs and reproduces both statistics. This does not establish what actually happened."],
    EXCLUDED: ["Rounding alone is insufficient", data.reason === "mean"
      ? "The printed mean is unreachable. Check units, weights and which runs were included."
      : "The SD is outside the range allowed by the printed mean. Check the aggregation and SD convention."],
    INCONCLUSIVE: ["Inconclusive", "Bounds alone cannot confirm a match. Request more precise scores."],
  };
  const [title, reason] = messages[data.status];
  $("verdict").className = data.status;
  label("verdict", title);
  label("why", reason);
  if (data.sd_bounds) {
    $("bands").hidden = false;
    const half = 0.5 * 10 ** -data.digits;
    const target = [Math.max(0, Number(data.sd) - half), Number(data.sd) + half];
    const l = Math.min(data.sd_bounds[0], target[0]);
    const h = Math.max(data.sd_bounds[1], target[1]);
    function band(id, text, endpoints) {
      const start = 12 + (endpoints[0] - l) * 476 / (h - l);
      const width = (endpoints[1] - endpoints[0]) * 476 / (h - l);
      $(id).setAttribute("x", start);
      $(id).setAttribute("width", Math.max(1, width));
      $(text).textContent = endpoints.map(x => x.toFixed(data.digits + 3)).join(" – ");
    }
    band("boundBar", "boundText", data.sd_bounds);
    band("printBar", "printedText", target);
  }
  if (data.status === "COMPATIBLE") {
    $("exampleValues").hidden = false;
    $("witness").textContent = data.witness.join(", ");
  }
}

function assess() {
  if (busy) return;
  if (!ready) return start();
  clearLab("Computing…");
  pendingRevision = inputRevision;
  busy = true;
  controls();
  timer = setTimeout(failure, 15000);
  engine.postMessage({
    precision: true,
    scores: $("scores").value.trim().split(/\s*[,，]\s*|\s+/u),
    mean: $("mean").value.trim(),
    sd: $("sd").value.trim(),
    digits: Number($("digits").value),
  });
}

function initLab() {
  function preset() {
    const [mu, sd] = paperCase.summary.values;
    $("scores").value = paperCase.runs.values.join(", ");
    $("mean").value = mu;
    $("sd").value = {paper: sd, direct: "0.018", outside: "0.019"}[$("preset").value];
    $("digits").value = "3";
    clearLab("Loading Python…");
    if (ready) assess();
  }
  function mode(show, trace = false) {
    if (busy) return;
    lab.hidden = !show;
    $("checker").hidden = show || trace;
    $("atlas").hidden = !trace;
    $("workflow").hidden = trace;
    document.querySelector("footer").hidden = trace;
    $("traceMode").setAttribute("aria-pressed", String(trace));
    $("tablesMode").setAttribute("aria-pressed", String(!show && !trace));
    $("labMode").setAttribute("aria-pressed", String(show));
    if (trace) return traceView.refresh();
    const hash = show ? "#precision" : $("example").value === "pullm" ? "#pullm" : "";
    history.replaceState(null, "", location.pathname + location.search + hash);
    if (ready && show && !labResult) assess();
    if (ready && !show && !cells.length && ["basic", "missing", "group"].includes($("example").value)) run();
  }
  for (const id of formIds) $(id).oninput = () => {
    $("preset").value = "custom";
    clearLab("Inputs changed · Run again to compare");
  };
  $("assess").onclick = assess;
  $("proof").onclick = () => download(labResult, "rerunlint-precision.json");
  $("preset").onchange = preset;
  $("labMode").onclick = () => mode(true);
  $("tablesMode").onclick = () => mode(false);
  $("traceMode").onclick = () => mode(false, true);
  window.addEventListener("hashchange", () => {
    if (location.hash.startsWith("#evidence")) {
      traceView.reset(location.hash.slice("#evidence/".length));
      mode(false, true);
    } else if (location.hash === "#precision" || !location.hash) {
      mode(location.hash === "#precision");
    }
  });
  preset();
  mode(location.hash === "#precision", /^#evidence(?:$|\/)/.test(location.hash));
}
