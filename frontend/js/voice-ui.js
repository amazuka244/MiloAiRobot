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
    // Neural voice from the server (tts.js); it falls back to the
    // browser voice itself when no TTS engine is available.
    window.MiloSpeak(text, {
      lang,
      onend: () => { if (avatar) avatar.dataset.state = 'happy'; },
    });
  } else if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = lang;
    u.rate = 0.96; u.pitch = 1.08;
    u.onend = () => { if (avatar) avatar.dataset.state = 'happy'; };
    window.speechSynthesis.speak(u);
  }
  // If MILO asked something and the child stays silent, MILO will ask
  // again - playfully clingy, max 2 times (see nudge.js).
  if (!fromNudge && (text.includes('?') || text.includes('nhỉ'))) nudge.arm();
}

async function handleChildSpeech(text) {
  nudge.cancel();
  // Visitors listen for names being called ("Chào cô Lan!").
  window.dispatchEvent(new CustomEvent('milo:child-speech', { detail: { text } }));
  $('transcript').textContent = `Trẻ nói: “${text}”`;
  const avatar = $('avatar');
  if (avatar) avatar.dataset.state = 'thinking';
  try {
    const data = await ai.chat(text, { child: currentChild(), activity: currentActivity() });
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

const voice = new MiloVoice({
  onTranscript: handleChildSpeech,
  onInterim: (t) => { nudge.cancel(); $('transcript').textContent = `Đang nghe: “${t}…”`; const a = $('avatar'); if (a) a.dataset.state = 'listening'; },
  onLevel: (v) => { $('micLevel').value = Math.round(v * 100); },
  onState: (t) => { $('micState').textContent = t; },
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
    // server has no engine, MILO falls back to the robotic browser
    // voice - say so plainly instead of letting it sound "unfixed".
    const ve = $('voiceEngine');
    if (ve) {
      if (s.tts && s.tts.label) {
        ve.textContent = s.tts.label;
        ve.style.color = s.tts.engine === 'browser-fallback' ? '#c0392b' : '';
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
