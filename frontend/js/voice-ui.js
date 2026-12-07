// MILO G2/G3 wiring: connects MiloVoice (mic) + MiloAI (backend) to the UI.
import { MiloVoice } from './voice.js';
import { MiloAI } from './ai-client.js';
import { MiloNudge } from './nudge.js';

const $ = (id) => document.getElementById(id);
const ai = new MiloAI();

function currentChild() {
  const el = document.querySelector('.child-card.selected');
  return el ? el.dataset.child : 'child1';
}
function currentActivity() {
  const el = document.querySelector('.activity.active');
  return el ? el.dataset.activity : 'chat';
}
const nudge = new MiloNudge((line) => speak(line.text, line.mood, true));
window.MiloCurrentChild = currentChild; // shared by diary.js / ocr.js
window.MiloNudgeCancel = () => nudge.cancel();

function speak(text, mood, fromNudge = false) {
  const miloText = $('miloText');
  if (miloText) miloText.textContent = text;
  const avatar = $('avatar');
  if (avatar) avatar.dataset.state = mood || 'speaking';
  window.dispatchEvent(new CustomEvent('milo:speak', { detail: { text } }));
  const lang = /[a-z]{3,}/i.test(text) && !/[à-ỹ]/i.test(text) ? 'en-US' : 'vi-VN';
  if (typeof window.MiloSpeak === 'function') {
    // Neural voice from the server (tts.js). No neural engine means
    // MILO stays silent - the robotic browser voice was removed in v1.3.9.
    window.MiloSpeak(text, {
      lang,
      onend: () => { if (avatar) avatar.dataset.state = 'happy'; },
      onerror: () => { if (avatar) avatar.dataset.state = 'happy'; },
    });
  }
  // If MILO asked something and the child stays silent, MILO will ask
  // again - playfully clingy, max 2 times (see nudge.js).
  if (!fromNudge && (text.includes('?') || text.includes('nhỉ'))) nudge.arm();
}

async function handleChildSpeech(text) {
  nudge.cancel();
  lastFinalAt = Date.now();
  lastHeardLogged = text; // the final is logged server-side via /api/chat
  // Visitors listen for names being called ("Chào cô Lan!").
  window.dispatchEvent(new CustomEvent('milo:child-speech', { detail: { text } }));
  $('transcript').textContent = `Trẻ nói: “${text}”`;
  const avatar = $('avatar');
  if (avatar) avatar.dataset.state = 'thinking';
  try {
    const data = await ai.chat(text, { child: currentChild(), activity: currentActivity(), visual: window.MiloVisualContext || null });
    refreshBrain();
    if (window.MiloRefreshDiary) window.MiloRefreshDiary();
    $('aiEngine').textContent = data.engine === 'meta' ? 'Muse (Meta API)' : data.engine === 'openai' ? 'OpenAI' : 'Não dự phòng (offline)';
    speak(data.text, data.mood);
  } catch (e) {
    $('transcript').textContent = 'Lỗi AI: ' + e.message;
    if (avatar) avatar.dataset.state = 'idle';
  }
}
// Expose for app.js (typed quick-test also goes through G3).
window.MiloHandleSpeech = handleChildSpeech;

// What MILO hears while listening must reach the log, even when the
// recognizer never produces a final sentence: an interim line that
// stays unchanged for 2s gets saved as "Nghe" in the diary. A final
// sentence arriving first suppresses it, so nothing is logged twice.
let lastFinalAt = 0;
let lastHeardLogged = '';
let interimTimer = 0;
function logHeardLater(text) {
  clearTimeout(interimTimer);
  interimTimer = setTimeout(() => {
    if (!text || text === lastHeardLogged) return;
    if (Date.now() - lastFinalAt < 2000) return; // a final just came in
    lastHeardLogged = text;
    fetch('/api/diary', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ child: currentChild(), kind: 'heard', text }) })
      .then(() => { if (window.MiloRefreshDiary) window.MiloRefreshDiary(); })
      .catch(() => {});
  }, 2000);
}

