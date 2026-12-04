// MILO Context Vision - follow and analyse what the child is DOING in
// front of the camera, then ask about the REAL situation, like a person
// who is actually watching - not generic scripted questions.
//
// Signals used (all from MediaPipe Face Detector, processed locally in
// the browser; nothing is recorded or sent anywhere):
// - face bounding box: position (movement), size (distance from camera)
// - face keypoints (eyes + nose tip): rough head direction - looking at
//   MILO vs looking away
//
// Contexts detected: looking_at_milo, looking_away, moving_a_lot
// (playing/dancing), very_close, far_away, sitting_still (a long time).
//
// Politeness rules: no context question in the first seconds of a visit
// (the greeting handles that), at most one question per global cooldown,
// and each specific context has its own longer cooldown so MILO never
// nags about the same thing.

function kp(detection, labelPart) {
  const kps = detection.keypoints || [];
  return kps.find(k => (k.label || '').toLowerCase().includes(labelPart)) || null;
}

export function analyzeFrame(detections, videoWidth, videoHeight) {
  if (!detections.length) return null;
  const d = detections[0];
  const b = d.boundingBox;
  if (!b || !videoWidth) return null;
  const cx = (b.originX + b.width / 2) / videoWidth;
  const cy = (b.originY + b.height / 2) / videoHeight;
  const size = b.width / videoWidth; // fraction of frame width
  const nose = kp(d, 'nose');
  const eyeR = kp(d, 'right eye');
  const eyeL = kp(d, 'left eye');
  let headTurn = 0; // -1..1, 0 = facing the camera
  if (nose && eyeR && eyeL) {
    const eyeMid = (eyeR.x + eyeL.x) / 2;
    const eyeDist = Math.abs(eyeL.x - eyeR.x) || 0.001;
    headTurn = (nose.x - eyeMid) / eyeDist;
  }
  return { cx, cy, size, headTurn, faceCount: detections.length };
}

import { BODY_QUESTIONS } from './body.js';

export const CONTEXT_QUESTIONS = {
  arms_up: [BODY_QUESTIONS.arms_up],
  dancing: [BODY_QUESTIONS.dancing],
  moving_a_lot: [
    "Whoa, bạn đang nhảy hay đang chơi gì mà nhúc nhích hoài vậy? Are you dancing?",
    "Bạn đang làm gì mà vui vậy? MILO thấy bạn cử động liên tục nè!",
  ],
  sitting_still: [
    "Bạn ngồi yên nãy giờ nè... Are you doing your homework? Bạn đang làm bài tập hay đang đọc gì vậy?",
    "MILO thấy bạn ngồi tập trung lắm. Bạn đang làm gì vậy, kể MILO nghe với?",
  ],
  looking_away: [
    "Bạn đang nhìn gì ở đằng kia vậy? What are you looking at?",
    "Ơ, có gì hay ở phía đó hả? Kể MILO nghe với!",
  ],
  very_close: [
    "Ui, bạn lại gần MILO quá nè! MILO thấy bạn rõ ơi là rõ luôn. Bạn muốn nói gì với MILO hả?",
  ],
  far_away: [
    "MILO thấy bạn ở xa xa kìa! Lại gần đây với MILO một chút được không?",
  ],
  two_friends: [
    "Hai bạn đang làm gì cùng nhau vậy? Chơi với MILO luôn không?",
  ],
};

export class MiloContextAnalyzer {
  constructor(onQuestion, onStatus, {
    globalCooldownMs = 150000,      // at most 1 context question / 2.5 min
    perContextCooldownMs = 300000,  // same context not re-asked for 5 min
    visitWarmupMs = 8000,           // greeting time - no questions yet
    stillWindowMs = 45000,          // still this long -> sitting_still
  } = {}) {
    this.onQuestion = onQuestion || (() => {});
    this.onStatus = onStatus || (() => {});
    this.globalCooldownMs = globalCooldownMs;
    this.perContextCooldownMs = perContextCooldownMs;
    this.visitWarmupMs = visitWarmupMs;
    this.stillWindowMs = stillWindowMs;
    this.reset();
  }

