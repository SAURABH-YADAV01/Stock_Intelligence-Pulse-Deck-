import { fetchJSON } from "./api.js";
import { drawAxes, plotLine, setLegend } from "./chart.js";
import { formatMoney } from "./formatters.js";
import { state } from "./state.js";
import {
  renderAssistantMessages,
  renderCompanies,
  renderMoverCards,
  setCompareChartLabels,
  setHero,
  setSingleChartLabels,
  updateCompareMetrics,
  updateMetrics,
} from "./ui.js";

function getSelectedDays() {
  return document.getElementById("days").value;
}

async function loadMarketOverview() {
  const overview = await fetchJSON("/market-overview");
  renderMoverCards("sidebarMovers", overview.top_gainers);
  renderMoverCards("marketBoard", overview.market_board.slice(0, 4));
}

async function loadSingleView() {
  const [data, summary, insights] = await Promise.all([
    fetchJSON(`/data/${state.currentSymbol}?days=${getSelectedDays()}`),
    fetchJSON(`/summary/${state.currentSymbol}`),
    fetchJSON(`/insights/${state.currentSymbol}`),
  ]);

  state.latestInsights = insights;
  state.compareMode = false;
  setLegend(false);
  setHero(`${state.currentSymbol} Pulse`, insights.narrative);
  setSingleChartLabels();
  updateMetrics(summary, insights);

  const closes = data.map((row) => Number(row.close));
  const averages = data.map((row) => Number(row.moving_avg_7));
  const min = Math.min(...closes, ...averages) * 0.98;
  const max = Math.max(...closes, ...averages) * 1.02;
  const layout = drawAxes(min, max);
  plotLine(closes, min, max, layout, "#62e3c4");
  plotLine(averages, min, max, layout, "#ffb86b");

  renderAssistantMessages([
    { title: "AI Market Summary", body: insights.narrative, bullets: insights.bullets, note: "Insight engine: market analytics layer" },
    { title: "Copilot Suggestion", body: `Try asking about risk, momentum, or support levels for ${state.currentSymbol}.` },
  ]);
}

async function loadCompareView() {
  const compareSymbol = document.getElementById("compareSymbol").value;
  if (!compareSymbol || compareSymbol === state.currentSymbol) {
    return;
  }

  const payload = await fetchJSON(`/compare?symbol1=${state.currentSymbol}&symbol2=${compareSymbol}`);
  state.compareMode = true;
  state.compareSymbol = compareSymbol;
  setLegend(true);
  setHero(`${payload.symbol1} vs ${payload.symbol2}`, `Relative performance study with a live correlation score of ${payload.correlation}.`);
  setCompareChartLabels();
  updateCompareMetrics(payload);

  const first = payload.data.filter((row) => row.symbol === payload.symbol1).map((row) => Number(row.performance_pct));
  const second = payload.data.filter((row) => row.symbol === payload.symbol2).map((row) => Number(row.performance_pct));
  const min = Math.min(...first, ...second) - 2;
  const max = Math.max(...first, ...second) + 2;
  const layout = drawAxes(min, max);
  plotLine(first, min, max, layout, "#62e3c4");
  plotLine(second, min, max, layout, "#ff7d7d");

  renderAssistantMessages([
    {
      title: "AI Compare Read",
      body: `${payload.symbol1} and ${payload.symbol2} currently show a correlation of ${payload.correlation}. Higher correlation means they have tended to move more similarly over this dataset.`,
      bullets: [
        `${payload.symbol1} is the reference line in teal.`,
        `${payload.symbol2} is the comparison line in red.`,
        "Use compare mode to spot divergence and relative strength.",
      ],
    },
  ]);
}

async function askAssistant(question) {
  const prompt = question.trim();
  if (!prompt) {
    return;
  }

  const payload = await fetchJSON(`/assistant?symbol=${encodeURIComponent(state.currentSymbol)}&question=${encodeURIComponent(prompt)}`);
  renderAssistantMessages([
    {
      title: `You asked: ${prompt}`,
      body: payload.response.answer,
      bullets: payload.response.follow_ups,
      note: payload.response.mode === "groq" ? payload.response.note : "Fallback mode active until GROQ_API_KEY is configured.",
    },
    {
      title: payload.response.headline,
      body: `Close ${formatMoney(payload.snapshot.close)} · 7D MA ${formatMoney(payload.snapshot.moving_avg_7)} · Volatility ${Number(payload.snapshot.volatility_score).toFixed(2)}`,
    },
  ]);
}

function bindEvents() {
  document.getElementById("days").addEventListener("change", () => {
    if (!state.compareMode) {
      loadSingleView();
    }
  });

  document.getElementById("singleButton").addEventListener("click", () => {
    state.compareMode = false;
    loadSingleView();
  });

  document.getElementById("compareButton").addEventListener("click", loadCompareView);

  document.querySelectorAll(".prompt-chip").forEach((button) => {
    button.addEventListener("click", () => askAssistant(button.dataset.prompt));
  });

  document.getElementById("assistantForm").addEventListener("submit", (event) => {
    event.preventDefault();
    const input = document.getElementById("assistantInput");
    askAssistant(input.value);
    input.value = "";
  });
}

async function init() {
  const companies = await fetchJSON("/companies");
  state.companies = companies;
  state.currentSymbol = companies[0].symbol;

  renderCompanies(companies, (symbol) => {
    state.currentSymbol = symbol;
    state.compareMode = false;
    loadSingleView();
  });

  await Promise.all([loadMarketOverview(), loadSingleView()]);
  bindEvents();
}

init().catch(() => {
  setHero("Dashboard unavailable", "Start the Python server and refresh the page to load the live market dashboard.");
});
