// disease.js — Plant Disease Detection page

let selectedFile = null;

function previewImage(e) {
  const file = e.target.files[0];
  if (!file) return;
  loadFile(file);
}

async function useSampleImage(filename) {
  try {
    const response = await fetch('/static/images/' + filename);
    if (!response.ok) throw new Error('Could not load sample image');
    const blob = await response.blob();
    loadFile(new File([blob], filename, { type: 'image/png' }));
  } catch (err) {
    alert('Could not select sample image: ' + err.message);
  }
}

function loadFile(file) {
  if (!file.type.startsWith('image/')) {
    alert('Please select a JPG, PNG, or JPEG image.');
    return;
  }
  selectedFile = file;
  document.getElementById('file-name-display').textContent = file.name;
  const reader = new FileReader();
  reader.onload = ev => {
    document.getElementById('leaf-preview').src = ev.target.result;
    document.getElementById('preview-container').style.display = 'block';
  };
  reader.readAsDataURL(file);
  document.getElementById('detect-btn').disabled = false;
}

function handleDrop(e) {
  e.preventDefault();
  document.getElementById('drop-zone').classList.remove('drag-active');
  const file = e.dataTransfer.files[0];
  if (file && file.type.startsWith('image/')) loadFile(file);
  else alert('Please drop an image file (JPG, PNG, JPEG).');
}

function removeImage() {
  selectedFile = null;
  document.getElementById('leaf-preview').src = '';
  document.getElementById('preview-container').style.display = 'none';
  document.getElementById('file-name-display').textContent = 'No file chosen';
  document.getElementById('leaf-file').value = '';
  document.getElementById('detect-btn').disabled = true;
  document.getElementById('disease-result').style.display = 'none';
  document.getElementById('loading-panel').style.display = 'none';
}

async function detectDisease() {
  if (!selectedFile) { alert('Please upload a leaf image first.'); return; }

  document.querySelector('.upload-panel').style.display = 'none';
  document.getElementById('loading-panel').style.display = 'block';
  document.getElementById('disease-result').style.display = 'none';

  const form = new FormData();
  form.append('file', selectedFile);

  try {
    const res = await fetch('/api/disease/detect', { method: 'POST', body: form });
    if (res.redirected) {
      window.location.href = '/login';
      return;
    }
    if (!res.headers.get('content-type')?.includes('application/json')) {
      throw new Error('The server returned an invalid response. Please sign in again.');
    }
    const data = await res.json();
    document.getElementById('loading-panel').style.display = 'none';

    if (data.success) {
      showDiseaseResult(data);
    } else {
      alert('Detection failed: ' + data.error);
      document.querySelector('.upload-panel').style.display = 'block';
    }
  } catch (err) {
    document.getElementById('loading-panel').style.display = 'none';
    document.querySelector('.upload-panel').style.display = 'block';
    alert('Server error: ' + err.message);
  }
}

function showDiseaseResult(d) {
  const badge = document.getElementById('result-badge');
  badge.textContent = d.is_healthy ? '✅ Plant is Healthy!' : `⚠️ Disease Detected: ${d.disease.replace(/_/g,' ')}`;
  badge.className   = 'result-badge ' + (d.is_healthy ? 'healthy' : 'disease');

  document.getElementById('res-plant').textContent      = d.plant;
  document.getElementById('res-disease').textContent    = d.disease.replace(/_/g,' ');
  document.getElementById('res-status').textContent     = d.status;
  document.getElementById('res-confidence').textContent = d.confidence + '%';
  document.getElementById('remedy-text').textContent    = d.remedy;

  const bar = document.getElementById('conf-bar');
  bar.style.width = '0%';
  setTimeout(() => { bar.style.width = d.confidence + '%'; }, 100);

  document.getElementById('disease-result').style.display = 'block';
  document.getElementById('disease-result').scrollIntoView({ behavior: 'smooth' });
}

function resetDisease() {
  selectedFile = null;
  document.getElementById('leaf-preview').src = '';
  document.getElementById('preview-container').style.display = 'none';
  document.getElementById('file-name-display').textContent = 'No file chosen';
  document.getElementById('leaf-file').value = '';
  document.getElementById('detect-btn').disabled = true;
  document.getElementById('disease-result').style.display = 'none';
  document.querySelector('.upload-panel').style.display = 'block';
  window.scrollTo({ top: 0, behavior: 'smooth' });
}
