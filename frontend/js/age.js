// MILO Age-group estimation (child / adult / elderly).
//
// Runs face-api.js ageGenderNet locally in the browser on the existing
// camera video element. The estimate is APPROXIMATE and is used for one
// thing only: choosing a polite form of address when MILO greets a newly
// arrived person (a child gets the playful greeting, an adult a polite
// one, an elderly visitor a respectful one). No images are stored, no
// frames leave the machine, and age estimates are NEVER written to the
// SQLite memory brain as facts.
//
// Everything is best-effort: if the library or the model weights fail to
// load, this module disables itself silently and all other vision
// features keep working exactly as before.
(() => {
  'use strict';

  // ------------------------------------------------------------------
  // Pure logic (no DOM) — exported for unit tests via module.exports.
  // ------------------------------------------------------------------

  // Age thresholds: <13 child, 13–59 adult, >=60 elderly.
  function classifyAge(age) {
    if (age === null || age === undefined || !isFinite(age)) return 'unknown';
    if (age < 13) return 'child';
    if (age < 60) return 'adult';
    return 'elderly';
  }

  function median(values) {
    if (!values.length) return null;
    const sorted = [...values].sort((a, b) => a - b);
    const mid = Math.floor(sorted.length / 2);
    return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
  }

  // Rolling median of the last `windowSize` raw estimates + hysteresis:
  // the median's classification must repeat `confirmCount` times in a
  // row before the stable group switches, so one noisy estimate can
  // never flip how MILO addresses someone.
  class AgeGroupTracker {
    constructor(windowSize = 5, confirmCount = 2) {
      this.windowSize = windowSize;
      this.confirmCount = confirmCount;
      this.samples = [];
      this.stableGroup = 'unknown';
      this.pendingGroup = null;
      this.pendingCount = 0;
    }

    reset() {
      this.samples = [];
      this.stableGroup = 'unknown';
      this.pendingGroup = null;
      this.pendingCount = 0;
    }

    currentAge() {
      return this.samples.length ? median(this.samples) : null;
    }

    // Feed one raw age estimate. Returns { group, age, changed } where
    // `group` is the STABLE group and `changed` is true only on the push
    // that makes the stable group switch.
    push(rawAge) {
      if (rawAge === null || rawAge === undefined || !isFinite(rawAge)) {
        return { group: this.stableGroup, age: this.currentAge(), changed: false };
      }
      this.samples.push(rawAge);
      if (this.samples.length > this.windowSize) this.samples.shift();
      const med = median(this.samples);
      const group = classifyAge(med);
      let changed = false;
      if (group === this.stableGroup) {
        this.pendingGroup = null;
        this.pendingCount = 0;
      } else {
        if (group === this.pendingGroup) {
          this.pendingCount += 1;
        } else {
          this.pendingGroup = group;
          this.pendingCount = 1;
        }
        if (this.pendingCount >= this.confirmCount) {
          this.stableGroup = group;
          this.pendingGroup = null;
          this.pendingCount = 0;
          changed = true;
        }
      }
      return { group: this.stableGroup, age: med, changed };
    }
  }

  const core = { classifyAge, median, AgeGroupTracker };
  if (typeof module !== 'undefined' && module.exports) module.exports = core;
  if (typeof window === 'undefined' || typeof document === 'undefined') return;
  window.MiloAgeCore = core;

  // ------------------------------------------------------------------
  // Browser runtime.
  // ------------------------------------------------------------------

  const FACE_API_SCRIPT = 'https://cdn.jsdelivr.net/npm/@vladmandic/face-api@1.7.13/dist/face-api.js';
  const MODEL_LOCAL = 'models'; // bundled weights in frontend/models/
  const MODEL_CDN = 'https://cdn.jsdelivr.net/npm/@vladmandic/face-api@1.7.13/model';
  const ESTIMATE_INTERVAL_MS = 2500;
  const PRESENCE_STALE_MS = 4000; // no presence event for this long = camera off / nobody there

  const video = document.getElementById('cameraVideo');
  const label = document.getElementById('ageState');
  const tracker = new AgeGroupTracker(5, 2);

  let facePresent = false;
  let lastPresenceAt = 0;
  let loadState = 'idle'; // idle | loading | ready | failed
  let estimating = false;

  window.MiloAge = { group: 'unknown', age: null };

  const groupLabels = { child: 'bé', adult: 'người lớn', elderly: 'ông bà' };

  function renderLabel() {
    if (!label) return;
    const { group, age } = window.MiloAge;
    if (group === 'unknown' || age === null) {
      label.textContent = '—';
    } else {
      label.textContent = `${groupLabels[group]} · ~${Math.round(age)} tuổi`;
    }
  }

  function setStable(group, age, dispatch) {
    window.MiloAge = { group, age };
    renderLabel();
    if (dispatch) {
      window.dispatchEvent(new CustomEvent('milo:age-group', { detail: { group, age } }));
    }
  }

  function clearPerson() {
    const hadGroup = tracker.stableGroup !== 'unknown';
    tracker.reset();
    // Losing the person is a stable-group change too (back to unknown),
    // so listeners and the label stay consistent.
    setStable('unknown', null, hadGroup);
  }

  window.addEventListener('milo:camera-presence', event => {
    facePresent = !!(event.detail && event.detail.count > 0);
    lastPresenceAt = Date.now();
    if (!facePresent) clearPerson();
  });

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = src;
      s.onload = resolve;
      s.onerror = () => reject(new Error('script load failed: ' + src));
      document.head.appendChild(s);
    });
  }

  // Lazy: the library + weights are only fetched once the camera is on
  // and a face is actually present. Local weights first (bundled with
  // the app), CDN as fallback. Any failure disables age estimation
  // silently — face presence/pose/objects are unaffected.
  async function ensureLoaded() {
    if (loadState === 'ready') return true;
    if (loadState === 'loading' || loadState === 'failed') return false;
    loadState = 'loading';
    try {
      if (typeof faceapi === 'undefined') await loadScript(FACE_API_SCRIPT);
      try {
        await faceapi.nets.tinyFaceDetector.loadFromUri(MODEL_LOCAL);
        await faceapi.nets.ageGenderNet.loadFromUri(MODEL_LOCAL);
      } catch (localErr) {
        console.warn('[MILO Age] Local weights unavailable, trying CDN:', localErr);
        await faceapi.nets.tinyFaceDetector.loadFromUri(MODEL_CDN);
        await faceapi.nets.ageGenderNet.loadFromUri(MODEL_CDN);
      }
      loadState = 'ready';
      return true;
    } catch (e) {
      loadState = 'failed';
      console.warn('[MILO Age] Age estimation disabled (model load failed):', e);
      return false;
    }
  }

  async function estimateOnce() {
    if (estimating || !video || video.readyState < 2 || !video.videoWidth) return;
    if (!await ensureLoaded()) return;
    estimating = true;
    try {
      const options = new faceapi.TinyFaceDetectorOptions({ inputSize: 320, scoreThreshold: 0.5 });
      const results = await faceapi.detectAllFaces(video, options).withAgeAndGender();
      if (!results || !results.length) return;
      // Primary face only: the largest box is the person closest to MILO.
      let primary = results[0];
      let bestArea = 0;
      for (const r of results) {
        const box = r.detection && r.detection.box;
        const area = box ? box.width * box.height : 0;
        if (area > bestArea) { bestArea = area; primary = r; }
      }
      if (!primary || typeof primary.age !== 'number') return;
      const { group, age, changed } = tracker.push(primary.age);
      if (changed) {
        setStable(group, age, true);
      } else {
        // Keep the displayed ~age fresh even when the group is stable.
        window.MiloAge = { group, age };
        renderLabel();
      }
    } catch (e) {
      console.warn('[MILO Age] Estimate failed:', e);
    } finally {
      estimating = false;
    }
  }

  setInterval(() => {
    if (!facePresent) return;
    if (Date.now() - lastPresenceAt > PRESENCE_STALE_MS) {
      // Presence events stopped: camera was turned off.
      facePresent = false;
      clearPerson();
      return;
    }
    estimateOnce();
  }, ESTIMATE_INTERVAL_MS);

  renderLabel();
  console.info('[MILO Age] Age-group estimation armed (loads lazily when a face is present).');
})();