const voice = new MiloVoice({
  onTranscript: handleChildSpeech,
  onInterim: (t) => { nudge.cancel(); $('transcript').textContent = `Đang nghe: “${t}…”`; const a = $('avatar'); if (a) a.dataset.state = 'listening'; logHeardLater(t); },
  onLevel: (v) => { $('micLevel').value = Math.round(v * 100); },
  onState: (t) => { $('micState').textContent = t; },
  // Recognition errors used to be silent: the child talked, nothing
  // showed, nobody knew why. Now the reason shows right under the mic.
  onSttError: (code, msg) => { $('transcript').textContent = `Nhận dạng lỗi (${code}): ${msg}`; },
});

$('micStartBtn').addEventListener('click', async () => {
  try {
    await voice.start();
    $('micStartBtn').disabled = true; $('micStopBtn').disabled = false;
  } catch (e) {
    $('micState').textContent = 'Không mở được micro: ' + e.message;
  }
});
$('micStopBtn').addEventListener('click', () => {
  nudge.cancel();
  voice.stop();
  $('micStartBtn').disabled = false; $('micStopBtn').disabled = true;
});
$('langViBtn').addEventListener('click', () => { voice.setLang('vi-VN'); $('micLangLabel').textContent = 'Tiếng Việt'; });
$('langEnBtn').addEventListener('click', () => { voice.setLang('en-US'); $('micLangLabel').textContent = 'English'; });
window.addEventListener('beforeunload', () => voice.stop());
// Camera greeting also counts as MILO asking: arm the nudge timer, and
// cancel it if the child walks away (presence lost).
window.addEventListener('milo:camera-greeting', () => nudge.arm());
window.addEventListener('milo:context-question', (e) => { if (e.detail && e.detail.text) speak(e.detail.text, 'speaking'); });
window.addEventListener('milo:context-question', (e) => {
  if (!e.detail || !e.detail.context) return;
  fetch('/api/diary', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ child: currentChild(), kind: 'seen', text: `Bé: ${e.detail.context}` }) }).catch(() => {});
});
window.addEventListener('milo:camera-presence', (e) => { if (!e.detail || e.detail.count === 0) nudge.cancel(); });

async function refreshBrain() {
  const el = $('brainProfile');
  if (!el) return;
  try {
    const r = await fetch('/api/memory/' + currentChild());
    const d = await r.json();
    const p = d.profile || {};
    const facts = Object.entries(p.facts || {}).map(([k, vs]) => `${k}: ${vs.join(', ')}`).join(' · ');
    const per = p.personality || {};
    el.textContent =
      `Tên: ${p.name || 'chưa biết'}${p.age ? ' · Tuổi: ' + p.age : ''}` +
      (facts ? ` · ${facts}` : '') +
      (per.favourite_topics && per.favourite_topics.length ? ` · Chủ đề ưa thích: ${per.favourite_topics.join(', ')}` : '') +
      (per.messages_total ? ` · Đã trò chuyện: ${per.messages_total} câu` : ' · Chưa có cuộc trò chuyện nào được lưu');
  } catch (_) { el.textContent = 'Chưa đọc được trí nhớ (server chưa chạy?).'; }
}
$('brainRefreshBtn').addEventListener('click', refreshBrain);
$('brainWipeBtn').addEventListener('click', async () => {
  await fetch('/api/memory/' + currentChild(), { method: 'DELETE' });
  refreshBrain();
});
document.querySelectorAll('.child-card').forEach(b => b.addEventListener('click', () => setTimeout(refreshBrain, 50)));
refreshBrain();

loadVoicePicker();

