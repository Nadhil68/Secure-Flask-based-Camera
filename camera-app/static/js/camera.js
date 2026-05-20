/**
 * camera.js — WebRTC camera: photo capture + video recording
 */

const video       = document.getElementById('camera-preview');
const canvas      = document.getElementById('snapshot-canvas');
const photoPreview= document.getElementById('photo-preview');
const statusEl    = document.getElementById('status-msg');

let stream        = null;
let mediaRecorder = null;
let recordedChunks= [];
let mode          = 'photo';   // 'photo' | 'video'
let recording     = false;

// ── Helpers ────────────────────────────────────────────────────────────────

function setStatus(msg, type = 'info') {
  statusEl.textContent = msg;
  statusEl.className   = `status-badge status-${type}`;
}

function showPreview(src, isVideo = false) {
  const wrap = document.getElementById('preview-wrap');
  wrap.innerHTML = '';
  wrap.classList.remove('hidden');
  if (isVideo) {
    const v = document.createElement('video');
    v.src = src; v.controls = true; v.className = 'preview-media';
    wrap.appendChild(v);
  } else {
    const img = document.createElement('img');
    img.src = src; img.className = 'preview-media';
    wrap.appendChild(img);
  }
  document.getElementById('save-section').classList.remove('hidden');
}

// ── Camera Start ───────────────────────────────────────────────────────────

async function startCamera() {
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
    video.srcObject = stream;
    document.getElementById('start-btn').classList.add('hidden');
    document.getElementById('controls').classList.remove('hidden');
    setStatus('Camera active', 'success');
  } catch (err) {
    setStatus(`Camera error: ${err.message}`, 'error');
  }
}

function stopCamera() {
  if (stream) {
    stream.getTracks().forEach(t => t.stop());
    stream = null;
  }
  video.srcObject = null;
}

// ── Mode Toggle ─────────────────────────────────────────────────────────────

document.getElementById('mode-photo')?.addEventListener('click', () => {
  mode = 'photo';
  document.getElementById('mode-photo').classList.add('active');
  document.getElementById('mode-video').classList.remove('active');
  document.getElementById('photo-controls').classList.remove('hidden');
  document.getElementById('video-controls').classList.add('hidden');
});

document.getElementById('mode-video')?.addEventListener('click', () => {
  mode = 'video';
  document.getElementById('mode-video').classList.add('active');
  document.getElementById('mode-photo').classList.remove('active');
  document.getElementById('video-controls').classList.remove('hidden');
  document.getElementById('photo-controls').classList.add('hidden');
});

// ── Photo Capture ──────────────────────────────────────────────────────────

document.getElementById('capture-btn')?.addEventListener('click', () => {
  if (!stream) return setStatus('Start camera first', 'error');
  canvas.width  = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext('2d').drawImage(video, 0, 0);
  const dataUrl = canvas.toDataURL('image/jpeg', 0.92);
  showPreview(dataUrl, false);
  // Store blob for upload
  canvas.toBlob(blob => { window._pendingBlob = blob; window._pendingType = 'photo'; }, 'image/jpeg', 0.92);
  setStatus('Photo captured — preview below', 'success');
});

// ── Video Recording ────────────────────────────────────────────────────────

document.getElementById('record-btn')?.addEventListener('click', () => {
  if (!stream) return setStatus('Start camera first', 'error');
  if (recording) return;
  recordedChunks = [];
  const opts = MediaRecorder.isTypeSupported('video/webm;codecs=vp9')
    ? { mimeType: 'video/webm;codecs=vp9' }
    : { mimeType: 'video/webm' };
  mediaRecorder = new MediaRecorder(stream, opts);
  mediaRecorder.ondataavailable = e => { if (e.data.size > 0) recordedChunks.push(e.data); };
  mediaRecorder.onstop = () => {
    const blob = new Blob(recordedChunks, { type: 'video/webm' });
    window._pendingBlob = blob;
    window._pendingType = 'video';
    showPreview(URL.createObjectURL(blob), true);
    setStatus('Recording stopped — preview below', 'success');
  };
  mediaRecorder.start(200);
  recording = true;
  document.getElementById('record-btn').classList.add('hidden');
  document.getElementById('stop-btn').classList.remove('hidden');
  setStatus('Recording…', 'recording');
});

document.getElementById('stop-btn')?.addEventListener('click', () => {
  if (mediaRecorder && recording) {
    mediaRecorder.stop();
    recording = false;
    document.getElementById('stop-btn').classList.add('hidden');
    document.getElementById('record-btn').classList.remove('hidden');
  }
});

// ── Save to Server ─────────────────────────────────────────────────────────

document.getElementById('save-btn')?.addEventListener('click', async () => {
  const blob = window._pendingBlob;
  const type = window._pendingType;
  if (!blob) return setStatus('Nothing to save', 'error');

  setStatus('Uploading & watermarking…', 'info');
  document.getElementById('save-btn').disabled = true;

  const form = new FormData();
  const endpoint = type === 'photo' ? '/camera/capture' : '/camera/upload-video';
  const fieldName = type === 'photo' ? 'photo' : 'video';
  form.append(fieldName, blob, type === 'photo' ? 'capture.jpg' : 'recording.webm');

  try {
    const res  = await fetch(endpoint, { method: 'POST', body: form });
    const data = await res.json();
    if (data.success) {
      setStatus('✅ Saved & watermarked successfully!', 'success');
      document.getElementById('save-btn').disabled = false;
      document.getElementById('preview-wrap').classList.add('hidden');
      document.getElementById('save-section').classList.add('hidden');
      window._pendingBlob = null;
      setTimeout(() => { window.location.href = '/gallery/'; }, 1500);
    } else {
      setStatus(`Error: ${data.error}`, 'error');
      document.getElementById('save-btn').disabled = false;
    }
  } catch (err) {
    setStatus(`Upload failed: ${err.message}`, 'error');
    document.getElementById('save-btn').disabled = false;
  }
});

document.getElementById('discard-btn')?.addEventListener('click', () => {
  window._pendingBlob = null;
  document.getElementById('preview-wrap').classList.add('hidden');
  document.getElementById('save-section').classList.add('hidden');
  setStatus('Discarded. Ready to capture.', 'info');
});

document.getElementById('start-btn')?.addEventListener('click', startCamera);
