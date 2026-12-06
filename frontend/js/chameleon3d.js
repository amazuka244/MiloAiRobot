// MILO 3D Chameleon — the REAL scanned model.
//
// This is not built from blocks: the model (models/milo-chameleon.glb)
// was generated from Richard's chameleon photo by an image-to-3D AI
// (Stable Fast 3D), so the shape, colours, goggles, backpack and curled
// tail come from the artwork itself. One photo means the FRONT is the
// most faithful side; the back is the AI's best guess.
//
// The model has no rig, so expressions come from whole-body motion:
// it turns its head toward the child, bobs while speaking, jumps when
// happy, droops when sad. Drag on the stage to spin it around.
// If the GLB is missing (e.g. a GitHub checkout without the binary),
// the page falls back to the 2D chameleon image automatically.
// Three.js + GLTFLoader (~865KB + the 1.1MB model) load lazily, only
// when the 3D chameleon is actually the active character - not as
// static imports on every page load.
let THREE = null, GLTFLoader = null;
let threePromise = null;
function loadThree() {
  if (!threePromise) {
    threePromise = Promise.all([
      import('https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js'),
      import('https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/loaders/GLTFLoader.js'),
    ]).then(([threeMod, loaderMod]) => { THREE = threeMod; GLTFLoader = loaderMod.GLTFLoader; });
  }
  return threePromise;
}

const container = document.getElementById('chameleon3d');
const stage = document.getElementById('avatarStage');

let state = 'idle';
let faceTarget = null;
window.addEventListener('milo:face-position', (e) => {
  faceTarget = e.detail && e.detail.count > 0 ? e.detail : null;
});
setInterval(() => {
  const a = document.getElementById('avatar');
  if (a && a.dataset.state && a.dataset.state !== state) state = a.dataset.state;
}, 250);

function showFallback(e) {
  console.warn('[MILO 3D Chameleon] WebGL unavailable, falling back to 2D image:', e);
  if (stage) stage.classList.add('character-chameleon');
}
// Start only when the 3D chameleon is the active character (the
// default), and start later if the parent switches to it - so the
// 865KB library and the 1.1MB model never download while another
// character is showing.
let started = false;
function maybeStart() {
  if (started) return;
  if (!stage || !stage.classList.contains('character-3d')) return;
  started = true;
  loadThree().then(() => {
    try { init(); } catch (e) { showFallback(e); }
  }).catch(showFallback);
}
if (stage) new MutationObserver(maybeStart).observe(stage, { attributes: true, attributeFilter: ['class'] });
maybeStart();

function init() {
  const W = () => container.clientWidth || 640;
  const H = () => container.clientHeight || 420;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, W() / H(), 0.1, 100);
  camera.position.set(0, 1.15, 4.6);
  camera.lookAt(0, 1.0, 0);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setSize(W(), H());
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  container.appendChild(renderer.domElement);

  scene.add(new THREE.AmbientLight(0xffffff, 0.9));
  const key = new THREE.DirectionalLight(0xffffff, 1.6);
  key.position.set(2.5, 4, 3);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x7fe3c0, 0.7);
  rim.position.set(-3, 2, -2);
  scene.add(rim);

  const model = new THREE.Group();
  scene.add(model);
  let spinY = 0;       // drag-to-spin offset
  let yaw = 0, pitch = 0;

  // Drag on the stage to spin the model around.
  let dragging = false, lastX = 0;
  container.addEventListener('pointerdown', (e) => { dragging = true; lastX = e.clientX; container.setPointerCapture(e.pointerId); });
  container.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    spinY += (e.clientX - lastX) * 0.012;
    lastX = e.clientX;
  });
  container.addEventListener('pointerup', () => { dragging = false; });

  new GLTFLoader().load('models/milo-chameleon.glb', (gltf) => {
    const obj = gltf.scene;
    // Normalise: centre on the origin, scale to ~2.1 units tall, feet at y=0.
    const box = new THREE.Box3().setFromObject(obj);
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());
    const s = 2.1 / Math.max(size.y, 0.001);
    obj.scale.setScalar(s);
    obj.position.set(-center.x * s, -box.min.y * s, -center.z * s);
    model.add(obj);
    console.info('[MILO 3D Chameleon] scanned model loaded.');
  }, undefined, (err) => {
    console.warn('[MILO 3D Chameleon] could not load the scanned model, falling back to 2D image:', err);
    if (stage) { stage.classList.remove('character-3d'); stage.classList.add('character-chameleon'); }
  });

  // When the 3D frame is hidden (another character is showing, or the
  // panel is scrolled out of view), stop the 60fps WebGL loop and poll
  // slowly instead - it resumes by itself when the frame shows again.
  function frameVisible() {
    if (document.hidden || !container.clientWidth) return false;
    if (stage && !stage.classList.contains('character-3d')) return false;
    const r = container.getBoundingClientRect();
    return r.bottom > 0 && r.top < window.innerHeight;
  }
  function animate(now) {
    now = now || performance.now();
    if (!frameVisible()) { setTimeout(() => animate(performance.now()), 500); return; }
    requestAnimationFrame(animate);
    const t = now / 1000;
    // Turn toward the child; idle scanning when nobody is there.
    let targetYaw, targetPitch;
    if (faceTarget) {
      targetYaw = THREE.MathUtils.clamp((0.5 - faceTarget.cx) * 0.7, -0.45, 0.45);
      targetPitch = THREE.MathUtils.clamp((faceTarget.cy - 0.42) * 0.4, -0.15, 0.25);
    } else {
      targetYaw = Math.sin(t * 0.35) * 0.15;
      targetPitch = 0.02;
    }
    if (state === 'sad') targetPitch += 0.2;
    yaw += (targetYaw - yaw) * 0.05;
    pitch += (targetPitch - pitch) * 0.05;

    // Whole-body expression (no rig on a scanned model).
    let hop = 0, lean = 0, tiltZ = 0;
    if (state === 'happy') {
      hop = Math.abs(Math.sin(t * 5)) * 0.09;
      tiltZ = Math.sin(t * 5) * 0.05;
    } else if (state === 'speaking') {
      hop = Math.abs(Math.sin(now / 110)) * 0.03;
      lean = 0.04;
    } else if (state === 'listening') {
      lean = 0.08;
    } else if (state === 'thinking') {
      tiltZ = 0.1 + Math.sin(t * 1.4) * 0.03;
    } else if (state === 'sad') {
      lean = -0.05;
    }
    model.rotation.y = yaw + spinY;
    model.rotation.x = pitch + lean;
    model.rotation.z = tiltZ;
    model.position.y = hop + Math.sin(t * 1.6) * 0.012;
    const breathe = 1 + Math.sin(t * 1.8) * 0.012;
    model.scale.set(breathe, breathe, breathe);

    renderer.render(scene, camera);
  }
  requestAnimationFrame(animate);
  window.addEventListener('resize', () => {
    camera.aspect = W() / H();
    camera.updateProjectionMatrix();
    renderer.setSize(W(), H());
  });
  console.info('[MILO 3D Chameleon] viewer ready.');
}
