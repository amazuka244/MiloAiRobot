// MILO Regular Visitors — people who often come to the house.
//
// A visitor starts as "Người không tên": when an unknown face keeps
// showing up on camera, MILO quietly remembers their face (only the
// 128-number descriptor, in data/visitors.json on this machine — no
// photo is ever stored, nothing leaves the machine). From then on MILO
// counts their visits and greets them by name when it knows it.
//
// The name comes from listening, not from a form: while that unnamed
// person is on camera, if anyone calls them by name ("Chào cô Lan!",
// "Bác Hùng ơi!", "Đây là anh Tuấn"), MILO extracts the name from the
// spoken sentence and attaches it to the face on the spot. Parents can
// rename or delete any visitor from the panel at any time.
(() => {
  'use strict';

  // ------------------------------------------------------------------
  // Pure logic (no DOM) — exported for unit tests via module.exports.
  // ------------------------------------------------------------------

  const ROLE_WORDS = ['cô', 'chú', 'bác', 'anh', 'chị', 'em', 'ông', 'bà',
                      'thầy', 'dì', 'cậu', 'mợ', 'dượng', 'bạn'];
  const STOP_WORDS = new Set(['ơi', 'này', 'kia', 'đó', 'đây', 'rồi', 'nhé',
    'nha', 'ạ', 'không', 'gì', 'ai', 'nào', 'thế', 'vậy', 'là', 'của', 'với',
    'cho', 'đi', 'đến', 'về', 'nhà', 'mình', 'bé', 'con', 'người', 'khách',
    'mẹ', 'bố', 'ông', 'bà', 'cô', 'chú', 'bác', 'anh', 'chị', 'em', 'thầy',
    'dì', 'cậu', 'mợ', 'dượng', 'bạn', 'chào', 'xin', 'tên', 'gọi', 'ơi',
    'giáo', 'ngoại', 'nội', 'ra', 'vào', 'lại', 'lên', 'xuống', 'giúp',
    'xem', 'nghe', 'nói', 'chơi', 'ăn', 'uống', 'ngủ', 'ngồi', 'đứng',
    'chạy', 'làm', 'lấy', 'đưa', 'mở', 'đóng']);
  const WORD = '[a-zà-ỹ]+';
  const ROLE = '(?:' + ROLE_WORDS.join('|') + ')';

  function clean(text) {
    return (' ' + (text || '').toLowerCase() + ' ')
      .replace(/[^a-zà-ỹ\s]/g, ' ')
      .replace(/\s+/g, ' ');
  }

  // Take up to two words from a capture, stopping at the first stop-word.
  // Only "anh" can be the SECOND word of a real name ("Lan Anh",
  // "Tuấn Anh") — other role words ("bạn", "chị", "cô"...) never are.
  // Returns the name Capitalized, or null.
  function nameFromCapture(capture, knownNames) {
    const words = (capture || '').trim().split(/\s+/).filter(Boolean);
    const out = [];
    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      if (i === 0 && (STOP_WORDS.has(w) || ROLE_WORDS.includes(w))) break;
      if (i > 0 && STOP_WORDS.has(w) && w !== 'anh') break;
      out.push(w);
      if (out.length >= 2) break;
    }
    if (!out.length) return null;
    const name = out.map(w => w[0].toUpperCase() + w.slice(1)).join(' ');
    const lower = name.toLowerCase();
    if ((knownNames || []).some(n => (n || '').trim().toLowerCase() === lower)) return null;
    if (ROLE_WORDS.includes(lower)) return null;
    return name;
  }

  // Hear a name in a spoken sentence. Vietnamese speech recognition
  // returns lowercase text, so matching relies on role words and the
  // calling particle "ơi", never on capitalisation.
  function extractName(text, knownNames) {
    const t = clean(text);
    const patterns = [
      new RegExp('(?:chào|hello|hi)\\s+(?:' + ROLE + '\\s+)?(' + WORD + '(?:\\s+' + WORD + ')?)'),
      new RegExp('(?:đây là|kia là|đó là)\\s+(?:' + ROLE + '\\s+)?(' + WORD + '(?:\\s+' + WORD + ')?)'),
      new RegExp(ROLE + '\\s+(' + WORD + ')\\s+ơi'),
      new RegExp('tên\\s+(?:của\\s+)?(?:' + ROLE + '\\s+)?(?:là\\s+)?(' + WORD + '(?:\\s+' + WORD + ')?)'),
      new RegExp('gọi\\s+(?:' + ROLE + '\\s+)?(' + WORD + '(?:\\s+' + WORD + ')?)'),
      new RegExp('(' + WORD + ')\\s+ơi'),
    ];
    for (const re of patterns) {
      const m = t.match(re);
      if (m) {
        const name = nameFromCapture(m[1], knownNames);
        if (name) return name;
      }
    }
    return null;
  }

  const core = { extractName, nameFromCapture };
  if (typeof module !== 'undefined' && module.exports) module.exports = core;
  if (typeof window === 'undefined' || typeof document === 'undefined') return;
  window.MiloVisitorsCore = core;
  // Tell faceid.js to keep recognising even when nobody is enrolled:
  // unknown faces are the raw material of this feature.
  window.MiloVisitorsEnabled = true;

  // ------------------------------------------------------------------
  // Browser runtime.
  // ------------------------------------------------------------------

  const $ = (id) => document.getElementById(id);
  const SAMPLES_TO_IDENTIFY = 3;   // ~9s of stable unknown face -> check the server
  const SAMPLES_TO_ENROLL = 5;     // ~15s -> remember this face as a new visitor
  const GREET_COOLDOWN_MS = 30 * 60 * 1000;

  let samples = [];                // descriptors of the current unknown face
  let sightingDone = false;        // asked the server about this visit's face
  let currentVisitor = null;       // {id, name, ...} of the face on camera now
  let knownNames = [];             // children's + enrolled names: never attach these
  let lastGreeted = {};            // visitor id -> timestamp of last greeting

  function currentChild() {
    try { return typeof window.MiloCurrentChild === 'function' ? window.MiloCurrentChild() : 'child1'; }
    catch (_) { return 'child1'; }
  }

  function say(text, mood) {
    const el = $('miloText');
    if (el) el.textContent = text;
    const avatar = $('avatar');
    if (avatar) avatar.dataset.state = mood || 'speaking';
    window.dispatchEvent(new CustomEvent('milo:speak', { detail: { text } }));
    if (typeof window.MiloSpeak === 'function') {
      window.MiloSpeak(text, {
        onend: () => { if (avatar) avatar.dataset.state = 'happy'; },
        onerror: () => { if (avatar) avatar.dataset.state = 'happy'; },
      });
    }
  }

  function average(list) {
    const core = window.MiloFaceIdCore;
    return core && core.averageDescriptors ? core.averageDescriptors(list) : null;
  }

  async function refreshKnownNames() {
    const names = [];
    for (const child of ['child1', 'child2']) {
      try {
        const d = await (await fetch('/api/memory/' + child)).json();
        if (d && d.profile && d.profile.name) names.push(d.profile.name);
      } catch (_) {}
    }
    try {
      const profiles = window.MiloFaceId ? window.MiloFaceId.getProfiles() : [];
      for (const p of profiles || []) names.push(p.name);
    } catch (_) {}
    knownNames = names;
  }

  function setStatus(msg) {
    const el = $('visitorStatus');
    if (el) el.textContent = msg || '';
  }

  function logRecognition(text) {
    fetch('/api/recognitions', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ child: currentChild(), kind: 'seen', text }) })
      .then(() => {
        if (window.MiloRefreshRecognitions) window.MiloRefreshRecognitions();
        if (window.MiloRefreshDiary) window.MiloRefreshDiary();
      }).catch(() => {});
  }

  function resetVisit() {
    samples = [];
    sightingDone = false;
    currentVisitor = null;
  }

  async function handleFaceSample(e) {
    const d = (e && e.detail) || {};
    if (d.matchedName) { resetVisit(); return; } // enrolled family, not a visitor
    if (!d.descriptor) return;
    samples.push(d.descriptor);
    if (samples.length > SAMPLES_TO_ENROLL) samples = samples.slice(-SAMPLES_TO_ENROLL);
    if (!sightingDone && samples.length >= SAMPLES_TO_IDENTIFY) {
      sightingDone = true;
      const avg = average(samples);
      if (!avg) return;
      try {
        const res = await fetch('/api/visitors/sighting', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ descriptor: avg }),
        });
        const data = await res.json();
        if (data && data.ok && data.matched && data.visitor) {
          currentVisitor = data.visitor;
          const now = Date.now();
          if (currentVisitor.name && (now - (lastGreeted[currentVisitor.id] || 0)) > GREET_COOLDOWN_MS) {
            lastGreeted[currentVisitor.id] = now;
            say(`Chào ${currentVisitor.name}! Lâu rồi mới gặp, MILO nhớ bạn lắm.`, 'happy');
            fetch('/api/diary', { method: 'POST', headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ child: currentChild(), kind: 'seen',
                                     text: `${currentVisitor.name} đến chơi` }) }).catch(() => {});
          } else if (!currentVisitor.name) {
            // A familiar face without a name yet: still one history line
            // per visit, so parents can see who keeps coming by.
            fetch('/api/recognitions', { method: 'POST', headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ child: currentChild(), kind: 'seen',
                                     text: 'Người hay đến nhà đến chơi (chưa biết tên)' }) }).catch(() => {});
          }
          renderList();
        }
      } catch (_) { /* server unreachable: try again next visit */ }
      return;
    }
    if (sightingDone && !currentVisitor && samples.length >= SAMPLES_TO_ENROLL) {
      // A stranger who keeps coming: remember the face, still unnamed.
      // First time MILO sees them and they are not in any data, they
      // are saved as a guest — and the save is logged to the history,
      // so parents can actually see it happened (before v1.3.13 the
      // save happened silently and nothing showed up anywhere).
      const avg = average(samples);
      if (!avg) return;
      try {
        const res = await fetch('/api/visitors', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ descriptor: avg }),
        });
        const data = await res.json().catch(() => null);
        if (res.ok && data && data.ok && data.visitor) {
          currentVisitor = data.visitor;
          setStatus('MILO vừa lưu một người hay đến nhà (chưa biết tên).');
          logRecognition('MILO vừa lưu một người hay đến nhà (chưa biết tên)');
          renderList();
        } else {
          setStatus('Chưa lưu được người này (server bản cũ hoặc chưa chạy?).');
        }
      } catch (_) {
        setStatus('Chưa lưu được người này (không nối được server).');
      }
    }
  }

  async function handleChildSpeech(e) {
    const text = (e && e.detail && e.detail.text) || '';
    if (!text) return;
    const name = extractName(text, knownNames);
    if (!name) return;
    if (!currentVisitor) return;             // nobody on camera to attach it to
    if (currentVisitor.name) return;         // this face already has a name
    try {
      const res = await fetch(`/api/visitors/${encodeURIComponent(currentVisitor.id)}/name`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      });
      const data = await res.json();
      if (res.ok && data && data.ok && data.visitor) {
        currentVisitor = data.visitor;
        say(`À, bạn tên là ${name} — MILO nhớ rồi nhé! Từ giờ gặp ${name} là MILO chào ngay.`, 'happy');
        fetch('/api/diary', { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ child: currentChild(), kind: 'learned',
                                 text: `Tên người hay đến nhà: ${name}` }) }).catch(() => {});
        // After the name is saved, update everywhere: the history gets
        // a line too (not just the diary), and the panel refreshes so
        // the guest shows with their name at once.
        logRecognition(`Đã biết tên người hay đến nhà: ${name}`);
        setStatus(`Đã lưu tên ${name} cho người hay đến nhà.`);
        renderList();
      }
    } catch (_) {}
  }

  async function renderList() {
    const list = $('visitorList');
    if (!list) return;
    try {
      const data = await (await fetch('/api/visitors')).json();
      const visitors = (data && data.visitors) || [];
      if (!visitors.length) {
        list.textContent = 'Chưa có ai. Khi một người lạ xuất hiện trước camera vài lần, MILO sẽ tự nhớ mặt họ ở đây.';
        return;
      }
      list.innerHTML = '';
      for (const v of visitors) {
        const row = document.createElement('div');
        row.className = 'visitor-row';
        const avatar = document.createElement('span');
        avatar.className = 'visitor-avatar';
        avatar.textContent = (v.name || '?')[0];
        const info = document.createElement('span');
        const last = v.last_seen ? new Date(v.last_seen).toLocaleDateString('vi-VN') : '';
        info.textContent = v.name
          ? `${v.name} · đến ${v.visits} lần · lần cuối ${last}`
          : `Người không tên · đến ${v.visits} lần · lần cuối ${last}`;
        const rename = document.createElement('button');
        rename.className = 'secondary-button';
        rename.textContent = 'Đặt tên';
        rename.addEventListener('click', async () => {
          const name = (prompt('Tên của người này là gì?', v.name || '') || '').trim();
          if (!name) return;
          // After the name is saved, update: check the result, refresh
          // the list, and log it — before v1.3.13 this fired blindly,
          // so a failed save left the old name with no explanation.
          try {
            const res = await fetch(`/api/visitors/${encodeURIComponent(v.id)}/name`, {
              method: 'POST', headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ name }),
            });
            const data = await res.json().catch(() => null);
            if (res.ok && data && data.ok) {
              if (currentVisitor && currentVisitor.id === v.id) currentVisitor.name = name;
              setStatus(`Đã đặt tên: ${name}.`);
              logRecognition(`Đã đặt tên cho người hay đến nhà: ${name}`);
            } else {
              setStatus('Chưa đặt tên được (server bản cũ hoặc chưa chạy?).');
            }
          } catch (_) {
            setStatus('Chưa đặt tên được (không nối được server).');
          }
          renderList();
        });
        const del = document.createElement('button');
        del.className = 'secondary-button';
        del.textContent = 'Xoá';
        del.addEventListener('click', async () => {
          await fetch(`/api/visitors/${encodeURIComponent(v.id)}`, { method: 'DELETE' });
          if (currentVisitor && currentVisitor.id === v.id) currentVisitor = null;
          renderList();
        });
        row.appendChild(avatar);
        row.appendChild(info);
        row.appendChild(rename);
        row.appendChild(del);
        list.appendChild(row);
      }
    } catch (_) {
      list.textContent = 'Chưa đọc được danh sách (server chưa chạy?).';
    }
  }

  window.addEventListener('milo:face-sample', handleFaceSample);
  window.addEventListener('milo:child-speech', handleChildSpeech);
  window.addEventListener('milo:camera-presence', (e) => {
    if (!e.detail || e.detail.count === 0) resetVisit();
  });

  refreshKnownNames();
  setInterval(refreshKnownNames, 60 * 1000);
  renderList();
  setInterval(renderList, 60 * 1000);
  console.info('[MILO Visitors] Regular-visitor recognition armed.');
})();
