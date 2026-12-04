// MILO G2/G3 wiring: connects MiloVoice (mic) + MiloAI (backend) to the UI.
import { MiloVoice } from './voice.js';
import { MiloAI } from './ai-client.js';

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
function speak(text, mood) {
  const miloText = $('miloText');
  if (miloText) miloText.textContent = text;
  const avatar = $('avatar');
  if (avatar) avatar.dataset.state = mood || 'speaking';
  window.dispatchEvent(new CustomEvent('milo:speak', { detail: { text } }));
  if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = /[a-z]{3,}/i.test(text) && !/[à-ỹ]/i.test(text) ? 'en-US' : 'vi-VN';
    u.rate = 0.96; u.pitch = 1.08;
    u.onend = () => { if (avatar) avatar.dataset.state = 'happy'; };
    window.speechSynthesis.speak(u);
  }
}

async function handleChildSpeech(text) {
  $('transcript').textContent = `Trẻ nói: “${text}”`;
  const avatar = $('avatar');
  if (avatar) avatar.dataset.state = 'thinking';
  try {
    const data = await ai.chat(text, { child: currentChild(), activity: currentActivity() });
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
  onInterim: (t) => { $('transcript').textContent = `Đang nghe: “${t}…”`; const a = $('avatar'); if (a) a.dataset.state = 'listening'; },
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
  voice.stop();
  $('micStartBtn').disabled = false; $('micStopBtn').disabled = true;
});
$('langViBtn').addEventListener('click', () => { voice.setLang('vi-VN'); $('micLangLabel').textContent = 'Tiếng Việt'; });
$('langEnBtn').addEventListener('click', () => { voice.setLang('en-US'); $('micLangLabel').textContent = 'English'; });
window.addEventListener('beforeunload', () => voice.stop());

ai.loadStatus().then((s) => {
  const el = $('aiStatus');
  if (s && s.ok) {
    el.textContent = s.ai_configured ? (s.ai_provider === 'meta' ? 'AI: Muse (Meta)' : 'AI: OpenAI') : 'AI: dự phòng offline';
    el.classList.toggle('on', !!s.ai_configured);
    el.classList.toggle('off', !s.ai_configured);
    $('aiEngine').textContent = s.ai_configured ? (s.ai_provider === 'meta' ? 'Muse (Meta API)' : 'OpenAI') : 'Não dự phòng (offline)';
  } else {
    el.textContent = 'AI: không thấy server';
    $('aiEngine').textContent = 'server-unreachable';
  }
});
