// Draws the two samples side by side from the committed snapshot summaries (data.js).
{
  "use strict";
  const $ = (id) => document.getElementById(id);
  const NAMES = { revenue: "Top films by revenue", stratified_year: "Most-voted films of each year" };
  const el = (tag, cls, text) => Object.assign(document.createElement(tag), { className: cls || "", textContent: text || "" });
  const dates = Object.keys(SNAPSHOTS).sort().reverse();
  const readable = (d) => new Date(`${d}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  const byGenre = (s) => Object.fromEntries(s.genres_with_at_least_10_movies.map((g) => [g.genre, g]));

  dates.forEach((d) => $("date").append(Object.assign(el("option", "", readable(d)), { value: d })));
  const latest = SNAPSHOTS[dates[0]];
  $("top").textContent = latest.revenue.roi_median.toFixed(1);
  $("typical").textContent = latest.stratified_year.roi_median.toFixed(1);
  $("tests").textContent = latest.revenue.dbt_tests.total;

  const bar = (cls, genre, measure, max) => {
    if (!genre) return el("div", "bar none", "fewer than 10 films in this sample");
    const row = el("div", `bar ${cls}`), fill = el("i");
    fill.style.width = `${(Math.max(genre[measure], 0) / max) * 66}%`;
    row.append(fill, el("span", "", `${genre[measure].toFixed(1)}× (${genre.movies} films)`));
    return row;
  };

  const draw = () => {
    const measure = document.querySelector("input[name=measure]:checked").value;
    const { revenue, stratified_year: typical } = SNAPSHOTS[$("date").value];
    const a = byGenre(revenue), b = byGenre(typical);
    const both = Object.keys(b).filter((g) => a[g]), only = Object.keys({ ...a, ...b }).filter((g) => !(a[g] && b[g]));
    const value = (g) => (a[g] || b[g])[measure];
    const order = [...both.sort((x, y) => value(y) - value(x)), ...only.sort((x, y) => value(y) - value(x))];
    const max = Math.max(...order.flatMap((g) => [a[g], b[g]]).filter(Boolean).map((g) => g[measure]));
    const key = el("p", "key");
    [["revenue", "--top"], ["stratified_year", "--typical"]].forEach(([k, c]) => {
      const s = el("span", "", `${NAMES[k]}, ${SNAPSHOTS[$("date").value][k].movies_after_staging_filters} films`);
      s.style.setProperty("--c", `var(${c})`);
      key.append(s);
    });
    $("rows").replaceChildren(key, ...order.map((g) => {
      const row = el("div", "row"), bars = el("div");
      bars.append(bar("top", a[g], measure, max), bar("typical", b[g], measure, max));
      row.append(el("h3", "", g), bars);
      return row;
    }));
    const higher = both.filter((g) => a[g][measure] > b[g][measure]).length;
    const word = measure === "roi_median" ? "median" : "mean";
    const lead = `Of the ${both.length} genres with enough films in both samples, ${higher === both.length ? "all" : higher} have a higher ${word} return among the top earners.`;
    const horror = b.Horror;
    $("reading").textContent = measure === "roi_mean" && horror
      ? `${lead} The mean also misleads on its own: horror's is ${horror.roi_mean.toFixed(1)}×, but its median film returned ${horror.roi_median.toFixed(1)}×. A few very cheap hits do that.`
      : lead;
  };
  document.querySelectorAll("input[name=measure]").forEach((i) => i.addEventListener("change", draw));
  $("date").addEventListener("change", draw);
  draw();
}
