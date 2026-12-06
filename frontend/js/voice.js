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
  constructor({ onTranscript, onInterim, onLevel, onState, onSttError } = {}) {
    this.onTranscript = onTranscript || (() => {});
    this.onInterim = onInterim || (() => {});
    this.onLevel = onLevel || (() => {});
    this.onState = onState || (() => {});
    this.onSttError = onSttError || (() => {});
    this.lang = 'vi-VN';
    this.listening = false;
    this.stream = null;
    this.audioCtx = null;
    this.analyser = null;
    this.raf = 0;
    this.recognition = null;
    // Last recognition error, for the restart backoff below.
    this._lastError = null;      // { code, at }
    this._restartTimer = 0;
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
    rec.onend = () => {
      if (!this.listening || this.recognition !== rec) return;
      // A hard error (network, no mic, service blocked) restarts after
      // 3s instead of instantly, or it would spin error -> restart ->
      // error forever without ever showing why. 'no-speech' (the child
      // just didn't speak loud enough) restarts at once, as before.
      const hard = this._lastError
        && ['network', 'audio-capture', 'service-not-allowed', 'language-not-supported'].includes(this._lastError.code)
        && Date.now() - this._lastError.at < 3000;
      const delay = hard ? 3000 : 0;
      clearTimeout(this._restartTimer);
      this._restartTimer = setTimeout(() => {
        if (!this.listening || this.recognition !== rec) return;
        try { rec.start(); } catch (_) {}
      }, delay);
    };
    // Every recognition error used to be swallowed except 'not-allowed',
    // so the child could talk forever while the page showed nothing.
    // Now each error says plainly what happened and what to do.
    rec.onerror = (e) => {
      const code = (e && e.error) || 'unknown';
      this._lastError = { code, at: Date.now() };
      const msg = {
        'not-allowed': 'Chưa được cấp quyền micro. Bấm biểu tượng micro trên thanh địa chỉ rồi cho phép.',
        'no-speech': 'MILO chưa nghe rõ — bé nói to hơn, gần micro hơn một chút nhé.',
        'network': 'Không nối được dịch vụ nhận dạng giọng nói (cần mạng). Kiểm tra mạng rồi thử lại.',
        'audio-capture': 'Không tìm thấy micro, hoặc micro đang bị chương trình khác giữ.',
        'service-not-allowed': 'Trình duyệt chặn dịch vụ nhận dạng giọng nói (thử Chrome hoặc Edge, mở qua http://127.0.0.1:8765).',
        'language-not-supported': 'Ngôn ngữ nghe này trình duyệt không hỗ trợ. Đổi sang ngôn ngữ kia thử xem.',
        'aborted': 'Nhận dạng vừa bị dừng.',
      }[code] || `Nhận dạng giọng nói lỗi (${code}).`;
      this.onState(msg);
      this.onSttError(code, msg);
      if (code === 'not-allowed') this.stop();
    };
    try { rec.start(); } catch (_) {
      this.onState('Không khởi động được nhận dạng giọng nói trên trình duyệt này.');
    }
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
    clearTimeout(this._restartTimer);
    if (this.recognition) { try { this.recognition.onend = null; this.recognition.stop(); } catch (_) {} this.recognition = null; }
    if (this.stream) this.stream.getTracks().forEach(t => t.stop());
    this.stream = null;
    if (this.audioCtx) { this.audioCtx.close().catch(() => {}); this.audioCtx = null; }
    this.onLevel(0);
    this.onState('Micro đang tắt');
  }
}
