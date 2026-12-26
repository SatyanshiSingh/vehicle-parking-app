(async () => {
  const url = document.currentScript.dataset.url;
  const css = getComputedStyle(document.documentElement);
  const colour = (name) => css.getPropertyValue(name).trim();
  const canvas = (id) => document.getElementById(id);
  if (!document.querySelector(".chart canvas")) return;

  Chart.defaults.font.family = '"Figtree", system-ui, sans-serif';
  Chart.defaults.font.size = 14;
  Chart.defaults.color = colour("--muted");
  Chart.defaults.plugins.tooltip.backgroundColor = colour("--deep");
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) Chart.defaults.animation = false;

  const response = await fetch(url);
  if (!response.ok) return;
  const data = await response.json();
  const rupees = (value) => "₹" + value.toLocaleString("en-IN");
  const plain = (value) => value.toLocaleString("en-IN");

  function bars(id, labels, datasets, format, stacked = false) {
    if (!canvas(id)) return;
    new Chart(canvas(id), {
      type: "bar",
      data: { labels, datasets: datasets.map((set) => ({ maxBarThickness: 22, ...set })) },
      options: {
        indexAxis: "y",
        maintainAspectRatio: false,
        interaction: { mode: "index", axis: "y", intersect: false },
        scales: {
          x: {
            stacked,
            beginAtZero: true,
            grid: { color: "#e6eeec" },
            border: { display: false },
            ticks: { precision: 0, maxTicksLimit: 6, callback: format },
          },
          y: { stacked, grid: { display: false }, ticks: { color: colour("--ink") } },
        },
        plugins: {
          legend: { display: datasets.length > 1, position: "bottom", labels: { boxWidth: 14 } },
          tooltip: { callbacks: { label: (item) => `${item.dataset.label}: ${format(item.raw)}` } },
        },
      },
    });
  }

  function columns(id, rows, format) {
    if (!canvas(id)) return;
    // "T00:00" makes the browser read the date in local time, not UTC.
    const day = (iso, style) => new Date(iso + "T00:00").toLocaleDateString("en-IN", style);
    new Chart(canvas(id), {
      type: "bar",
      data: {
        labels: rows.map((row) => day(row.day, { day: "numeric", month: "short" })),
        datasets: [{
          label: "Revenue",
          data: rows.map((row) => row.amount),
          backgroundColor: colour("--brand"),
          borderRadius: 4,
          maxBarThickness: 24,
        }],
      },
      options: {
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        scales: {
          x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 12 } },
          y: {
            beginAtZero: true,
            suggestedMax: 100,
            grid: { color: "#e6eeec" },
            border: { display: false },
            ticks: { precision: 0, maxTicksLimit: 6, callback: format },
          },
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            displayColors: false,
            callbacks: {
              title: ([item]) => day(rows[item.dataIndex].day, { weekday: "long", day: "numeric", month: "long" }),
              label: (item) => format(item.raw),
            },
          },
        },
      },
    });
  }

  const single = (label, values) => [
    { label, data: values, backgroundColor: colour("--brand"), borderRadius: 4 },
  ];
  const state = (label, key, name) => ({
    label,
    data: data.spots.map((row) => row[key]),
    backgroundColor: colour(name),
    borderColor: "#fff",
    borderWidth: { right: 2 },
  });

  if (data.spots) {
    columns("daily-chart", data.daily, rupees);
    bars("revenue-chart", data.revenue.map((row) => row.lot),
      single("Revenue", data.revenue.map((row) => row.amount)), rupees);
    bars("spots-chart", data.spots.map((row) => row.lot), [
      state("Occupied", "occupied", "--fill-taken"),
      state("Reserved", "reserved", "--fill-held"),
      state("Available", "available", "--fill-free"),
    ], plain, true);
  } else {
    const lots = data.lots.map((row) => row.lot);
    bars("spent-chart", lots, single("Spent", data.lots.map((row) => row.spent)), rupees);
    bars("visits-chart", lots, single("Visits", data.lots.map((row) => row.visits)), plain);
  }
})();
