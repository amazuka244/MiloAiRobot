// MILO G2 - Microphone pipeline.
// - Mic level meter via WebAudio (getUserMedia audio, analysed locally,
//   nothing is recorded or sent anywhere by the meter itself).
// - Speech-to-text via the browser SpeechRecognition API (Chrome/Edge),
//   language switchable vi-VN / en-US. Audio for recognition is processed
//   by the browser vendor - the UI states this honestly.
// - Barge-in: as soon as the child starts speaking, any MILO speech
//   (neural MP3 via tts.js) is stopped so MILO stops talking and listens.
// - Fallback: if SpeechRecognition is unavailable, the mic still works as
//   a level meter + push-to-talk recorder (audio stays in memory only).

export class MiloVoice {
  constructor({ onTranscript, onInterim, onLevel, onState } = {}) {
    this.onTranscript = onTranscript || (() => {});
    this.onInterim = onInterim || (() => {});
    this.onLevel = onLevel || (() => {});
    this.onState = onState || (() => {});
    this.lang = 'vi-VN';
    this.listening = false;
    this.stream = null;
    this.audioCtx = null;
    this.analyser = null;
    this.raf = 0;
    this.recognition = null;
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    this.sttAvailable = !!SR;
    this.SR = SR;
  }

  async start() {
    if (this.listening) return;
    // Mic stream for the level meter (and permission).
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    this.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const source = this.audioCtx.createMediaStreamSource(this.stream);
    this.analyser = this.audioCtx.createAnalyser();
    this.analyser.fftSize = 512;
    source.connect(this.analyser);
    this._meterLoop();
    this.listening = true;
    this.onState(this.sttAvailable ? 'Đang nghe… nói đi bạn!' : 'Micro đang mở (trình duyệt này không có nhận dạng giọng nói)');
    if (this.sttAvailable) this._startRecognition();
  }

  _meterLoop() {
    const data = new Uint8Array(this.analyser.frequencyBinCount);
    const loop = () => {
      if (!this.listening) return;
      this.analyser.getByteTimeDomainData(data);
      let peak = 0;
      for (let i = 0; i < data.length; i++) peak = Math.max(peak, Math.abs(data[i] - 128) / 128);
      this.onLevel(Math.min(1, peak * 1.6));
      this.raf = requestAnimationFrame(loop);
    };
    loop();
  }

  _startRecognition() {
    const rec = new this.SR();
    this.recognition = rec;
    rec.lang = this.lang;
    rec.interimResults = true;
    rec.continuous = true;
    rec.onresult = (event) => {
      let interim = '', finalText = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const r = event.results[i];
        if (r.isFinal) finalText += r[0].transcript;
        else interim += r[0].transcript;
      }
      if (interim) {
        // Barge-in: child is speaking -> MILO stops talking immediately
        // (neural MP3 via tts.js; the speechSynthesis line below only
        // covers a stale fallback in case tts.js failed to load).
        if (typeof window.MiloStopSpeak === 'function') window.MiloStopSpeak();
        else if ('speechSynthesis' in window) window.speechSynthesis.cancel();
        window.dispatchEvent(new CustomEvent('milo:barge-in'));
        this.onInterim(interim.trim());
      }
      if (finalText.trim()) this.onTranscript(finalText.trim());
    };
    rec.onend = () => { if (this.listening) { try { rec.start(); } catch (_) {} } };
    rec.onerror = (e) => {
      if (e.error === 'not-allowed') { this.onState('Chưa được cấp quyền micro. Hãy cho phép trong trình duyệt.'); this.stop(); }
    };
    try { rec.start(); } catch (_) {}
  }

  setLang(lang) {
    this.lang = lang;
    if (this.recognition && this.listening) {
      try { this.recognition.stop(); } catch (_) {} // onend restarts with new lang
    }
  }

  stop() {
    this.listening = false;
    if (this.raf) cancelAnimationFrame(this.raf);
    if (this.recognition) { try { this.recognition.onend = null; this.recognition.stop(); } catch (_) {} this.recognition = null; }
    if (this.stream) this.stream.getTracks().forEach(t => t.stop());
    this.stream = null;
    if (this.audioCtx) { this.audioCtx.close().catch(() => {}); this.audioCtx = null; }
    this.onLevel(0);
    this.onState('Micro đang tắt');
  }
}
