// Browser-level camera controls. Mechanical pan/tilt requires a manufacturer-specific adapter/API.
export class BrowserPtzAdapter {
  constructor(track) { this.track = track; this.capabilities = track && track.getCapabilities ? track.getCapabilities() : {}; }
  getZoomRange() {
    const z = this.capabilities.zoom;
    return z ? { min: z.min || 1, max: z.max || 1, step: z.step || 0.1 } : null;
  }
  async setZoom(value) {
    if (!this.capabilities.zoom || !this.track.applyConstraints) throw new Error('Webcam không hỗ trợ zoom qua trình duyệt.');
    await this.track.applyConstraints({ advanced: [{ zoom: Number(value) }] });
  }
  getStatus() {
    const hasZoom = !!this.capabilities.zoom;
    const hasPanTilt = !!(this.capabilities.pan || this.capabilities.tilt);
    return { hasZoom, hasPanTilt, text: hasPanTilt ? 'Có pan/tilt API' : (hasZoom ? 'Có zoom; pan/tilt cần SDK hãng' : 'Cần SDK hãng cho PTZ cơ học') };
  }
}
