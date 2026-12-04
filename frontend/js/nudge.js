// MILO - "nhõng nhẽo" nudge engine.
// A real friend does not ask once and give up forever. If the child does
// not answer, MILO asks again - playfully, a little clingy, like a person:
// first a gentle "are you there?", then a pouty "MILO is sad...".
// Hard limits (by design): at most 2 nudges per unanswered question, then
// MILO stays quiet. Any sign of the child (voice, typing, presence lost)
// cancels the nudges immediately.

export const NUDGE_LINES = [
  { text: "Ơ... bạn có nghe MILO nói không? MILO đang chờ bạn trả lời nè. Hello? Are you there?",
    mood: "listening" },
  { text: "Sao bạn không nói gì với MILO hết vậy... MILO buồn đó. Nói với MILO một câu thôi mà, please?",
    mood: "sad" },
];

export class MiloNudge {
  constructor(onNudge, { delays = [12000, 15000], lines = NUDGE_LINES } = {}) {
    this.onNudge = onNudge;
    this.delays = delays;
    this.lines = lines;
    this.timer = null;
    this.stage = 0;
    this.armed = false;
  }

  // Call after MILO asks something (a question or a greeting).
  arm() {
    this.cancel();
    this.armed = true;
    this.stage = 0;
    this._schedule();
  }

  _schedule() {
    if (!this.armed || this.stage >= this.lines.length) { this.armed = false; return; }
    this.timer = setTimeout(() => {
      if (!this.armed) return;
      const line = this.lines[this.stage];
      this.stage += 1;
      this.onNudge(line);
      this._schedule(); // schedule the next (more clingy) nudge, if any
    }, this.delays[this.stage] ?? 15000);
  }

  // Call on ANY sign of the child: interim/final speech, typed input,
  // camera presence lost, mic stopped.
  cancel() {
    this.armed = false;
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    this.stage = 0;
  }
}
