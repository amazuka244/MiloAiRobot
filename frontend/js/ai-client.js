// MILO G3 - AI client.
// Talks ONLY to MILO's own local backend (/api/*). The OpenAI API key
// lives on the server and is never present in the browser.
// Pipeline: child speech (G2) -> POST /api/chat -> reply text -> TTS.
// If the server reports a key is configured, /api/chat answers with
// OpenAI; otherwise it answers with the offline fallback brain and the
// UI labels the engine honestly.

export class MiloAI {
  constructor() {
    this.history = [];
    this.status = null;
  }

  async loadStatus() {
    try {
      const r = await fetch('/api/status');
      this.status = await r.json();
    } catch (_) {
      this.status = { ok: false, ai_mode: 'server-unreachable' };
    }
    return this.status;
  }

  // `visual` is the live camera context (v1.3.14): {key, label} from
  // camera.js, e.g. {key:'with_book', label:'sách'} - so MILO's questions
  // are about what it can actually see right now.
  async chat(message, { child = 'child1', activity = 'chat', visual = null } = {}) {
    const r = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, child, activity, history: this.history, visual }),
    });
    const data = await r.json();
    if (!data.ok) throw new Error(data.error || 'AI error');
    this.history.push({ role: 'user', content: message });
    this.history.push({ role: 'assistant', content: data.text });
    if (this.history.length > 20) this.history = this.history.slice(-20);
    return data; // {text, mood, engine, mode?, lesson?}
  }

  // Realtime (WebRTC) is attempted only when the server has a key.
  // Returns the ephemeral session payload or throws with a clear reason;
  // callers fall back to the mic + chat + TTS pipeline.
  async realtimeSession() {
    const r = await fetch('/api/realtime/session', { method: 'POST' });
    const data = await r.json();
    if (!data.ok) throw new Error(data.error || 'Realtime unavailable');
    return data.session;
  }
}
