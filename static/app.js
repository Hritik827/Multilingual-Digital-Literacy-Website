const navToggle = document.querySelector(".nav-toggle");
const siteNav = document.querySelector(".site-nav");

if (navToggle && siteNav) {
  navToggle.addEventListener("click", () => {
    siteNav.classList.toggle("open");
  });
}

async function drawProgressChart() {
  const canvas = document.getElementById("progressChart");
  if (!canvas) return;

  const response = await fetch("/api/progress");
  const data = await response.json();
  const context = canvas.getContext("2d");
  const ratio = window.devicePixelRatio || 1;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  context.scale(ratio, ratio);
  context.clearRect(0, 0, width, height);

  if (!data.labels.length) {
    context.fillStyle = "#647084";
    context.font = "16px Arial";
    context.fillText("Choose a course to see progress here.", 24, 48);
    return;
  }

  const padding = 36;
  const chartWidth = width - padding * 2;
  const chartHeight = height - padding * 2;
  const groupWidth = chartWidth / data.labels.length;
  const barWidth = Math.min(34, groupWidth / 4);

  context.strokeStyle = "#dde4ee";
  context.beginPath();
  context.moveTo(padding, padding);
  context.lineTo(padding, height - padding);
  context.lineTo(width - padding, height - padding);
  context.stroke();

  data.labels.forEach((label, index) => {
    const x = padding + index * groupWidth + groupWidth / 2;
    const progressHeight = (data.progress[index] / 100) * chartHeight;
    const quizHeight = (data.quiz[index] / 100) * chartHeight;

    context.fillStyle = "#176b87";
    context.fillRect(x - barWidth - 3, height - padding - progressHeight, barWidth, progressHeight);
    context.fillStyle = "#e28b42";
    context.fillRect(x + 3, height - padding - quizHeight, barWidth, quizHeight);

    context.fillStyle = "#172033";
    context.font = "12px Arial";
    const shortLabel = label.length > 14 ? `${label.slice(0, 13)}...` : label;
    context.fillText(shortLabel, x - groupWidth / 2 + 8, height - 10);
  });

  context.fillStyle = "#176b87";
  context.fillRect(width - 190, 12, 12, 12);
  context.fillStyle = "#172033";
  context.fillText("Progress", width - 172, 22);
  context.fillStyle = "#e28b42";
  context.fillRect(width - 100, 12, 12, 12);
  context.fillStyle = "#172033";
  context.fillText("Quiz", width - 82, 22);
}

drawProgressChart();
window.addEventListener("resize", drawProgressChart);
