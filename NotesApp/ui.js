import Dropdown from "flowbite/lib/esm/components/dropdown/index.js";
import "preline/dist/collapse.mjs";
import { createIcons, NotebookText, MessagesSquare, ChartNoAxesCombined, Settings2,
  PanelLeft, Plus, Sparkles, Tags, Cpu, ChevronDown, ArrowUp, ArrowUpRight, MessageSquarePlus } from "lucide";
import Chart from "chart.js/auto";

createIcons({icons: {NotebookText, MessagesSquare, ChartNoAxesCombined, Settings2,
  PanelLeft, Plus, Sparkles, Tags, Cpu, ChevronDown, ArrowUp, ArrowUpRight, MessageSquarePlus}});
const engine = document.getElementById("engine");
const menu = new Dropdown(document.getElementById("providers"), engine, {
  onShow: () => engine.setAttribute("aria-expanded", "true"),
  onHide: () => engine.setAttribute("aria-expanded", "false")
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && menu.isVisible()) menu.hide();
});
const plot = document.getElementById("latency");
if (plot) {
  const rows = JSON.parse(document.getElementById("attempts").textContent);
  const chart = new Chart(plot, {
    type: "bar",
    data: {
      labels: rows.map(row => row.provider + " · " + row.operation),
      datasets: [{label: "ms", data: rows.map(row => row.duration_ms),
        backgroundColor: rows.map(row => row.success ? "#149d8b" : "#e57554"),
        borderRadius: 5, maxBarThickness: 48}]
    },
    options: { maintainAspectRatio: false, plugins: {legend: {display: false}},
      scales: { x: {display: false}, y: {beginAtZero: true} } }
  });
  const refresh = () => {
    const style = getComputedStyle(plot);
    chart.options.scales.y.ticks.color = style.getPropertyValue("--muted");
    chart.options.scales.y.grid.color = style.getPropertyValue("--line");
    chart.update("none");
  };
  new MutationObserver(refresh).observe(document.documentElement, {attributes:true});
  refresh();
}
