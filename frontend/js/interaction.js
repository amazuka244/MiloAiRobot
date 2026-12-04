import { CAMERA_CONFIG } from './camera-config.js';

// Controls greeting frequency. A presence event must be stable; absence must persist before reset.
export class MiloInteraction {
  constructor(onGreeting, onStatus) {
    this.onGreeting = onGreeting;
    this.onStatus = onStatus;
    this.presentFrames = 0;
    this.absentSince = 0;
    this.firstSeenAt = 0;
    this.lastGreetingAt = 0;
    this.wasPresent = false;
    this.greetedThisVisit = false;
    this.goneSince = 0;      // when the last visit ended (0 = never seen yet)
    this.goneMs = Infinity;  // how long the child was away before this visit
  }

  isInSchedule(now) {
    if (!CAMERA_CONFIG.scheduleEnabled) return false;
    const d = new Date(now);
    const current = d.getHours() * 60 + d.getMinutes();
    const [sh, sm] = CAMERA_CONFIG.scheduleStart.split(':').map(Number);
    const [eh, em] = CAMERA_CONFIG.scheduleEnd.split(':').map(Number);
    return current >= sh * 60 + sm && current <= eh * 60 + em;
  }

  update(faceCount, now = Date.now()) {
    if (faceCount > 0) {
      this.presentFrames += 1;
      this.absentSince = 0;
      if (!this.wasPresent && this.presentFrames >= CAMERA_CONFIG.presenceConfirmFrames) {
        this.wasPresent = true;
        this.firstSeenAt = now;
        this.greetedThisVisit = false;
        this.goneMs = this.goneSince ? now - this.goneSince : Infinity;
        this.onStatus('Đã thấy trẻ');
      }
      if (this.wasPresent && !this.greetedThisVisit && now - this.firstSeenAt >= CAMERA_CONFIG.greetingStableMs) {
        const cooldownPassed = now - this.lastGreetingAt >= CAMERA_CONFIG.greetingCooldownMs;
        // Situational greeting is allowed once per visit. Schedule window makes greeting more proactive,
        // but does not create repeated greetings while a child stays in frame.
        if (cooldownPassed || this.isInSchedule(now)) {
          this.greetedThisVisit = true;
          this.lastGreetingAt = now;
          this.onGreeting(faceCount, this.isInSchedule(now), this.goneMs);
        }
      }
      return;
    }

    this.presentFrames = 0;
    if (this.wasPresent) {
      if (!this.absentSince) this.absentSince = now;
      if (now - this.absentSince >= CAMERA_CONFIG.absenceGraceMs) {
        this.wasPresent = false;
        this.greetedThisVisit = false;
        this.goneSince = now;
        this.onStatus('Chưa thấy trẻ');
      }
    } else {
      this.onStatus('Chưa thấy trẻ');
    }
  }
}
