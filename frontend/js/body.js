// MILO Body + Surroundings analysis.
// Full-body pose (MediaPipe Pose Landmarker) and objects around the
// child (MediaPipe Object Detector), processed locally in the browser.
// Pure signal extraction lives here so it can be unit-tested with
// synthetic landmarks; camera.js owns the actual detectors.
//
// Pose landmark indices (MediaPipe 33-point model):
// 0 nose, 11/12 shoulders, 13/14 elbows, 15/16 wrists, 23/24 hips,
// 25/26 knees, 27/28 ankles. Coordinates are normalised 0..1, y down.

export function analyzePose(landmarks) {
  if (!landmarks || landmarks.length < 29) return null;
  const L = (i) => landmarks[i];
  const mid = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });
  const shoulder = mid(L(11), L(12));
  const hip = mid(L(23), L(24));
  const wristL = L(15), wristR = L(16);
  const knee = mid(L(25), L(26));
  const shoulderWidth = Math.abs(L(11).x - L(12).x) || 0.001;

  const armsUp = wristL.y < L(11).y - 0.02 && wristR.y < L(12).y - 0.02;
  const oneArmUp = (wristL.y < L(11).y - 0.02) !== (wristR.y < L(12).y - 0.02);
  const armsOut = Math.abs(wristL.x - wristR.x) > shoulderWidth * 2.4 && !armsUp;
  // Sitting: hips low in frame and knees clearly bent (knees close to hip height)
  const sitting = hip.y > 0.55 && Math.abs(knee.y - hip.y) < 0.22;
  return {
    armsUp, oneArmUp, armsOut, sitting,
    hipY: hip.y,
    wristSpread: Math.abs(wristL.x - wristR.x),
    wristCenter: mid(wristL, wristR),
    hipCenter: hip,
  };
}

// Object categories (COCO labels from EfficientDet) that change what a
// friend would naturally ask about.
export const OBJECT_CONTEXTS = {
  'book':        { key: 'with_book',    line: "MILO thấy bạn có quyển sách kìa! Bạn đang đọc truyện gì vậy? What book is that?" },
  'sports ball': { key: 'with_ball',    line: "Có quả bóng kìa! Bạn vừa chơi bóng xong hả? Did you play with the ball?" },
  'cup':         { key: 'with_cup',     line: "Bạn đang uống gì vậy? Is it yummy?" },
  'bottle':      { key: 'with_bottle',  line: "Bạn đang uống nước hả? Uống nước tốt lắm!" },
  'teddy bear':  { key: 'with_teddy',   line: "Bạn có gấu bông kìa! Gấu của bạn tên gì vậy?" },
  'cell phone':  { key: 'with_phone',   line: "MILO thấy có điện thoại kìa. Bạn đang xem gì vậy?" },
  'banana':      { key: 'with_snack',   line: "Bạn đang ăn chuối hả? Ngon không?" },
  'apple':       { key: 'with_snack',   line: "Bạn đang ăn táo hả? MILO thấy trái cây là khỏe nè!" },
  'cake':        { key: 'with_snack',   line: "Có bánh kìa! Hôm nay có gì vui mà có bánh vậy?" },
  'dog':         { key: 'with_dog',     line: "Có một bạn chó ở đó kìa! Chó của bạn tên gì?" },
  'cat':         { key: 'with_cat',     line: "MILO thấy một bạn mèo! Mèo đang làm gì vậy?" },
  'backpack':    { key: 'with_backpack', line: "Bạn mang ba lô kìa — bạn mới đi học về hay sắp đi đâu vậy?" },
};

export function analyzeObjects(detections) {
  const found = [];
  for (const d of detections || []) {
    const label = d.categories && d.categories[0] && d.categories[0].categoryName;
    if (label && OBJECT_CONTEXTS[label] && d.categories[0].score >= 0.5) {
      found.push({ label, ...OBJECT_CONTEXTS[label] });
    }
  }
  return found;
}

export class BodyTracker {
  constructor() { this.wristPath = []; this.hipPath = []; }
  reset() { this.wristPath = []; this.hipPath = []; }
  // Feed pose signals over time; returns short-term body contexts.
  update(pose, now = Date.now()) {
    if (!pose) return [];
    this.wristPath.push({ t: now, x: pose.wristCenter.x, y: pose.wristCenter.y });
    this.hipPath.push({ t: now, y: pose.hipY });
    this.wristPath = this.wristPath.filter(p => now - p.t <= 5000);
    this.hipPath = this.hipPath.filter(p => now - p.t <= 5000);
    const out = [];
    if (pose.armsUp) out.push('arms_up');
    if (pose.sitting) out.push('sitting_pose');
    // Dancing/jumping: wrists travel a lot, or hips bounce up and down.
    let path = 0;
    for (let i = 1; i < this.wristPath.length; i++) {
      path += Math.hypot(this.wristPath[i].x - this.wristPath[i - 1].x,
                         this.wristPath[i].y - this.wristPath[i - 1].y);
    }
    const hipVals = this.hipPath.map(p => p.y);
    const hipBounce = hipVals.length > 4 ? Math.max(...hipVals) - Math.min(...hipVals) : 0;
    if (path > 1.4 || hipBounce > 0.09) out.push('dancing');
    return out;
  }
}

export const BODY_QUESTIONS = {
  arms_up: "Bạn giơ hai tay lên cao kìa! Bạn đang làm gì vậy? Hands up!",
  dancing: "Bạn đang nhảy múa hả? MILO thấy bạn nhún nhảy vui lắm! Are you dancing?",
  sitting_pose: null, // covered by face-based sitting_still
};
