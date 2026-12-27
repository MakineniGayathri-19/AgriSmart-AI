// crop.js — Crop Recommendation page

function switchMode(mode) {
  document.getElementById('simple-panel').style.display  = mode === 'simple'   ? 'block' : 'none';
  document.getElementById('advanced-panel').style.display = mode === 'advanced' ? 'block' : 'none';
  document.getElementById('result-section').style.display = 'none';
  document.getElementById('btn-simple').classList.toggle('active',   mode === 'simple');
  document.getElementById('btn-advanced').classList.toggle('active', mode === 'advanced');
}

// ─── SIMPLE MODE SUBMIT ─────────────────────────────
async function submitSimple(e) {
  e.preventDefault();
  const form = e.target;
  const btn  = document.getElementById('simple-submit-btn');
  btn.textContent = '⏳ Analysing...'; btn.disabled = true;

  const payload = {
    soil_type:    form.soil_type.value,
    season:       form.season.value,
    sowing_month: form.sowing_month.value,
    water_source: form.water_source.value,
  };

  try {
    const res  = await fetch('/api/recommend/simple', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (data.success) showResults(data);
    else alert('Error: ' + data.error);
  } catch (err) {
    alert('Server error: ' + err.message);
  } finally {
    btn.textContent = '🌾 Get Crop Recommendation'; btn.disabled = false;
  }
}

// ─── ADVANCED MODE SUBMIT ───────────────────────────
async function submitAdvanced(e) {
  e.preventDefault();
  const payload = {
    N:           parseFloat(document.getElementById('adv-N').value),
    P:           parseFloat(document.getElementById('adv-P').value),
    K:           parseFloat(document.getElementById('adv-K').value),
    temperature: parseFloat(document.getElementById('adv-temp').value),
    humidity:    parseFloat(document.getElementById('adv-hum').value),
    ph:          parseFloat(document.getElementById('adv-ph').value),
    rainfall:    parseFloat(document.getElementById('adv-rain').value),
  };

  const btn = e.target.querySelector('.btn-submit');
  btn.textContent = '⏳ Analysing...'; btn.disabled = true;

  try {
    const res  = await fetch('/api/recommend/advanced', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (data.success) showResults(data);
    else alert('Error: ' + data.error);
  } catch (err) {
    alert('Server error: ' + err.message);
  } finally {
    btn.textContent = '🔬 Get Precise Recommendation'; btn.disabled = false;
  }
}

// ─── DISPLAY RESULTS ────────────────────────────────
function showResults(data) {
  const recs = data.recommendations;
  document.getElementById('simple-panel').style.display  = 'none';
  document.getElementById('advanced-panel').style.display = 'none';

  const container = document.getElementById('result-cards');
  container.innerHTML = recs.map((r, i) => `
    <div class="crop-card ${i === 0 ? 'top' : ''}">
      ${i === 0 ? '<span class="top-badge">✅ Best Match</span>' : ''}
      <span class="crop-emoji">${r.emoji || '🌱'}</span>
      <div class="crop-name">${r.crop}</div>
      <div class="conf-pct">${r.confidence}%</div>
      <div class="crop-meta">
        ${r.season ? `<div>📅 Season: ${r.season}</div>` : ''}
        ${r.duration ? `<div>⏱ Duration: ${r.duration}</div>` : ''}
        ${r.tip ? `<div style="margin-top:.4rem;font-style:italic">${r.tip}</div>` : ''}
      </div>
    </div>
  `).join('');

  document.getElementById('result-section').style.display = 'block';
  document.getElementById('result-section').scrollIntoView({ behavior: 'smooth' });
}

// ─── RESET ──────────────────────────────────────────
function resetForm() {
  document.getElementById('result-section').style.display = 'none';
  document.getElementById('simple-panel').style.display  = 'block';
  document.getElementById('advanced-panel').style.display = 'none';
  document.getElementById('btn-simple').classList.add('active');
  document.getElementById('btn-advanced').classList.remove('active');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ─── OCR EXTRACTION ─────────────────────────────────
async function extractOCR(mode) {
  const fileInput = document.getElementById(mode === 'simple' ? 'soil-report-simple' : 'soil-report-adv');
  const fileNameEl = document.getElementById(mode === 'simple' ? 'simple-file-name' : 'adv-file-name');
  const loadingEl  = document.getElementById('ocr-loading-' + mode);
  const resultEl   = document.getElementById('ocr-result-' + mode);

  if (!fileInput.files[0]) return;
  fileNameEl.textContent = fileInput.files[0].name;
  loadingEl.style.display = 'block';
  resultEl.style.display  = 'none';

  const form = new FormData();
  form.append('file', fileInput.files[0]);

  try {
    const res  = await fetch('/api/ocr/extract', { method: 'POST', body: form });
    const data = await res.json();
    loadingEl.style.display = 'none';

    if (data.success) {
      const ex = data.extracted;
      const keys = Object.keys(ex);
      if (keys.length === 0) {
        resultEl.innerHTML = '⚠️ No soil values could be extracted. Please check the document.';
      } else {
        resultEl.innerHTML = '<strong>✅ Extracted Values:</strong><br>' +
          keys.map(k => `<b>${k.toUpperCase()}</b>: ${ex[k]}`).join(' &nbsp;|&nbsp; ');

        // Auto-fill Advanced mode fields if available
        if (mode === 'advanced' || mode === 'simple') {
          if (ex.N)           document.getElementById('adv-N')   && (document.getElementById('adv-N').value    = ex.N);
          if (ex.P)           document.getElementById('adv-P')   && (document.getElementById('adv-P').value    = ex.P);
          if (ex.K)           document.getElementById('adv-K')   && (document.getElementById('adv-K').value    = ex.K);
          if (ex.ph)          document.getElementById('adv-ph')  && (document.getElementById('adv-ph').value   = ex.ph);
          if (ex.temperature) document.getElementById('adv-temp') && (document.getElementById('adv-temp').value = ex.temperature);
          if (ex.humidity)    document.getElementById('adv-hum') && (document.getElementById('adv-hum').value  = ex.humidity);
          if (ex.rainfall)    document.getElementById('adv-rain') && (document.getElementById('adv-rain').value = ex.rainfall);
          if (mode === 'simple' && keys.length > 0) {
            resultEl.innerHTML += '<br><small style="color:#2d6a4f">💡 Switch to Advanced Mode to use these values precisely.</small>';
          }
        }
      }
      resultEl.style.display = 'block';
    } else {
      resultEl.innerHTML = '❌ ' + data.error;
      resultEl.style.display = 'block';
    }
  } catch (err) {
    loadingEl.style.display = 'none';
    resultEl.innerHTML = '❌ Server error: ' + err.message;
    resultEl.style.display = 'block';
  }
}
