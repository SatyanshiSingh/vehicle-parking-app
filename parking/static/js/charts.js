(async () => {
  const url = document.currentScript.dataset.url;
  const css = getComputedStyle(document.documentElement);
  const colour = (name) => css.getPropertyValue(name).trim();
  const canvas = (id) => document.getElementById(id);
  if (!document.querySelector(".chart canvas")) return;

  Chart.defaults.font.family = '"Barlow", system-ui, sans-serif';
  Chart.defaults.font.size = 14;
  Chart.defaults.color = colour("--asphalt");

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
            grid: { color: "#e6e9eb" },
            border: { display: false },
            ticks: { precision: 0, maxTicksLimit: 6, callback: format },
          },
          y: { stacked, grid: { display: false } },
        },
        plugins: {
          legend: { display: datasets.length > 1, position: "bottom", labels: { boxWidth: 14 } },
          tooltip: { callbacks: { label: (item) => `${item.dataset.label}: ${format(item.raw)}` } },
        },
      },
    });
  }

  const single = (label, values) => [
    { label, data: values, backgroundColor: colour("--sign-blue"), borderRadius: 4 },
  ];
  const state = (label, key, name) => ({
    label,
    data: data.spots.map((row) => row[key]),
    backgroundColor: colour(name),
    borderColor: "#fff",
    borderWidth: { right: 2 },
  });

  if (data.spots) {
    bars("revenue-chart", data.revenue.map((row) => row.lot),
      single("Revenue", data.revenue.map((row) => row.amount)), rupees);
    bars("spots-chart", data.spots.map((row) => row.lot), [
      state("Occupied", "occupied", "--taken"),
      state("Reserved", "reserved", "--chart-held"),
      state("Available", "available", "--chart-free"),
    ], plain, true);
  } else {
    const lots = data.lots.map((row) => row.lot);
    bars("spent-chart", lots, single("Spent", data.lots.map((row) => row.spent)), rupees);
    bars("visits-chart", lots, single("Visits", data.lots.map((row) => row.visits)), plain);
  }
})();
