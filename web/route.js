// Keep old GitHub Pages permalinks alive without sending a local scenario off-device.
function legacyRoute() {
  if (/^#(evidence|precision|pullm|checker)(\/|$)/.test(location.hash))
    location.replace("checker.html" + location.search + location.hash);
}
legacyRoute();
addEventListener("hashchange", legacyRoute);
