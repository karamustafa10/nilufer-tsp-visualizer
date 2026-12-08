const state = {
  data: null,
  frame: 0,
  playing: true,
  timer: null,
};

const els = {
  play: document.getElementById("btn-play"),
  slider: document.getElementById("frame-slider"),
  frameLabel: document.getElementById("frame-label"),
  meta: document.getElementById("chart-meta"),
  stats: document.getElementById("stats-line"),
  params: document.getElementById("params-line"),
  result: document.getElementById("result-line"),
  canvas: document.getElementById("graph-canvas"),
  tbody: document.querySelector("#ants-table tbody"),
};

function edgeKey(a, b) {
  return a < b ? `${a}-${b}` : `${b}-${a}`;
}

function pathEdges(path) {
  const set = new Set();
  for (let i = 0; i < path.length - 1; i++) {
    set.add(edgeKey(path[i], path[i + 1]));
  }
  return set;
}

function formatPath(path) {
  return path.join(" → ");
}

function drawGraph(frame) {
  const data = state.data;
  if (!data) return;

  const canvas = els.canvas;
  const ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || 720;
  const cssH = 420;
  canvas.width = Math.round(cssW * dpr);
  canvas.height = Math.round(cssH * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  const problem = data.problem;
  const layout = problem.layout;
  const pad = 36;
  const positions = {};
  for (const node of problem.nodes) {
    const [nx, ny] = layout[node];
    positions[node] = {
      x: pad + nx * (cssW - pad * 2),
      y: pad + ny * (cssH - pad * 2),
    };
  }

  const pher = frame.pheromone || {};
  const values = Object.values(pher);
  const maxTau = Math.max(...values, 0.01);
  const bestSet = pathEdges(frame.best_path || []);

  // Kenarlar
  for (const e of problem.edges) {
    const a = positions[e.from];
    const b = positions[e.to];
    const key = edgeKey(e.from, e.to);
    const tau = pher[key] ?? pher[`${e.from}-${e.to}`] ?? 0;
    const isBest = bestSet.has(key);
    const t = tau / maxTau;
    const width = isBest ? 5.5 : 1.5 + t * 6;

    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    if (isBest) {
      ctx.strokeStyle = "rgba(212, 162, 76, 0.95)";
    } else {
      const alpha = 0.25 + t * 0.65;
      ctx.strokeStyle = `rgba(126, 184, 160, ${alpha})`;
    }
    ctx.lineWidth = width;
    ctx.lineCap = "round";
    ctx.stroke();

    // Mesafe etiketi
    const mx = (a.x + b.x) / 2;
    const my = (a.y + b.y) / 2;
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const len = Math.hypot(dx, dy) || 1;
    const ox = (-dy / len) * 12;
    const oy = (dx / len) * 12;
    ctx.fillStyle = "#9aafa3";
    ctx.font = "12px DM Sans, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(String(e.distance), mx + ox, my + oy);
  }

  // Düğümler
  for (const node of problem.nodes) {
    const p = positions[node];
    const isTerminal = node === problem.start || node === problem.goal;
    ctx.beginPath();
    ctx.arc(p.x, p.y, isTerminal ? 18 : 15, 0, Math.PI * 2);
    ctx.fillStyle = isTerminal ? "#66bb6a" : "#24352c";
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = isTerminal ? "#9be29d" : "#7eb8a0";
    ctx.stroke();

    ctx.fillStyle = "#edf3ee";
    ctx.font = "700 14px DM Sans, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(node, p.x, p.y);
  }
}

function renderAnts(frame) {
  const bestCost = frame.best_cost;
  els.tbody.innerHTML = frame.ants
    .map((ant) => {
      const isBest = ant.reached && ant.cost === bestCost;
      const pathText = ant.reached
        ? formatPath(ant.path)
        : `${formatPath(ant.path)} (çıkmaz)`;
      const costText = ant.reached ? ant.cost.toFixed(0) : "—";
      return `<tr class="${isBest ? "is-best" : ""}">
        <td>Karınca ${ant.id}</td>
        <td>${pathText}</td>
        <td>${costText}</td>
      </tr>`;
    })
    .join("");
}

function renderFrame(frameIdx) {
  const { data } = state;
  if (!data) return;
  const f = data.frames[frameIdx];
  state.frame = frameIdx;
  els.slider.value = String(frameIdx);
  els.frameLabel.textContent = `${frameIdx + 1} / ${data.frames.length}`;

  drawGraph(f);
  renderAnts(f);

  els.stats.textContent =
    `En iyi yol: ${formatPath(f.best_path)}  ·  maliyet ${f.best_cost.toFixed(0)}`;
  els.meta.textContent = `İterasyon ${f.iteration} · 3 karınca yolu güncellendi`;
}

function tick() {
  if (!state.playing || !state.data) return;
  const next = state.frame + 1;
  if (next >= state.data.frames.length) {
    state.playing = false;
    els.play.textContent = "Oynat";
    return;
  }
  renderFrame(next);
}

async function boot() {
  const res = await fetch("odev4-data.json", { cache: "no-store" });
  if (!res.ok) throw new Error("odev4-data.json bulunamadı. py -3 main.py --export-odev4 çalıştırın.");
  const data = await res.json();
  state.data = data;

  const p = data.params;
  els.params.textContent =
    `Parametreler: τ₀=${p.tau0}, α=${p.alpha}, β=${p.beta}, ρ=${p.rho}, ` +
    `karınca=${p.n_ants}, iterasyon=${p.n_iterations}, Q=${p.q}, seed=${p.seed}`;

  els.result.textContent =
    `Bulunan en kısa yol: ${formatPath(data.final_path)} ` +
    `(maliyet ${data.final_cost.toFixed(0)}, ${data.final_iterations} iterasyon, ` +
    `${data.elapsed_sec.toFixed(3)} s)`;

  els.slider.max = String(data.frames.length - 1);
  renderFrame(0);
  state.timer = setInterval(tick, data.interval_ms || 900);
  window.addEventListener("resize", () => {
    drawGraph(data.frames[state.frame]);
  });
}

els.play.addEventListener("click", () => {
  state.playing = !state.playing;
  els.play.textContent = state.playing ? "Duraklat" : "Oynat";
});

els.slider.addEventListener("input", (e) => {
  state.playing = false;
  els.play.textContent = "Oynat";
  renderFrame(Number(e.target.value));
});

boot().catch((err) => {
  els.meta.textContent = String(err.message || err);
  console.error(err);
});
