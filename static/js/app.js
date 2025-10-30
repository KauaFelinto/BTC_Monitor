const priceEl = document.getElementById('price');
const timeEl = document.getElementById('time');
const targetInput = document.getElementById('targetInput');
const setTargetBtn = document.getElementById('setTargetBtn');
const alertIndicator = document.getElementById('alertIndicator');
const beepAudio = document.getElementById('beep');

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
    const res = await fetch('/api/history');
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
          scales: {
            x: { display: true },
            y: { beginAtZero: false }
          }
        }
      });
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
fetchHistoryAndRender();
fetchPrice();
setInterval(fetchPrice, 5000);
setInterval(fetchHistoryAndRender, 5000);

// try to warm up voices
if ('speechSynthesis' in window) window.speechSynthesis.getVoices();
