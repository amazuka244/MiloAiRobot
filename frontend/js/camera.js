import { CAMERA_CONFIG } from './camera-config.js';
import { MiloInteraction } from './interaction.js';
import { BrowserPtzAdapter } from './ptz-adapter.js';
import { MiloContextAnalyzer, analyzeFrame } from './context.js';
import { analyzePose, analyzeObjects, BodyTracker } from './body.js';

// MediaPipe tasks-vision is heavy (library + model downloads): load it
// lazily, only when the parent actually turns the camera on - not on
// every page load.
let FaceDetector, PoseLandmarker, ObjectDetector, FilesetResolver;
let visionLibPromise = null;
function loadVisionLib() {
  if (!visionLibPromise) {
    visionLibPromise = import('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14')
      .then((m) => { ({ FaceDetector, PoseLandmarker, ObjectDetector, FilesetResolver } = m); });
  }
  return visionLibPromise;
}

(() => {
  const $ = id => document.getElementById(id);
  const video = $('cameraVideo');
  const canvas = $('cameraOverlay');
  const ctx = canvas.getContext('2d');
  const startBtn = $('cameraStartBtn');
  const stopBtn = $('cameraStopBtn');
  const status = $('cameraStatus');
  const faceCount = $('faceCount');
  const presenceState = $('presenceState');
  const ptzState = $('ptzState');
  const zoom = $('cameraZoom');
  const hint = $('cameraHint');
  const contextState = $('contextState');
  const placeholder = $('cameraPlaceholder');
  let stream = null, detector = null, poseDetector = null, objectDetector = null, lastObjectRun = 0, rafId = 0, lastDetection = 0, ptz = null, running = false;
  const bodyTracker = new BodyTracker();
  let latestObjects = [];
  let interaction;
  const contextLabels = { none: '—', observing: 'Đang quan sát', looking_at_milo: 'Đang nhìn MILO',
    looking_away: 'Đang nhìn chỗ khác', moving_a_lot: 'Đang cử động nhiều', sitting_still: 'Ngồi yên lâu',
    very_close: 'Ở rất gần', far_away: 'Ở xa', two_friends: 'Hai bạn cùng chơi',
    arms_up: 'Giơ tay lên cao', dancing: 'Đang nhảy múa', with_book: 'Có sách', with_ball: 'Có bóng',
    with_cup: 'Có cốc uống', with_bottle: 'Có chai nước', with_teddy: 'Có gấu bông', with_phone: 'Có điện thoại',
    with_snack: 'Đang ăn', with_dog: 'Có chó', with_cat: 'Có mèo', with_backpack: 'Có ba lô' };
  // Live visual context for the chat brain (v1.3.14): voice-ui.js sends
  // this with every /api/chat call so MILO's questions are built from
  // what the camera sees right now, not from a fixed script.
  window.MiloVisualContext = null;
  const analyzer = new MiloContextAnalyzer(
    (text, ctx) => window.dispatchEvent(new CustomEvent('milo:context-question', { detail: { text, context: ctx } })),
    (ctx) => {
      if (contextState) contextState.textContent = contextLabels[ctx] || ctx;
      const obj = latestObjects.find(o => o.key === ctx);
      window.MiloVisualContext = (ctx && ctx !== 'none' && ctx !== 'observing' && ctx !== 'looking_at_milo')
        ? { key: ctx, label: obj ? obj.label : '' } : null;
    }
  );

  function setCameraStatus(text, active) {
    status.textContent = text;
    status.classList.toggle('on', !!active);
    status.classList.toggle('off', !active);
  }

  // Enrolled names that are family honorifics: identity beats age group
  // for the form of address (an enrolled "Ông" is greeted respectfully
  // by name, an enrolled "Bố"/"Mẹ" politely by name).
  const ELDERLY_NAMES = new Set(['ông', 'bà', 'ông nội', 'bà nội', 'ông ngoại', 'bà ngoại', 'cụ']);
  const PARENT_NAMES = new Set(['bố', 'ba', 'cha', 'mẹ', 'má', 'bác', 'cô', 'chú', 'dì']);

  function greet(count, inSchedule, goneMs) {
    const say = text => window.dispatchEvent(new CustomEvent('milo:camera-greeting', { detail: { text, count } }));
    const hour = new Date().getHours() + new Date().getMinutes() / 60;
    const awayLong = !isFinite(goneMs) || goneMs > 2 * 60 * 60 * 1000; // away 2h+ (or first time today)

    // 1) A recognised person (face enrollment) is greeted BY NAME.
    //    Only for a lone visitor; multi-face scenes stay with the
    //    children's flow below.
    const identity = (window.MiloIdentity && window.MiloIdentity.name) || null;
    if (count === 1 && identity) {
      const key = identity.trim().toLowerCase();
      if (ELDERLY_NAMES.has(key)) {
        say(`Cháu chào ${identity} ạ! ${identity} có muốn ngồi chơi cùng các cháu không ạ?`);
        return;
      }
      if (PARENT_NAMES.has(key)) {
        say(`Chào ${identity} ạ! MILO đang chơi cùng các bé ạ.`);
        return;
      }
      // A recognised child: the usual situational lines, by name.
      let line;
      if (awayLong && hour >= 13.5 && hour < 18.5) {
        line = `Hello ${identity}! Bạn đi học về rồi à? How was school today? Hôm nay ở trường có gì vui không?`;
      } else if (awayLong && hour >= 5 && hour < 11) {
        line = `Good morning! MILO chào ${identity}! Bạn ngủ dậy rồi à? Hôm nay bạn muốn làm gì nào?`;
      } else if (awayLong && hour >= 18.5) {
        line = `Hello ${identity}! MILO chờ bạn mãi! Kể MILO nghe hôm nay của bạn đi!`;
      } else if (inSchedule) {
        line = `Đến giờ trò chuyện rồi! MILO chào ${identity}. Hôm nay chúng mình nói chuyện gì nhỉ?`;
      } else {
        line = `Ồ, MILO thấy ${identity} rồi! Lại đây trò chuyện với MILO nào!`;
      }
      say(line);
      return;
    }

    // 2) Age-group politeness: a LONE adult/elderly visitor gets a polite
    //    greeting instead of the children's playful lines. Child, unknown
    //    group, and any multi-face scene keep the normal behaviour below,
    //    so the children's flow is never blocked.
    const ageGroup = (window.MiloAge && window.MiloAge.group) || 'unknown';
    if (count === 1 && ageGroup === 'adult') {
      const lines = [
        'Chào anh/chị! MILO đang chơi cùng các bé ạ.',
        'Chào anh/chị ạ! MILO đang trò chuyện với các bé, anh/chị ngồi chơi cùng nhé!'
      ];
      say(lines[Math.floor(Math.random() * lines.length)]);
      return;
    }
    if (count === 1 && ageGroup === 'elderly') {
      say('Cháu chào ông/bà ạ! Ông/bà có muốn ngồi chơi cùng các cháu không ạ?');
      return;
    }

    // 3) The original playful flow for the children / unknown guests.
    const who = count >= 2 ? 'hai bạn' : 'bạn';
    let line;
    if (awayLong && hour >= 13.5 && hour < 18.5) {
      // Afternoon return - the classic 'back from school' moment.
      line = count >= 2
        ? `Hello! Hai bạn đi học về rồi! How was school today? Hôm nay ở trường có gì vui không?`
        : `Hello! Bạn đi học về rồi! How was school today? Hôm nay ở trường có gì vui không?`;
    } else if (awayLong && hour >= 5 && hour < 11) {
      line = `Good morning! MILO chào ${who}! Bạn ngủ dậy rồi à? Hôm nay bạn muốn làm gì nào?`;
    } else if (awayLong && hour >= 18.5) {
      line = `Hello! MILO chờ ${who} mãi! Bạn về rồi, kể MILO nghe hôm nay của bạn đi!`;
    } else if (inSchedule) {
      line = `Đến giờ trò chuyện rồi! MILO chào ${who}. Hôm nay chúng mình nói chuyện gì nhỉ?`;
    } else {
      line = `Ồ, MILO thấy ${who} rồi! Lại đây trò chuyện với MILO nào!`;
    }
    window.dispatchEvent(new CustomEvent('milo:camera-greeting', { detail: { text: line, count } }));
  }

  function drawDetections(detections) {
    const w = video.videoWidth, h = video.videoHeight;
    if (!w || !h) return;
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    ctx.clearRect(0, 0, w, h);
    detections.forEach(d => {
      const b = d.boundingBox;
      if (!b) return;
      ctx.lineWidth = Math.max(2, w / 320);
      ctx.strokeStyle = '#55e0b0';
      ctx.strokeRect(b.originX, b.originY, b.width, b.height);
    });
  }

  async function loadBodyDetectors(vision) {
    // Pose + objects are enhancements: if a model fails to load, face
    // vision keeps working on its own.
    try {
      poseDetector = await PoseLandmarker.createFromOptions(vision, {
        baseOptions: { modelAssetPath: 'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task', delegate: 'CPU' },
        runningMode: 'VIDEO', numPoses: 1,
      });
    } catch (e) { console.warn('[MILO Body] Pose unavailable:', e); }
    try {
      objectDetector = await ObjectDetector.createFromOptions(vision, {
        baseOptions: { modelAssetPath: 'https://storage.googleapis.com/mediapipe-models/object_detector/efficientdet_lite0/float16/1/efficientdet_lite0.tflite', delegate: 'CPU' },
        runningMode: 'VIDEO', scoreThreshold: 0.5, maxResults: 6,
      });
    } catch (e) { console.warn('[MILO Body] Object detector unavailable:', e); }
  }

  async function loadDetector() {
    await loadVisionLib();
    const vision = await FilesetResolver.forVisionTasks('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm');
    const detector = await FaceDetector.createFromOptions(vision, {
      baseOptions: { modelAssetPath: CAMERA_CONFIG.modelUrl, delegate: 'CPU' },
      runningMode: 'VIDEO', minDetectionConfidence: 0.55
    });
    loadBodyDetectors(vision); // async enhancement, does not block face vision
    return detector;
  }

  async function startCamera() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      hint.textContent = 'Trình duyệt không hỗ trợ webcam hoặc trang không chạy trên localhost/HTTPS.'; return;
    }
    startBtn.disabled = true;
    setCameraStatus('Đang khởi động', false);
    hint.textContent = 'Đang xin quyền camera. Hãy chọn Allow/Cho phép trong trình duyệt.';
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
      video.srcObject = stream;
      await video.play();
      placeholder.hidden = true;
      ptz = new BrowserPtzAdapter(stream.getVideoTracks()[0]);
      const p = ptz.getStatus();
      ptzState.textContent = p.text;
      const zr = ptz.getZoomRange();
      if (zr) { zoom.min = zr.min; zoom.max = zr.max; zoom.step = zr.step; zoom.value = zr.min; zoom.disabled = false; }
      else { zoom.disabled = true; }
      hint.textContent = 'Camera đang xử lý trực tiếp trên máy. Không ghi video/ảnh xuống ổ đĩa.';
      detector = await loadDetector();
      running = true;
      stopBtn.disabled = false;
      setCameraStatus('Đang hoạt động', true);
      presenceState.textContent = 'Đang quét';
      interaction = new MiloInteraction(greet, text => { presenceState.textContent = text; });
      scan();
    } catch (err) {
      stopCamera();
      const msg = err && err.name === 'NotAllowedError' ? 'Bạn chưa cấp quyền camera. Hãy cho phép trong cài đặt trình duyệt.' : (err && err.message ? err.message : 'Không thể khởi động camera.');
      hint.textContent = msg;
      setCameraStatus('Lỗi camera', false);
      startBtn.disabled = false;
    }
  }

  function scan(now) {
    if (!running) return;
    rafId = requestAnimationFrame(scan);
    if (now - lastDetection < CAMERA_CONFIG.detectionIntervalMs || video.readyState < 2 || !detector) return;
    lastDetection = now;
    try {
      const result = detector.detectForVideo(video, now);
      const detections = result.detections || [];
      drawDetections(detections);
      faceCount.textContent = `${detections.length} ${detections.length > 1 ? 'trẻ/khuôn mặt' : 'trẻ/khuôn mặt'}`;
      interaction.update(detections.length);
      let bodyContexts = [];
      if (poseDetector) {
        try {
          const pr = poseDetector.detectForVideo(video, now);
          if (pr && pr.landmarks && pr.landmarks[0]) bodyContexts = bodyTracker.update(analyzePose(pr.landmarks[0]), now);
        } catch (e) { /* pose is best-effort */ }
      }
      if (objectDetector && now - lastObjectRun > 1400) {
        lastObjectRun = now;
        try { latestObjects = analyzeObjects(objectDetector.detectForVideo(video, now).detections); }
        catch (e) { /* objects are best-effort */ }
      }
      const framePos = analyzeFrame(detections, video.videoWidth, video.videoHeight);
      window.dispatchEvent(new CustomEvent('milo:face-position', {
        detail: framePos ? { cx: framePos.cx, cy: framePos.cy, count: detections.length }
                         : { cx: 0.5, cy: 0.5, count: 0 } }));
      analyzer.update(framePos, Date.now(),
        { body: bodyContexts, objects: latestObjects });
      window.dispatchEvent(new CustomEvent('milo:camera-presence', { detail: { count: detections.length } }));
    } catch (e) { console.warn('[MILO Camera] Detection error:', e); }
  }

  function stopCamera() {
    running = false;
    if (rafId) cancelAnimationFrame(rafId);
    rafId = 0;
    if (stream) stream.getTracks().forEach(t => t.stop());
    stream = null; detector = null; poseDetector = null; objectDetector = null; latestObjects = []; bodyTracker.reset(); ptz = null; video.srcObject = null; analyzer.reset(); if (contextState) contextState.textContent = '—';
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    placeholder.hidden = false;
    faceCount.textContent = '0 trẻ'; presenceState.textContent = 'Đã tắt'; ptzState.textContent = 'Chưa kiểm tra';
    zoom.disabled = true; startBtn.disabled = false; stopBtn.disabled = true;
    setCameraStatus('Đang tắt', false);
  }

  startBtn.addEventListener('click', startCamera);
  stopBtn.addEventListener('click', stopCamera);
  zoom.addEventListener('input', async () => {
    if (!ptz) return;
    try { await ptz.setZoom(zoom.value); } catch (e) { hint.textContent = e.message; zoom.disabled = true; }
  });
  window.addEventListener('beforeunload', stopCamera);
  window.addEventListener('milo:camera-greeting-done', () => { /* reserved for future voice/activity engine */ });
  setCameraStatus('Đang tắt', false);
  console.info('[MILO Camera] Ready. Camera remains off until parent clicks Bật camera.');
})();
