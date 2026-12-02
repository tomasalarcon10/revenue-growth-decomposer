// The page's JavaScript must reproduce Python's retained-customer effects for each market.
const {chromium} = require("playwright"); const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, ".."); const M = JSON.parse(fs.readFileSync(path.join(root, "outputs/metrics.json")));
(async () => {
  let html = fs.readFileSync(path.join(root, "dashboard.html"), "utf8");
  if (fs.existsSync("/tmp/plotly.min.js")) html = html.replace(/<script src="https:\/\/cdn\.plot\.ly[^"]+"><\/script>/, () => "<script>" + fs.readFileSync("/tmp/plotly.min.js", "utf8") + "</script>");
  const tmp = path.join(require("os").tmpdir(), "rg_dash.html"); fs.writeFileSync(tmp, html);
  const b = await chromium.launch({executablePath: process.env.BP}); const p = await b.newPage({viewport: {width: 1400, height: 1200}});
  const errs = []; p.on("pageerror", e => errs.push(String(e))); await p.goto("file://" + tmp);
  const R = await p.evaluate(() => { const o = {}; for (const k of Object.keys(window.__api.D.prods)) o[k] = window.__api.retained(window.__api.D.prods[k]); return o; });
  let n = 0, bad = 0, worst = 0;
  for (const [k, s] of Object.entries(M.segments)) for (const [t, v] of Object.entries(R[k])) {
    n++; const g = Math.abs(v - s.steps[t]) / Math.max(1, Math.abs(s.steps[t])); worst = Math.max(worst, g); if (g > 1e-9) { bad++; console.log("MISMATCH", k, t, v, s.steps[t]); } }
  for (const k of Object.keys(M.segments)) { await p.selectOption("#seg", k); const sum = await p.evaluate(() => Object.values(window.__last).reduce((a, b) => a + b, 0));
    n++; if (Math.abs(sum - M.segments[k].change) > 1e-6 * Math.abs(M.segments[k].revenue_p1)) { bad++; console.log("sum", k, sum); } }
  await p.selectOption("#seg", "All"); await p.waitForTimeout(300); await p.screenshot({path: path.join(root, "outputs/dashboard_screenshot.png"), fullPage: true});
  if (errs.length) { bad += errs.length; console.log(errs); }
  console.log(`dashboard: checked ${n} values, mismatches ${bad}, worst gap ${worst.toExponential(1)}`); await b.close(); process.exit(bad ? 1 : 0);
})();
