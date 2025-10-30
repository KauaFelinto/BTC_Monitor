const priceEl = document.getElementById('price');
const timeEl = document.getElementById('time');
const targetInput = document.getElementById('targetInput');
const setTargetBtn = document.getElementById('setTargetBtn');
const alertIndicator = document.getElementById('alertIndicator');
const beepAudio = document.getElementById('beep');
const periodSelect = document.getElementById('periodSelect');

let chart;
let target = null;
let lastAlertAt = 0;
const COOLDOWN_MS = 60000; // 1 minuto

async function fetchPrice() {
  try {
    const res = await fetch('/api/price');
    if (!res.ok) throw new Error('no price');
    const j = await res.json();
    priceEl.innerText = j.price_text;
    timeEl.innerText = j.time;
    target = j.target;
    targetInput.value = target;
    checkAlert(j.price);
  } catch (e) {
    priceEl.innerText = '—';
    timeEl.innerText = '';
    console.error(e);
  }
}

async function fetchHistoryAndRender() {
  try {
    const p = periodSelect ? periodSelect.value : '24h';
    const res = await fetch(`/api/history?period=${encodeURIComponent(p)}`);
    const j = await res.json();
    const ctx = document.getElementById('chart').getContext('2d');
    if (!chart) {
      chart = new Chart(ctx, {
        type: 'line',
        data: {
          labels: j.labels,
          datasets: [{
            label: 'BTC/USDT',
            data: j.values,
            fill: false,
            borderWidth: 2,
            tension: 0.2
          }]
        },
        options: {
          animation: false,
          interaction: { mode: 'index', intersect: false },
          plugins: {
            tooltip: { enabled: true, mode: 'index', intersect: false }
          },
          scales: {
            x: { display: true },
            y: { beginAtZero: false }
          }
        }
      });
      // show hover info in a separate DOM element when moving over the chart
      try {
        const canvas = ctx.canvas;
        canvas.addEventListener('mousemove', (evt) => {
          const points = chart.getElementsAtEventForMode(evt, 'nearest', {intersect: false}, false);
          const hoverInfo = document.getElementById('hoverInfo');
          if (points && points.length) {
            const p = points[0];
            const label = chart.data.labels[p.index];
            const value = chart.data.datasets[p.datasetIndex].data[p.index];
            if (hoverInfo) hoverInfo.innerText = `${label} — ${formatUSD(value)}`;
          } else {
            if (hoverInfo) hoverInfo.innerText = '';
          }
        });
        canvas.addEventListener('mouseleave', () => {
          const hoverInfo = document.getElementById('hoverInfo');
          if (hoverInfo) hoverInfo.innerText = '';
        });
      } catch (e) {
        // ignore if Chart.js internals differ
        console.warn('hover binding failed', e);
      }
    } else {
      chart.data.labels = j.labels;
      chart.data.datasets[0].data = j.values;
      chart.update('none');
    }
  } catch(e) {
    console.error(e);
  }
}

function speakPtBR(text) {
  if ('speechSynthesis' in window) {
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = 'pt-BR';
    // tentar selecionar voz feminina pt-BR, se disponível
    const voices = window.speechSynthesis.getVoices();
    const v = voices.find(v=>v.lang.startsWith('pt') && v.name.toLowerCase().includes('female')) 
           || voices.find(v=>v.lang.startsWith('pt'));
    if (v) utter.voice = v;
    utter.rate = 1;
    window.speechSynthesis.speak(utter);
  } else {
    console.warn('TTS não suportado no navegador');
  }
}

function checkAlert(price) {
  const now = Date.now();
  if (!target) return;
  if (price >= target && (now - lastAlertAt) > COOLDOWN_MS) {
    lastAlertAt = now;
    // visual
    alertIndicator.innerText = `🚨 Alerta: BTC ≥ ${formatUSD(target)} 🚨`;
    alertIndicator.classList.add('active');
    setTimeout(()=>alertIndicator.classList.remove('active'), 5000);
    // sound + speech
    beepAudio.play().catch(()=>{});
    const frase = `O Bitcoin atingiu ${Math.round(price).toLocaleString('pt-BR')} dólares`;
    speakPtBR(frase);
  }
}

function formatUSD(v) {
  return `$${v.toLocaleString(undefined, {minimumFractionDigits:2, maximumFractionDigits:2})}`;
}

setTargetBtn.addEventListener('click', async ()=>{
  const val = parseFloat(targetInput.value);
  if (isNaN(val)) return alert('Valor inválido');
  await fetch('/api/set_target', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({target: val})
  });
  target = val;
  alert('Alvo atualizado');
});

// loop
// run initial loads in safe guards so one failure doesn't stop the other
try {
  fetchHistoryAndRender();
} catch (e) {
  showError('Error loading history: ' + (e && e.message ? e.message : e));
}
try {
  fetchPrice();
} catch (e) {
  showError('Error loading price: ' + (e && e.message ? e.message : e));
}
setInterval(() => {
  try { fetchPrice(); } catch (e) { showError(e); }
}, 5000);
setInterval(() => {
  try { fetchHistoryAndRender(); } catch (e) { showError(e); }
}, 5000);

// when the period is changed, reload history (e.g., user selects 1 mês)
if (periodSelect) {
  periodSelect.addEventListener('change', ()=>{
    fetchHistoryAndRender(periodSelect.value);
  });
}

if (viewSelect) {
  viewSelect.addEventListener('change', ()=>{
    // recreate chart with new view
    fetchHistoryAndRender();
  });
}

if (intervalSelect) {
  intervalSelect.addEventListener('change', ()=>{
    // only reload if in candles view
    if (viewSelect && viewSelect.value === 'candles') fetchHistoryAndRender();
  });
}

// try to warm up voices
if ('speechSynthesis' in window) window.speechSynthesis.getVoices();
