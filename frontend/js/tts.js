// MILO neural TTS client.
//
// The browser's built-in Vietnamese voice (old robotic Windows voice) is
// muffled and hard for kids to follow, so MILO asks the local server
// (/api/tts) for a neural-voice MP3 instead - OpenAI TTS or Microsoft
// Edge neural voices, bright and kid-friendly. If the server has no TTS
// engine (HTTP 503), is unreachable, or the MP3 fails to play, this falls
// back to speechSynthesis with the old settings so MILO never goes
// silent.
//
// Plain script (not a module): loaded before app.js and voice-ui.js.
//   window.MiloSpeak(text, { lang, onend, onerror })
//   window.MiloStopSpeak()
(() => {
  let audio = null;      // one shared Audio element for all speech
  let objectUrl = null;  // object URL of the MP3 currently loaded

  function stopAudio() {
    if (audio) {
      try { audio.pause(); audio.currentTime = 0; } catch (_) {}
      audio.onended = null;
      audio.onerror = null;
    }
    if (objectUrl) {
      URL.revokeObjectURL(objectUrl);
      objectUrl = null;
    }
  }

  function fallbackSpeak(text, lang, onend, onerror) {
    if (!('speechSynthesis' in window)) {
      if (onerror) onerror();
      return;
    }
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = lang && String(lang).toLowerCase().startsWith('en') ? 'en-US' : 'vi-VN';
    u.rate = 0.94;
    u.pitch = 1.08;
    u.onend = () => { if (onend) onend(); };
    u.onerror = () => { if (onerror) onerror(); };
    window.speechSynthesis.speak(u);
  }

  window.MiloSpeak = function (text, opts) {
    const { lang, onend, onerror } = opts || {};
    if (!text) { if (onerror) onerror(); return; }
    window.MiloStopSpeak();
    fetch('/api/tts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: text, lang: lang || '' }),
    }).then((resp) => {
      if (!resp.ok) throw new Error('tts http ' + resp.status);
      return resp.blob();
    }).then((blob) => {
      stopAudio();
      if (!audio) audio = new Audio();
      objectUrl = URL.createObjectURL(blob);
      audio.src = objectUrl;
      audio.onended = () => { if (onend) onend(); };
      audio.onerror = () => fallbackSpeak(text, lang, onend, onerror);
      const played = audio.play();
      if (played && played.catch) {
        played.catch(() => fallbackSpeak(text, lang, onend, onerror));
      }
    }).catch(() => fallbackSpeak(text, lang, onend, onerror));
  };

  window.MiloStopSpeak = function () {
    stopAudio();
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  };
})();