  reset() {
    this.visitStart = 0;
    this.samples = []; // {t, cx, cy, size, headTurn, faceCount}
    this.lastQuestionAt = 0;
    this.lastByContext = {};
    this.currentContext = 'none';
  }

  _classify(now) {
    const s = this.samples;
    if (s.length < 4) return 'observing';
    const latest = s[s.length - 1];
    if (latest.faceCount >= 2) return 'two_friends';
    if (latest.size > 0.45) return 'very_close';
    if (latest.size < 0.10) return 'far_away';
    if (Math.abs(latest.headTurn) > 0.55) return 'looking_away';
    // Movement over the recent window
    const win = s.filter(x => now - x.t <= 6000);
    if (win.length >= 4) {
      let path = 0;
      for (let i = 1; i < win.length; i++) {
        path += Math.hypot(win[i].cx - win[i - 1].cx, win[i].cy - win[i - 1].cy);
      }
      if (path > 0.55) return 'moving_a_lot';
    }
    // Stillness over the long window
    const longWin = s.filter(x => now - x.t <= this.stillWindowMs);
    if (longWin.length >= 8 && now - longWin[0].t >= this.stillWindowMs * 0.8) {
      let path = 0;
      for (let i = 1; i < longWin.length; i++) {
        path += Math.hypot(longWin[i].cx - longWin[i - 1].cx, longWin[i].cy - longWin[i - 1].cy);
      }
      if (path < 0.25) return 'sitting_still';
    }
    return 'looking_at_milo';
  }

  update(frame, now = Date.now(), extra = {}) {
    // Body pose contexts and surrounding objects outrank face-only guesses:
    // they describe what the child is actually DOING right now.
    const extraCtx = (extra.body || []).filter(k => CONTEXT_QUESTIONS[k])
      .concat((extra.objects || []).map(o => o.key));
    if (frame && extraCtx.length) {
      if (!this.visitStart) this.visitStart = now;
      const ctx = extraCtx[0];
      this.currentContext = ctx;
      this.onStatus(ctx);
      if (now - this.visitStart >= this.visitWarmupMs &&
          now - this.lastQuestionAt >= this.globalCooldownMs &&
          !(this.lastByContext[ctx] && now - this.lastByContext[ctx] < this.perContextCooldownMs)) {
        this.lastQuestionAt = now;
        this.lastByContext[ctx] = now;
        const obj = (extra.objects || []).find(o => o.key === ctx);
        const line = obj ? obj.line : CONTEXT_QUESTIONS[ctx][0];
        this.onQuestion(line, ctx);
      }
      if (frame) { this.samples.push({ t: now, ...frame }); }
      return;
    }
    if (!frame) {
      if (this.samples.length && now - this.samples[this.samples.length - 1].t > 9000) this.reset();
      this.currentContext = 'none';
      this.onStatus('Không thấy trẻ');
      return;
    }
    if (!this.visitStart) this.visitStart = now;
    this.samples.push({ t: now, ...frame });
    this.samples = this.samples.filter(x => now - x.t <= Math.max(this.stillWindowMs, 60000));

    const ctx = this._classify(now);
    this.currentContext = ctx;
    this.onStatus(ctx);

    if (now - this.visitStart < this.visitWarmupMs) return;
    if (ctx === 'looking_at_milo' || ctx === 'observing' || ctx === 'none') return;
    if (now - this.lastQuestionAt < this.globalCooldownMs) return;
    if (this.lastByContext[ctx] && now - this.lastByContext[ctx] < this.perContextCooldownMs) return;
    const lines = CONTEXT_QUESTIONS[ctx];
    if (!lines) return;
    this.lastQuestionAt = now;
    this.lastByContext[ctx] = now;
    const line = lines[Math.floor(Math.random() * lines.length)];
    this.onQuestion(line, ctx);
  }
}
