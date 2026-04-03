const chartCanvas = document.getElementById("chart");
const ctx = chartCanvas.getContext("2d");

export function setLegend(compareMode) {
  document.getElementById("legend").innerHTML = compareMode
    ? '<span class="compare-a">Primary stock</span><span class="compare-b">Compared stock</span>'
    : '<span class="close">Close</span><span class="ma">7-day moving average</span>';
}

export function drawAxes(min, max) {
  const padding = { top: 26, right: 18, bottom: 34, left: 62 };
  const width = chartCanvas.width - padding.left - padding.right;
  const height = chartCanvas.height - padding.top - padding.bottom;

  ctx.clearRect(0, 0, chartCanvas.width, chartCanvas.height);
  ctx.fillStyle = "#09182a";
  ctx.fillRect(0, 0, chartCanvas.width, chartCanvas.height);

  const gradient = ctx.createLinearGradient(0, 0, 0, chartCanvas.height);
  gradient.addColorStop(0, "rgba(127, 176, 255, 0.09)");
  gradient.addColorStop(1, "rgba(98, 227, 196, 0.02)");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, chartCanvas.width, chartCanvas.height);

  ctx.strokeStyle = "rgba(158, 177, 200, 0.18)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(padding.left, padding.top);
  ctx.lineTo(padding.left, padding.top + height);
  ctx.lineTo(padding.left + width, padding.top + height);
  ctx.stroke();

  ctx.fillStyle = "#9eb1c8";
  ctx.font = "15px Avenir Next";
  for (let i = 0; i <= 4; i++) {
    const y = padding.top + (height / 4) * i;
    const value = max - ((max - min) / 4) * i;
    ctx.fillText(value.toFixed(0), 10, y + 5);
    ctx.strokeStyle = "rgba(158, 177, 200, 0.12)";
    ctx.beginPath();
    ctx.moveTo(padding.left, y);
    ctx.lineTo(padding.left + width, y);
    ctx.stroke();
  }

  return { padding, width, height };
}

export function plotLine(values, min, max, layout, color) {
  const { padding, width, height } = layout;
  ctx.strokeStyle = color;
  ctx.lineWidth = 3;
  ctx.beginPath();

  values.forEach((value, index) => {
    const x = padding.left + (index / Math.max(values.length - 1, 1)) * width;
    const y = padding.top + ((max - value) / (max - min || 1)) * height;
    if (index === 0) {
      ctx.moveTo(x, y);
    } else {
      ctx.lineTo(x, y);
    }
  });

  ctx.stroke();
}