// Voice picker: two dropdowns (Vietnamese / English Edge neural voices)
// + one for OpenAI when a key is configured. The choice is saved to the
// server and takes effect at once; the badge above shows the active voice.
// If edge-tts is not installed, the dropdowns stay disabled and the hint
// says exactly what to do - that is why the voice is still the robot one.
async function loadVoicePicker() {
  const vi = $('voiceViSelect'), en = $('voiceEnSelect'),
        oa = $('voiceOpenaiSelect'), oaLabel = $('voiceOpenaiLabel'),
        hint = $('voiceHint');
  if (!vi || !en) return;
  // If the page is new but the RUNNING server is old (new files extracted
  // over a still-running old server), /api/voices does not exist yet and
  // the dropdowns would be silently empty. Say why, right inside the
  // dropdowns, instead of leaving them blank.
  let v = null, loadError = null;
  try {
    const r = await fetch('/api/voices');
    if (!r.ok) loadError = 'old-server';
    else v = await r.json();
  } catch (e) {
    loadError = 'no-server';
  }
  if (loadError || !v || !v.ok) {
    const msg = loadError === 'old-server'
      ? 'Server đang chạy là bản cũ — tắt server rồi mở lại run.bat bản 1.3.1 trở lên'
      : 'Không nối được server — mở run.bat rồi tải lại trang (F5)';
    [vi, en].forEach(sel => {
      sel.innerHTML = '';
      const o = document.createElement('option');
      o.textContent = msg; o.disabled = true; sel.appendChild(o);
      sel.disabled = true;
    });
    if (hint) hint.textContent = msg + '.';
    return;
  }
  const fill = (sel, list, current) => {
    sel.innerHTML = '';
    list.forEach(({id, label}) => {
      const o = document.createElement('option');
      o.value = id; o.textContent = label; sel.appendChild(o);
    });
    sel.value = current;
  };
  fill(vi, v.edge.vi, v.current.vi);
  fill(en, v.edge.en, v.current.en);
  if (v.openai_configured) {
    oaLabel.hidden = false; oa.hidden = false;
    fill(oa, v.openai, v.current.openai);
  }
  const edgeMissing = !v.edge_installed;
  [vi, en].forEach(s => { s.disabled = edgeMissing; });
  if (hint) {
    if (!edgeMissing) {
      hint.textContent = 'Đã chọn là dùng ngay, không cần khởi động lại server.';
    } else {
      // Show the exact reason the neural voice is missing (from the
      // server: the import error + pip status), so Richard can see it
      // right here instead of guessing from the black window.
      const err = v.tts && v.tts.edge_import_error;
      const pip = v.pip ? ' | ' + v.pip : '';
      hint.textContent = 'Chưa có giọng neural. ' +
        (err ? 'Lý do: ' + err + '.' : 'edge-tts chưa được cài.') +
        ' Tắt server rồi mở lại run.bat bản mới nhất để nó tự cài lại.' + pip;
    }
  }
  const save = async (field, value) => {
    const r = await fetch('/api/voice', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({[field]: value})});
    const d = await r.json().catch(() => null);
    if (d && d.ok && d.tts) {
      const ve = $('voiceEngine');
      if (ve) {
        ve.textContent = d.tts.label;
        ve.style.color = d.tts.engine === 'none' ? '#c0392b' : '';
      }
    }
  };
  vi.addEventListener('change', () => save('voice_vi', vi.value));
  en.addEventListener('change', () => save('voice_en', en.value));
  oa.addEventListener('change', () => save('voice_openai', oa.value));
}

ai.loadStatus().then((s) => {
  const el = $('aiStatus');
  if (s && s.ok) {
    el.textContent = s.ai_configured ? (s.ai_provider === 'meta' ? 'AI: Muse (Meta)' : 'AI: OpenAI') : 'AI: dự phòng offline';
    el.classList.toggle('on', !!s.ai_configured);
    el.classList.toggle('off', !s.ai_configured);
    $('aiEngine').textContent = s.ai_configured ? (s.ai_provider === 'meta' ? 'Muse (Meta API)' : 'OpenAI') : 'Não dự phòng (offline)';
    // App version badge (topbar): the single number that tells Richard
    // whether the fix he asked for is in the copy he is running.
    const av = $('appVersion');
    if (av) av.textContent = 'v' + (s.version || '?');
    // Voice badge: show which TTS engine is really active. When the
    // server has no engine there is no voice at all (the robotic
    // browser voice was removed in v1.3.9) - say so plainly.
    const ve = $('voiceEngine');
    if (ve) {
      if (s.tts && s.tts.label) {
        ve.textContent = s.tts.label;
        ve.style.color = s.tts.engine === 'none' ? '#c0392b' : '';
      } else {
        ve.textContent = 'Không rõ (cũ)';
      }
    }
  } else {
    el.textContent = 'AI: không thấy server';
    $('aiEngine').textContent = 'server-unreachable';
    const ve = $('voiceEngine');
    if (ve) ve.textContent = 'server-unreachable';
  }
});
