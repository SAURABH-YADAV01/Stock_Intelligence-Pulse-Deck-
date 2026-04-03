import { formatMoney, formatPercent } from "./formatters.js";

export function setHero(title, subtitle) {
  document.getElementById("title").textContent = title;
  document.getElementById("subtitle").textContent = subtitle;
}

export function renderCompanies(companies, onSelect) {
  const list = document.getElementById("companyList");
  const compareSelect = document.getElementById("compareSymbol");
  list.innerHTML = "";
  compareSelect.innerHTML = "";

  companies.forEach((company, index) => {
    const button = document.createElement("button");
    button.className = "company-btn" + (index === 0 ? " active" : "");
    button.innerHTML = `<strong>${company.symbol}</strong><span>${company.company_name} · ${company.sector}</span>`;
    button.onclick = () => {
      document.querySelectorAll(".company-btn").forEach((node) => node.classList.remove("active"));
      button.classList.add("active");
      onSelect(company.symbol);
    };
    list.appendChild(button);

    const option = document.createElement("option");
    option.value = company.symbol;
    option.textContent = `${company.symbol} · ${company.company_name}`;
    compareSelect.appendChild(option);
  });

  compareSelect.value = companies[1]?.symbol || companies[0]?.symbol || "";
}

export function renderMoverCards(containerId, items) {
  const container = document.getElementById(containerId);
  container.innerHTML = "";
  items.forEach((item) => {
    const card = document.createElement("div");
    const cls = Number(item.daily_change_pct) >= 0 ? "positive" : "negative";
    card.className = "mover-card";
    card.innerHTML = `
      <div class="mover-top">
        <div>
          <strong>${item.symbol}</strong>
          <span>${item.company_name}</span>
        </div>
        <div class="change ${cls}">${formatPercent(item.daily_change_pct)}</div>
      </div>
      <span>Sentiment ${Number(item.sentiment_index).toFixed(1)} · Vol ${Number(item.volatility_score).toFixed(1)}</span>
    `;
    container.appendChild(card);
  });
}

export function renderAssistantMessages(messages) {
  const feed = document.getElementById("assistantFeed");
  feed.innerHTML = "";
  messages.forEach((message) => {
    const bubble = document.createElement("div");
    bubble.className = "assistant-bubble";
    const bullets = (message.bullets || []).map((bullet) => `<li>${bullet}</li>`).join("");
    bubble.innerHTML = `
      <strong>${message.title}</strong>
      <p>${message.body}</p>
      ${message.note ? `<p style="margin-top:10px;color:#7fb0ff;">${message.note}</p>` : ""}
      ${bullets ? `<ul>${bullets}</ul>` : ""}
    `;
    feed.appendChild(bubble);
  });
}

export function updateMetrics(summary, insights) {
  const snapshot = insights.snapshot;
  const aiScore = ((snapshot.sentiment_index * 0.6) + (100 - Math.min(snapshot.volatility_score, 100)) * 0.4).toFixed(0);
  document.getElementById("highMetric").textContent = formatMoney(summary.high_52_week);
  document.getElementById("lowMetric").textContent = formatMoney(summary.low_52_week);
  document.getElementById("avgMetric").textContent = formatMoney(summary.average_close);
  document.getElementById("aiMetric").textContent = `${aiScore}/100`;
  document.getElementById("highFoot").textContent = `${snapshot.distance_from_high.toFixed(2)}% below high`;
  document.getElementById("lowFoot").textContent = `${snapshot.distance_from_low.toFixed(2)}% above low`;
  document.getElementById("avgFoot").textContent = `Volatility ${summary.average_volatility_score.toFixed(2)}`;
  document.getElementById("aiFoot").textContent = `Sentiment ${summary.average_sentiment_index.toFixed(2)}`;
  document.getElementById("heroSignal").textContent = `Signal: ${insights.signal}`;
  document.getElementById("heroVolatility").textContent = `Volatility: ${insights.volatility_label}`;
  document.getElementById("heroSentiment").textContent = `Sentiment: ${snapshot.sentiment_index.toFixed(2)}`;
}

export function setSingleChartLabels() {
  document.getElementById("chartTitle").textContent = "Price Motion Canvas";
  document.getElementById("chartSubtitle").textContent = "Close trend and moving average over the selected period.";
}

export function setCompareChartLabels() {
  document.getElementById("chartTitle").textContent = "Relative Performance Canvas";
  document.getElementById("chartSubtitle").textContent = "Performance indexed from the first available close in the comparison window.";
}

export function updateCompareMetrics(payload) {
  document.getElementById("highMetric").textContent = payload.symbol1;
  document.getElementById("lowMetric").textContent = payload.symbol2;
  document.getElementById("avgMetric").textContent = `Corr ${payload.correlation}`;
  document.getElementById("aiMetric").textContent = payload.correlation > 0.75 ? "Aligned" : "Divergent";
  document.getElementById("highFoot").textContent = "Primary tracked symbol";
  document.getElementById("lowFoot").textContent = "Compared symbol";
  document.getElementById("avgFoot").textContent = "Cross-stock relationship";
  document.getElementById("aiFoot").textContent = "AI compare read";
  document.getElementById("heroSignal").textContent = "Signal: Compare mode";
  document.getElementById("heroVolatility").textContent = "Volatility: cross-stock";
  document.getElementById("heroSentiment").textContent = "Sentiment: relative";
}
