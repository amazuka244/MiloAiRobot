// MILO OCR - recognise and READ text for the child.
// The child holds a book, a word card or homework up to the camera;
// MILO photographs it, reads the letters (Vietnamese + English) and
// reads the text out loud with its own voice.
//
// Tesseract.js loads lazily (CDN) only when the button is pressed, so
// the app stays light until this feature is used. No image ever leaves
// the device - OCR runs in the browser. Recognised text is also saved
// into the daily diary as a "read" entry.
// tts.js is a plain script, not a module: it exposes window.MiloSpeak.
function speakAloud(text) {
  return new Promise((resolve) => {
    if (window.MiloSpeak) {
      window.MiloSpeak(text, { onend: resolve, onerror: resolve });
    } else {
      resolve();
    }
  });
}
const video = document.getElementById('cameraVideo');
const statusEl = document.getElementById('ocrStatus');
const resultEl = document.getElementById('ocrResult');
const readBtn = document.getElementById('ocrBtn');
const fileInput = document.getElementById('ocrFile');

let workerPromise = null;

function setStatus(text) { if (statusEl) statusEl.textContent = text; }

async function getWorker(progress) {
  if (!workerPromise) {
    workerPromise = (async () => {
      const mod = await import('https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.esm.min.js');
      const worker = await mod.createWorker('vie+eng', 1, {
        logger: (m) => { if (m.status === 'recognizing text' && progress) progress(Math.round(m.progress * 100)); },
      });
      return worker;
    })();
  }
  return workerPromise;
}

function canvasFromVideo() {
  if (!video || !video.videoWidth) return null;
  const c = document.createElement('canvas');
  c.width = video.videoWidth; c.height = video.videoHeight;
  c.getContext('2d').drawImage(video, 0, 0);
  return c;
}

async function snapshotDataUrl(source) {
  // Shrink the recognised photo to max 800px wide as JPEG, so the
  // recognition history stays small on disk. Returns a data URL or null.
  try {
    let img;
    if (source instanceof HTMLCanvasElement) {
      img = source;
    } else {
      const url = await new Promise((resolve, reject) => {
        const r = new FileReader();
        r.onload = () => resolve(r.result);
        r.onerror = reject;
        r.readAsDataURL(source);
      });
      img = await new Promise((resolve, reject) => {
        const im = new Image();
        im.onload = () => resolve(im);
        im.onerror = reject;
        im.src = url;
      });
    }
    const scale = Math.min(1, 800 / img.width);
    const c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(img.width * scale));
    c.height = Math.max(1, Math.round(img.height * scale));
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    return c.toDataURL('image/jpeg', 0.8);
  } catch (_) {
    return null;
  }
}

async function readImage(source, sourceName) {
  setStatus('MILO đang đọc chữ…');
  try {
    const worker = await getWorker((p) => setStatus(`Đang đọc chữ… ${p}%`));
    const { data } = await worker.recognize(source);
    const text = (data.text || '').replace(/\s+/g, ' ').trim();
    if (!text) { setStatus('MILO không thấy chữ nào rõ. Đưa sách lại gần camera một chút nhé!'); return; }
    if (resultEl) resultEl.textContent = `MILO đọc được: “${text}”`;
    setStatus(`Đọc xong (${sourceName}). MILO sẽ đọc to cho bạn nghe!`);
    // Save the photo + the text into the recognition history (and the
    // daily diary too, server-side) so parents can open it later.
    const image = await snapshotDataUrl(source);
    fetch('/api/recognitions', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ child: window.MiloCurrentChild ? window.MiloCurrentChild() : 'child1', kind: 'read', text, image }),
    }).then(() => {
      if (window.MiloRefreshRecognitions) window.MiloRefreshRecognitions();
      if (window.MiloRefreshDiary) window.MiloRefreshDiary();
    }).catch(() => {});
    // Read it aloud with MILO's neural voice (or the browser fallback).
    try { await speakAloud(text); } catch (_) { /* reading failed, text still shown */ }
    setStatus('Đọc xong!');
  } catch (e) {
    console.warn('[MILO OCR]', e);
    setStatus('Chưa đọc được — cần mạng lần đầu để tải bộ nhận diện chữ. Thử lại nhé!');
  }
}

if (readBtn) {
  readBtn.addEventListener('click', async () => {
    const canvas = canvasFromVideo();
    if (!canvas) {
      setStatus('Bật camera trước, rồi đưa sách tới trước camera và bấm Đọc chữ nhé! (Hoặc chọn ảnh bên dưới.)');
      return;
    }
    await readImage(canvas, 'từ camera');
  });
}
if (fileInput) {
  fileInput.addEventListener('change', async () => {
    const file = fileInput.files && fileInput.files[0];
    if (!file) return;
    await readImage(file, 'từ ảnh đã chọn');
    fileInput.value = '';
  });
}
