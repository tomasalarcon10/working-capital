// The page's JavaScript forecast must reproduce Python's for every company and scenario.
const {chromium} = require("playwright"); const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, ".."); const M = JSON.parse(fs.readFileSync(path.join(root, "outputs/metrics.json")));
(async () => {
  let html = fs.readFileSync(path.join(root, "dashboard.html"), "utf8");
  if (fs.existsSync("/tmp/plotly.min.js")) html = html.replace(/<script src="https:\/\/cdn\.plot\.ly[^"]+"><\/script>/, () => "<script>" + fs.readFileSync("/tmp/plotly.min.js", "utf8") + "</script>");
  const tmp = path.join(require("os").tmpdir(), "wc_dash.html"); fs.writeFileSync(tmp, html);
  const b = await chromium.launch({executablePath: process.env.BP}); const p = await b.newPage({viewport: {width: 1400, height: 1100}});
  const errs = []; p.on("pageerror", e => errs.push(String(e))); await p.goto("file://" + tmp);
  const R = await p.evaluate(() => { const o = {}; for (const r of window.__api.rows) { const l = r.years[r.years.length - 1]; o[r.t] = {};
    for (const [k, d] of Object.entries(r.sc)) o[r.t][k] = window.__api.forecast(l, r.g, r.cr, d); } return o; });
  let n = 0, bad = 0, worst = 0;
  for (const r of M.companies.filter(x => x.status === "modelled")) for (const [k, s] of Object.entries(r.scenarios)) s.rows.forEach((row, i) => {
    n++; const v = R[r.ticker][k][i].cash_need, g = Math.abs(v - row.cash_need) / Math.max(1, Math.abs(row.cash_need)); worst = Math.max(worst, g); if (g > 1e-9) { bad++; console.log("MISMATCH", r.ticker, k, v, row.cash_need); } });
  await p.waitForTimeout(300); await p.screenshot({path: path.join(root, "outputs/dashboard_screenshot.png"), fullPage: true});
  if (errs.length) { bad += errs.length; console.log(errs); }
  console.log(`dashboard: checked ${n} values, mismatches ${bad}, worst gap ${worst.toExponential(1)}`); await b.close(); process.exit(bad ? 1 : 0);
})();
