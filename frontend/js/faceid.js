// MILO Face ID — opt-in face enrollment + recognition.
//
// Parents enroll a person (a child, Bố, Mẹ, Ông, Bà…) from the "Hồ sơ
// khuôn mặt" panel: MILO captures a few samples from the live camera
// and stores them as SEVERAL 128-number face descriptors per person
// (matching uses the closest sample; before v1.3.14 the samples were
// averaged into one descriptor, which blurred identities and hurt
// accuracy). Only those numeric descriptors and the name are stored —
// in data/faces.json on this machine, via the local server. NO photos
// are ever stored and nothing leaves the machine; profiles can be
// deleted from the panel at any time. Recognition runs locally in the browser (face-api.js): while
// the camera is on, the primary face's descriptor is compared against
// the enrolled profiles; a stable match lets MILO greet the person by
// name and, for the two children, switch the active profile.
//
// Everything is best-effort: if the models fail to load or nobody is
// enrolled, this module stays silent and the age-group / presence
// behaviour is unchanged.
(() => {
  'use strict';

  // ------------------------------------------------------------------
  // Pure logic (no DOM) — exported for unit tests via module.exports.
  // ------------------------------------------------------------------

  const MATCH_THRESHOLD = 0.6; // face-api.js convention: < 0.6 = same person
  // Two enrolled people can both be "close" to one face (siblings!).
  // If the runner-up is nearly as close as the winner, MILO says
  // "unknown" instead of greeting the wrong person by name.
  const MATCH_MARGIN = 0.05;

  function euclideanDistance(a, b) {
    if (!a || !b || a.length !== b.length) return Infinity;
    let sum = 0;
    for (let i = 0; i < a.length; i++) {
      const d = a[i] - b[i];
      sum += d * d;
    }
    return Math.sqrt(sum);
  }

  function averageDescriptors(list) {
    const valid = (list || []).filter(d => d && d.length);
    if (!valid.length) return null;
    const size = valid[0].length;
    const out = new Array(size).fill(0);
    for (const d of valid) {
      for (let i = 0; i < size; i++) out[i] += d[i] / valid.length;
    }
    return out;
  }

  // Distance to a profile = distance to its CLOSEST stored sample.
  // A profile keeps several samples (different days, light, angles);
  // matching only the single averaged descriptor blurred identities
  // together, which was the main accuracy problem before v1.3.14.
  function profileDistance(descriptor, profile) {
    const all = (profile.descriptors && profile.descriptors.length)
      ? profile.descriptors : [profile.descriptor];
    let best = Infinity;
    for (const d of all) best = Math.min(best, euclideanDistance(descriptor, d));
    return best;
  }

  // Best enrolled profile for a descriptor, or null when the closest
  // profile is still at/above the threshold (unknown person), or when
  // two profiles are too close to call (the margin rule above).
  function bestMatch(descriptor, profiles, threshold = MATCH_THRESHOLD) {
    const { best } = matchDetail(descriptor, profiles, threshold);
    return best;
  }

  // Full match picture: the winning profile AND the runner-up, so the
  // adaptive-learning gate can demand a bigger win than plain matching.
  function matchDetail(descriptor, profiles, threshold = MATCH_THRESHOLD) {
    if (!descriptor || !profiles || !profiles.length) return { best: null, second: null };
    let best = null, second = null;
    for (const p of profiles) {
      const distance = profileDistance(descriptor, p);
      if (best === null || distance < best.distance) { second = best; best = { name: p.name, distance }; }
      else if (second === null || distance < second.distance) second = { name: p.name, distance };
    }
    if (!best || best.distance >= threshold) return { best: null, second };
    if (second && second.distance - best.distance < MATCH_MARGIN) return { best: null, second };
    return { best, second };
  }

  // Component-wise median of several descriptors of the SAME face read
  // over a short burst: one blurry or half-turned frame can no longer
  // flip the result (Face ID reads the face many times too).
  function medianDescriptor(list) {
    const valid = (list || []).filter(d => d && d.length);
    if (!valid.length) return null;
    const size = valid[0].length;
    const out = new Array(size);
    for (let i = 0; i < size; i++) {
      const col = valid.map(d => d[i]).sort((a, b) => a - b);
      out[i] = col[Math.floor(col.length / 2)];
    }
    return out;
  }

  // Rough head pose from the 68 landmarks: turn (-1..1, 0 = facing the
  // camera) and pitch (nose height between eyes and chin, ~0.5 =
  // level). Good enough to GUIDE enrollment poses and to reject
  // turned-away frames at recognition time.
  function estimatePose(positions) {
    if (!positions || positions.length < 48) return { turn: 0, pitch: 0.5 };
    const avg = (from, to) => {
      let x = 0, y = 0;
      for (let i = from; i <= to; i++) { x += positions[i].x; y += positions[i].y; }
      const n = to - from + 1;
      return { x: x / n, y: y / n };
    };
    const eyeL = avg(36, 41), eyeR = avg(42, 47);
    const nose = positions[30], chin = positions[8];
    const eyeMidX = (eyeL.x + eyeR.x) / 2;
    const eyeDist = Math.abs(eyeR.x - eyeL.x) || 0.001;
    const eyeY = (eyeL.y + eyeR.y) / 2;
    const faceH = Math.abs(chin.y - eyeY) || 0.001;
    return {
      turn: (nose.x - eyeMidX) / eyeDist,
      pitch: (nose.y - eyeY) / faceH,
    };
  }

  // Hysteresis, same style as the age tracker: the matched name (or
  // null for "unknown") must repeat `confirmCount` times in a row
  // before the stable identity switches.
  class IdentityTracker {
    constructor(confirmCount = 2) {
      this.confirmCount = confirmCount;
      this.stableName = null;
      this.pendingName = undefined; // undefined = nothing pending
      this.pendingCount = 0;
    }

    reset() {
      this.stableName = null;
      this.pendingName = undefined;
      this.pendingCount = 0;
    }

    // Feed one match result (a name string, or null for unknown).
    // Returns { name, changed } — the STABLE identity.
    push(name) {
      const value = name || null;
      let changed = false;
      if (value === this.stableName) {
        this.pendingName = undefined;
        this.pendingCount = 0;
      } else {
        if (value === this.pendingName) {
          this.pendingCount += 1;
        } else {
          this.pendingName = value;
          this.pendingCount = 1;
        }
        if (this.pendingCount >= this.confirmCount) {
          this.stableName = value;
          this.pendingName = undefined;
          this.pendingCount = 0;
          changed = true;
        }
      }
      return { name: this.stableName, changed };
    }
  }

  const core = { MATCH_THRESHOLD, MATCH_MARGIN, euclideanDistance, averageDescriptors, bestMatch, matchDetail, profileDistance, medianDescriptor, estimatePose, IdentityTracker };
  if (typeof module !== 'undefined' && module.exports) module.exports = core;
  if (typeof window === 'undefined' || typeof document === 'undefined') return;
  window.MiloFaceIdCore = core;

  // ------------------------------------------------------------------
  // Browser runtime.
  // ------------------------------------------------------------------

  const FACE_API_SCRIPT = 'https://cdn.jsdelivr.net/npm/@vladmandic/face-api@1.7.13/dist/face-api.js';
  const MODEL_LOCAL = 'models'; // bundled weights in frontend/models/
  const MODEL_CDN = 'https://cdn.jsdelivr.net/npm/@vladmandic/face-api@1.7.13/model';
  const RECOGNIZE_INTERVAL_MS = 3000; // age sampling runs every 2.5s; offset below avoids collisions
  const START_DELAY_MS = 1400;
  const PRESENCE_STALE_MS = 4000;
  const ENROLL_SAMPLES = 10; // 5 guided poses x 2 samples (see ENROLL_POSES)

  const video = document.getElementById('cameraVideo');
  const label = document.getElementById('identityState');
  const tracker = new IdentityTracker(2);

  let profiles = [];           // [{ name, descriptor, created }]
  let childNames = {};         // { child1: 'Bin' | null, child2: ... } from the memory brain
  let facePresent = false;
  let lastPresenceAt = 0;
  let loadState = 'idle';      // idle | loading | ready | failed
  let recognizing = false;
  let enrolling = false;

  window.MiloIdentity = { name: null };

  function renderLabel() {
    if (!label) return;
    if (!facePresent) { label.textContent = '—'; return; }
    label.textContent = window.MiloIdentity.name || 'Khách';
  }

  function setIdentity(name, dispatch) {
    window.MiloIdentity = { name };
    renderLabel();
    if (dispatch) {
      window.dispatchEvent(new CustomEvent('milo:identity', { detail: { name } }));
      maybeSwitchChildProfile(name);
      // Log the recognition into the history: a person MILO knows just
      // appeared in front of the camera. The tracker only reports a
      // change (2 stable matches), so this fires once per arrival,
      // never once per recognition frame.
      if (name) {
        const child = (typeof window.MiloCurrentChild === 'function')
          ? window.MiloCurrentChild() : 'child1';
        // Like the OCR save before v1.3.11, this used to swallow every
        // failure silently (e.g. 404 on a server older than 1.3.9), so
        // the history stayed empty with no clue why. Now the result
        // is checked and a failed save says so in the face panel.
        fetch('/api/recognitions', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ child, kind: 'seen', text: `Nhận ra ${name} qua camera` }),
        }).then(async (r) => {
          const d = await r.json().catch(() => null);
          if (r.ok && d && d.ok) {
            if (window.MiloRefreshRecognitions) window.MiloRefreshRecognitions();
            if (window.MiloRefreshDiary) window.MiloRefreshDiary();
          } else {
            const st = document.getElementById('faceEnrollStatus');
            if (st) st.textContent = `Nhận ra ${name} nhưng chưa lưu được vào lịch sử (server bản cũ — mở lại run.bat bản 1.3.9 trở lên).`;
          }
        }).catch(() => {
          const st = document.getElementById('faceEnrollStatus');
          if (st) st.textContent = `Nhận ra ${name} nhưng chưa lưu được vào lịch sử (không nối được server).`;
        });
      }
    }
  }

  function clearIdentity() {
    const had = tracker.stableName !== null;
    tracker.reset();
    setIdentity(null, had);
  }

  window.addEventListener('milo:camera-presence', event => {
    facePresent = !!(event.detail && event.detail.count > 0);
    lastPresenceAt = Date.now();
    if (!facePresent) clearIdentity();
    renderLabel();
  });

  // --- server profiles -------------------------------------------------

  // Did the profile list load at all? Before v1.3.12 the panel could
  // not tell "no profiles enrolled yet" from "could not load profiles",
  // so both showed the same empty line and looked like missing data.
  let profilesLoadFailed = false;

  async function fetchProfiles() {
    try {
      const res = await fetch('/api/faces');
      const data = await res.json();
      if (data && data.ok && Array.isArray(data.faces)) { profiles = data.faces; profilesLoadFailed = false; }
      else profilesLoadFailed = true;
    } catch (e) { profilesLoadFailed = true; /* server unreachable: keep whatever we have */ }
    return profiles;
  }

  async function fetchChildNames() {
    for (const child of ['child1', 'child2']) {
      try {
        const res = await fetch('/api/memory/' + child);
        const data = await res.json();
        childNames[child] = (data && data.profile && data.profile.name) || null;
      } catch (e) { /* brain unavailable: no auto-switch */ }
    }
  }

  function maybeSwitchChildProfile(name) {
    if (!name || typeof window.MiloSelectChild !== 'function') return;
    const key = name.trim().toLowerCase();
    for (const child of ['child1', 'child2']) {
      const learned = childNames[child];
      if (learned && learned.trim().toLowerCase() === key) {
        window.MiloSelectChild(child, { silent: true });
        return;
      }
    }
  }

  // --- model loading (lazy, local weights first, CDN fallback) --------

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = src;
      s.onload = resolve;
      s.onerror = () => reject(new Error('script load failed: ' + src));
      document.head.appendChild(s);
    });
  }

  async function loadNets(base) {
    await faceapi.nets.tinyFaceDetector.loadFromUri(base);
    await faceapi.nets.faceLandmark68Net.loadFromUri(base);
    await faceapi.nets.faceRecognitionNet.loadFromUri(base);
  }

  async function ensureLoaded() {
    if (loadState === 'ready') return true;
    if (loadState === 'loading' || loadState === 'failed') return false;
    loadState = 'loading';
    try {
      if (typeof faceapi === 'undefined') await loadScript(FACE_API_SCRIPT);
      try {
        await loadNets(MODEL_LOCAL);
      } catch (localErr) {
        console.warn('[MILO FaceID] Local weights unavailable, trying CDN:', localErr);
        await loadNets(MODEL_CDN);
      }
      loadState = 'ready';
      return true;
    } catch (e) {
      loadState = 'failed';
      console.warn('[MILO FaceID] Recognition disabled (model load failed):', e);
      return false;
    }
  }

  function tinyOptions() {
    // 416 (up from 320): a larger detector input finds faces more
    // reliably and yields cleaner descriptors - worth it at a 3s
    // recognition interval.
    return new faceapi.TinyFaceDetectorOptions({ inputSize: 416, scoreThreshold: 0.5 });
  }

  // --- recognition loop --------------------------------------------------

  async function recognizeOnce() {
    if (recognizing || enrolling) return;
    // With no enrolled profiles, recognition still runs when the
    // visitors feature is on: unknown faces are its raw material.
    if (!profiles.length && !window.MiloVisitorsEnabled) return;
    if (!video || video.readyState < 2 || !video.videoWidth) return;
    if (!await ensureLoaded()) return;
    recognizing = true;
    try {
      // Burst consensus (Face ID style): read the face 3 times over
      // ~half a second, keep only clear, near-frontal frames, and match
      // the MEDIAN descriptor. One blurry or half-turned frame can no
      // longer flip who MILO thinks this is.
      const burst = [];
      for (let i = 0; i < 3; i++) {
        const results = await faceapi.detectAllFaces(video, tinyOptions())
          .withFaceLandmarks().withFaceDescriptors();
        if (results && results.length) {
          let primary = null;
          let bestArea = 0;
          for (const r of results) {
            const box = r.detection && r.detection.box;
            const area = box ? box.width * box.height : 0;
            if (area > bestArea) { bestArea = area; primary = r; }
          }
          if (primary && primary.descriptor
              && (primary.detection.score || 0) >= 0.7
              && Math.abs(estimatePose(primary.landmarks.positions).turn) <= 0.5) {
            burst.push(Array.from(primary.descriptor));
          }
        }
        if (i < 2) await new Promise(r => setTimeout(r, 160));
      }
      if (!burst.length) return;
      const descriptor = medianDescriptor(burst);
      const { best, second } = matchDetail(descriptor, profiles, MATCH_THRESHOLD);
      const match = best;
      // Raw material for the visitors feature (unknown faces included).
      window.dispatchEvent(new CustomEvent('milo:face-sample', {
        detail: { descriptor, matchedName: match ? match.name : null } }));
      const { name, changed } = tracker.push(match ? match.name : null);
      if (changed) setIdentity(name, true);
      maybeAdaptProfile(match, second, descriptor);
    } catch (e) {
      console.warn('[MILO FaceID] Recognition failed:', e);
    } finally {
      recognizing = false;
    }
  }

  // --- adaptive learning (the Face ID habit) ---------------------------
  // When MILO is VERY sure who this is (a close match with a clear win
  // over the runner-up) and this exact look is not in the profile yet,
  // the look is quietly added as a new sample. Haircuts, glasses and
  // growing up get absorbed over time instead of slowly breaking
  // recognition. Strict gates + a 10-minute throttle prevent drift.
  const ADAPT_MAX_DISTANCE = 0.45;
  const ADAPT_MIN_MARGIN = 0.12;
  const ADAPT_MIN_NOVELTY = 0.15;
  const ADAPT_INTERVAL_MS = 10 * 60 * 1000;
  const lastAdaptAt = {};

  async function maybeAdaptProfile(match, second, descriptor) {
    if (!match || match.distance > ADAPT_MAX_DISTANCE) return;
    if (second && second.distance - match.distance < ADAPT_MIN_MARGIN) return;
    const profile = profiles.find(p => p.name === match.name);
    if (!profile) return;
    const stored = (profile.descriptors && profile.descriptors.length)
      ? profile.descriptors : [profile.descriptor];
    let novelty = Infinity;
    for (const d of stored) novelty = Math.min(novelty, euclideanDistance(descriptor, d));
    if (novelty < ADAPT_MIN_NOVELTY) return; // this look is already known
    const now = Date.now();
    if (lastAdaptAt[match.name] && now - lastAdaptAt[match.name] < ADAPT_INTERVAL_MS) return;
    lastAdaptAt[match.name] = now;
    try {
      const res = await fetch('/api/faces', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: match.name, descriptor, descriptors: [descriptor] })
      });
      const data = await res.json();
      if (res.ok && data.ok) {
        console.info('[MILO FaceID] Learned a new look for', match.name);
        await fetchProfiles();
        renderProfileList();
      }
    } catch (e) { /* adaptation is best-effort only */ }
  }

  setTimeout(() => {
    setInterval(() => {
      if (!facePresent) return;
      if (Date.now() - lastPresenceAt > PRESENCE_STALE_MS) {
        facePresent = false;
        clearIdentity();
        renderLabel();
        return;
      }
      recognizeOnce();
    }, RECOGNIZE_INTERVAL_MS);
  }, START_DELAY_MS);

  // --- enrollment --------------------------------------------------------

  // Guided multi-pose enrollment (Face ID style): MILO asks for five
  // head poses and keeps 2 clear samples of each, so the profile covers
  // how the person actually looks from day to day - not five copies of
  // the same frontal frame.
  const ENROLL_POSES = [
    { key: 'straight', label: 'nhìn thẳng vào camera', ok: p => Math.abs(p.turn) <= 0.18 && p.pitch >= 0.40 && p.pitch <= 0.62 },
    { key: 'left', label: 'nghiêng mặt sang trái một chút', ok: p => p.turn <= -0.28 },
    { key: 'right', label: 'nghiêng mặt sang phải một chút', ok: p => p.turn >= 0.28 },
    { key: 'up', label: 'ngước mặt lên một chút', ok: p => p.pitch <= 0.40 },
    { key: 'down', label: 'cúi mặt xuống một chút', ok: p => p.pitch >= 0.62 },
  ];
  const ENROLL_PER_POSE = 2;

  async function enroll(name, onStatus) {
    if (enrolling) throw new Error('Đang chụp mẫu, chờ một chút nhé.');
    if (!video || video.readyState < 2 || !video.videoWidth) {
      throw new Error('Hãy bật camera và đứng trước ống kính trước khi chụp mẫu.');
    }
    if (!await ensureLoaded()) throw new Error('Không tải được model nhận diện. Kiểm tra Internet rồi thử lại.');
    enrolling = true;
    try {
      const samples = [];
      for (const pose of ENROLL_POSES) {
        let got = 0;
        let attempts = 0;
        while (got < ENROLL_PER_POSE && attempts < 40) {
          attempts += 1;
          if (onStatus) onStatus(`${name}: hãy ${pose.label}… (đã có ${samples.length + got}/${ENROLL_SAMPLES} mẫu)`);
          try {
            const result = await faceapi.detectSingleFace(video, tinyOptions())
              .withFaceLandmarks().withFaceDescriptor();
            if (result && result.descriptor) {
              // Quality gate: blurry, tiny or low-confidence faces make
              // unreliable samples - skip them and let the loop retry
              // instead of storing a bad sample that hurts accuracy.
              const det = result.detection || {};
              const box = det.box || {};
              const wideEnough = !video.videoWidth || (box.width || 0) >= video.videoWidth * 0.12;
              if ((det.score || 0) >= 0.75 && wideEnough
                  && pose.ok(estimatePose(result.landmarks.positions))) {
                samples.push(Array.from(result.descriptor));
                got += 1;
              }
            }
          } catch (e) { /* a missed frame just costs one attempt */ }
          if (got < ENROLL_PER_POSE) {
            await new Promise(r => setTimeout(r, 450));
          }
        }
        // A pose someone cannot manage costs only its own samples,
        // not the whole enrollment.
      }
      if (samples.length < 6) {
        throw new Error('Chưa chụp đủ mẫu rõ nét. Đứng gần hơn, đủ sáng, làm theo hướng dẫn từng góc mặt rồi thử lại.');
      }
      // Keep the individual samples, not just their average: matching
      // against several real samples is markedly more accurate. The
      // server merges them into the profile (re-enrolling a name ADDS
      // samples from a new day / light instead of replacing them).
      const descriptor = averageDescriptors(samples);
      const res = await fetch('/api/faces', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, descriptor, descriptors: samples })
      });
      const data = await res.json();
      if (!res.ok || !data.ok) throw new Error((data && data.error) || 'Server từ chối lưu hồ sơ.');
      await fetchProfiles();
      renderProfileList();
      return data.face;
    } finally {
      enrolling = false;
    }
  }

  async function deleteProfile(name) {
    const res = await fetch('/api/faces/' + encodeURIComponent(name), { method: 'DELETE' });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) throw new Error((data && data.error) || 'Không xoá được hồ sơ.');
    await fetchProfiles();
    if (tracker.stableName === name) clearIdentity();
    renderProfileList();
  }

  // --- enrollment panel wiring ------------------------------------------

  const nameInput = document.getElementById('faceNameInput');
  const enrollBtn = document.getElementById('faceEnrollBtn');
  const enrollStatus = document.getElementById('faceEnrollStatus');
  const profileList = document.getElementById('faceProfileList');

  function renderProfileList() {
    if (!profileList) return;
    if (profilesLoadFailed && !profiles.length) {
      profileList.textContent = 'Chưa tải được hồ sơ khuôn mặt (server chưa chạy hoặc đang chạy bản cũ?).';
      return;
    }
    if (!profiles.length) {
      profileList.textContent = 'Chưa có hồ sơ khuôn mặt nào — nhập tên rồi bấm Chụp mẫu để MILO bắt đầu nhận ra người này.';
      return;
    }
    profileList.innerHTML = '';
    for (const p of profiles) {
      const row = document.createElement('div');
      row.className = 'face-profile-row';
      const when = p.created ? new Date(p.created).toLocaleDateString('vi-VN') : '';
      const n = (p.descriptors && p.descriptors.length) || 1;
      const span = document.createElement('span');
      span.textContent = when ? `${p.name} · ${n} mẫu · lưu ngày ${when}` : `${p.name} · ${n} mẫu`;
      const del = document.createElement('button');
      del.className = 'secondary-button';
      del.textContent = 'Xoá';
      del.addEventListener('click', async () => {
        del.disabled = true;
        try {
          await deleteProfile(p.name);
          if (enrollStatus) enrollStatus.textContent = `Đã xoá hồ sơ của ${p.name}.`;
        } catch (e) {
          if (enrollStatus) enrollStatus.textContent = e.message;
          del.disabled = false;
        }
      });
      row.appendChild(span);
      row.appendChild(del);
      profileList.appendChild(row);
    }
  }

  if (enrollBtn) {
    enrollBtn.addEventListener('click', async () => {
      const name = (nameInput && nameInput.value || '').trim();
      if (!name) {
        if (enrollStatus) enrollStatus.textContent = 'Hãy nhập tên người cần lưu trước (ví dụ: Bin, Bố, Mẹ, Ông, Bà).';
        if (nameInput) nameInput.focus();
        return;
      }
      enrollBtn.disabled = true;
      if (enrollStatus) enrollStatus.textContent = `Đang chụp mẫu cho ${name}… Nhìn thẳng vào camera, rồi hơi nghiêng trái, nghiêng phải nhé.`;
      try {
        const face = await enroll(name, (text) => {
          if (enrollStatus) enrollStatus.textContent = text;
        });
        const total = face && face.sample_count;
        if (enrollStatus) enrollStatus.textContent = (total && total > ENROLL_SAMPLES)
          ? `Xong! Đã thêm mẫu cho ${name} (tổng ${total} mẫu) — càng nhiều mẫu ở nhiều ngày/ánh sáng, MILO nhận ra ${name} càng chuẩn.`
          : `Xong! Từ giờ MILO sẽ nhận ra ${name} và chào bằng tên.`;
        if (nameInput) nameInput.value = '';
      } catch (e) {
        if (enrollStatus) enrollStatus.textContent = e.message;
      } finally {
        enrollBtn.disabled = false;
      }
    });
  }

  window.MiloFaceId = {
    enroll,
    deleteProfile,
    reloadProfiles: async () => { await fetchProfiles(); renderProfileList(); return profiles; },
    getProfiles: () => profiles
  };

  fetchProfiles().then(renderProfileList);
  fetchChildNames();
  setInterval(fetchChildNames, 60 * 1000);
  renderLabel();
  console.info('[MILO FaceID] Face recognition armed (opt-in enrollment; runs only when profiles exist).');
})();
