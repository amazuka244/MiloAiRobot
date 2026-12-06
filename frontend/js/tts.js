// MILO neural TTS client.
//
// MILO speaks ONLY with a neural voice from the local server (/api/tts)
// - OpenAI TTS or Microsoft Edge neural voices, bright and kid-friendly.
// Default voices: Hoài My (vi) and Ana (en). The old robotic browser
// voice (speechSynthesis) was removed in v1.3.9: when the server has no
// TTS engine (HTTP 503) or is unreachable, MILO simply stays silent and
// the page says why (voice badge + a toast) instead of ever sounding
// like a robot again.
//
// Plain script (not a module): loaded before app.js and voice-ui.js.
//   window.MiloSpeak(text, { lang, onend, onerror })
//   window.MiloStopSpeak()
(() => {
  let audio = null;      // one shared Audio element for all speech
  let objectUrl = null;  // object URL of the MP3 currently loaded
  let lastNoVoiceAt = 0; // throttle the "no voice" toast to one per 10s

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

  function noVoice(onerror) {
    // No neural voice right now: stay silent, tell the page why (the
    // app shows a toast), and always call onerror so the speaking
    // state resets instead of getting stuck.
    const now = Date.now();
    if (now - lastNoVoiceAt > 10000) {
      lastNoVoiceAt = now;
      window.dispatchEvent(new CustomEvent('milo:no-voice'));
    }
    if (onerror) onerror();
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
      audio.onerror = () => noVoice(onerror);
      const played = audio.play();
      if (played && played.catch) {
        played.catch(() => noVoice(onerror));
      }
    }).catch(() => noVoice(onerror));
  };

  window.MiloStopSpeak = function () {
    stopAudio();
  };
})();
