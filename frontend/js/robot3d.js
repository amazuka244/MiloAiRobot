// MILO 3D - a simulated physical robot on the test screen.
// This is exactly how the real robot will behave once the hardware is
// built (V2): the head turns to follow the child (neck yaw/pitch), the
// face shows expressions, the mouth moves while speaking, the arms wave
// when happy, and the antenna LED shows the state. The same yaw/pitch
// angles shown here are what the future servo bridge will send to the
// real neck servos - see window.MiloServo.
// Three.js (~865KB) is loaded lazily, only when this module starts -
// not as a static import that blocks the whole page's module graph.
let THREE = null;
let threePromise = null;
function loadThree() {
  if (!threePromise) {
    threePromise = import('https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js')
      .then((m) => { THREE = m; });
  }
  return threePromise;
}

const container = document.getElementById('robot3d');
const readout = document.getElementById('servoReadout');

const LED_COLORS = {
  idle: 0x55e0b0, listening: 0x37d67a, thinking: 0xffb340,
  speaking: 0x39c2ff, happy: 0xff7ad9, sad: 0x5a7bd6,
};

let state = 'idle';
let faceTarget = null; // {cx, cy} normalised, from the camera
window.addEventListener('milo:face-position', (e) => {
  faceTarget = e.detail && e.detail.count > 0 ? e.detail : null;
});
// Keep the 3D robot in sync with the 2D avatar's state (single source).
setInterval(() => {
  const a = document.getElementById('avatar');
  if (a && a.dataset.state && a.dataset.state !== state) state = a.dataset.state;
}, 250);
window.MiloServo = { yawDeg: 0, pitchDeg: 0, state: 'idle' };

function showFallback(e) {
  if (container) container.innerHTML = '<p class="tiny-note">Máy này không mở được 3D (WebGL). Avatar 2D vẫn hoạt động bình thường.</p>';
  console.warn('[MILO 3D] WebGL unavailable:', e);
}
loadThree().then(() => {
  try { init(); } catch (e) { showFallback(e); }
}).catch(showFallback);

function init() {
  const W = () => container.clientWidth || 640;
  const H = () => 340;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, W() / H(), 0.1, 100);
  camera.position.set(0, 1.55, 4.4);
  camera.lookAt(0, 1.05, 0);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setSize(W(), H());
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  container.appendChild(renderer.domElement);

  scene.add(new THREE.AmbientLight(0xffffff, 0.75));
  const key = new THREE.DirectionalLight(0xffffff, 1.6);
  key.position.set(2.5, 4, 3);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x55e0b0, 0.7);
  rim.position.set(-3, 2, -2);
  scene.add(rim);
  const floor = new THREE.Mesh(
    new THREE.CircleGeometry(1.5, 40),
    new THREE.MeshStandardMaterial({ color: 0x16324a, roughness: 1 }));
  floor.rotation.x = -Math.PI / 2;
  scene.add(floor);

  const MAT = {
    shell: new THREE.MeshStandardMaterial({ color: 0xf4f7fa, roughness: 0.35, metalness: 0.1 }),
    accent: new THREE.MeshStandardMaterial({ color: 0x14b8a6, roughness: 0.4 }),
    dark: new THREE.MeshStandardMaterial({ color: 0x101d32, roughness: 0.6 }),
  };

  const robot = new THREE.Group();
  scene.add(robot);

  // Body + stand
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.46, 0.85, 32), MAT.shell);
  body.position.y = 0.78;
  robot.add(body);
  const belly = new THREE.Mesh(new THREE.SphereGeometry(0.30, 24, 16), MAT.accent);
  belly.scale.set(1, 0.72, 0.55);
  belly.position.set(0, 0.86, 0.26);
  robot.add(belly);
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.35, 16), MAT.dark);
  pole.position.y = 0.18;
  robot.add(pole);

  // Arms (pivot at the shoulder so they can wave)
  function makeArm(side) {
    const g = new THREE.Group();
    g.position.set(0.42 * side, 1.12, 0);
    const a = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.09, 0.55, 16), MAT.shell);
    a.position.y = -0.27;
    g.add(a);
    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.10, 16, 12), MAT.accent);
    hand.position.y = -0.56;
    g.add(hand);
    g.rotation.z = 0.25 * side;
    robot.add(g);
    return g;
  }
  const armL = makeArm(-1), armR = makeArm(1);

  // Neck + head (the part the real servos will move)
  const neck = new THREE.Group();
  neck.position.y = 1.22;
  robot.add(neck);
  const neckMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.11, 0.12, 16), MAT.dark);
  neckMesh.position.y = 0.03;
  neck.add(neckMesh);
  const head = new THREE.Group();
  head.position.y = 0.10;
  neck.add(head);
  const skull = new THREE.Mesh(new THREE.SphereGeometry(0.46, 36, 24), MAT.shell);
  skull.scale.set(1.12, 0.94, 0.96);
  skull.position.y = 0.34;
  head.add(skull);
  for (const side of [-1, 1]) {
    const ear = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.07, 20), MAT.accent);
    ear.rotation.z = Math.PI / 2;
    ear.position.set(0.53 * side, 0.34, 0);
    head.add(ear);
  }
  // Antenna + LED tip
  const antenna = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.26, 8), MAT.dark);
  antenna.position.set(0.18, 0.85, 0);
  antenna.rotation.z = -0.25;
  head.add(antenna);
  const ledMat = new THREE.MeshStandardMaterial({ color: LED_COLORS.idle, emissive: LED_COLORS.idle, emissiveIntensity: 1.6 });
  const led = new THREE.Mesh(new THREE.SphereGeometry(0.05, 14, 10), ledMat);
  led.position.set(0.215, 0.99, 0);
  head.add(led);

  // Face screen: a canvas texture (eyes + mouth drawn per state)
  const faceCanvas = document.createElement('canvas');
  faceCanvas.width = 512; faceCanvas.height = 384;
  const fx = faceCanvas.getContext('2d');
  const faceTex = new THREE.CanvasTexture(faceCanvas);
  const face = new THREE.Mesh(
    new THREE.PlaneGeometry(0.72, 0.54),
    new THREE.MeshBasicMaterial({ map: faceTex }));
  face.position.set(0, 0.34, 0.415);
  head.add(face);

  let blinkAt = performance.now() + 2400;
  let blinking = false;
  function drawFace(now) {
    fx.fillStyle = '#0b1526';
    fx.fillRect(0, 0, 512, 384);
    fx.fillStyle = '#67e8f9';
    const eyeY = 160, eyeDX = 92, cx = 256;
    const eyeH = blinking ? 6 : (state === 'happy' ? 26 : 34);
    const eyeW = 44;
    for (const s of [-1, 1]) {
      fx.beginPath();
      fx.ellipse(cx + s * eyeDX, eyeY, eyeW / 2, eyeH / 2, 0, 0, Math.PI * 2);
      fx.fill();
      if (!blinking && state !== 'happy') { fx.fillStyle = '#e0fbff'; fx.beginPath(); fx.arc(cx + s * eyeDX + 8, eyeY - 8, 6, 0, Math.PI * 2); fx.fill(); fx.fillStyle = '#67e8f9'; }
    }
    // cheeks
    fx.fillStyle = 'rgba(255,122,217,0.5)';
    for (const s of [-1, 1]) { fx.beginPath(); fx.ellipse(cx + s * 138, 218, 26, 13, 0, 0, Math.PI * 2); fx.fill(); }
    // mouth per state
    fx.strokeStyle = '#67e8f9'; fx.fillStyle = '#67e8f9'; fx.lineWidth = 9; fx.lineCap = 'round';
    fx.beginPath();
    if (state === 'speaking') {
      const open = 12 + Math.abs(Math.sin(now / 90)) * 20;
      fx.ellipse(cx, 262, 26, open, 0, 0, Math.PI * 2); fx.fill();
    } else if (state === 'happy') {
      fx.arc(cx, 238, 34, 0.15 * Math.PI, 0.85 * Math.PI); fx.stroke();
    } else if (state === 'sad') {
      fx.arc(cx, 292, 26, 1.15 * Math.PI, 1.85 * Math.PI); fx.stroke();
    } else if (state === 'thinking') {
      fx.moveTo(cx - 16, 262); fx.lineTo(cx + 16, 262); fx.stroke();
    } else if (state === 'listening') {
      fx.arc(cx, 244, 22, 0.15 * Math.PI, 0.85 * Math.PI); fx.stroke();
    } else {
      fx.arc(cx, 246, 26, 0.15 * Math.PI, 0.85 * Math.PI); fx.stroke();
    }
    faceTex.needsUpdate = true;
  }

  let yaw = 0, pitch = 0, lastFaceDraw = 0, lastReadout = 0;
  // When the 3D frame is not on screen (scrolled out of view, or the
  // tab is in the background), stop the 60fps WebGL loop and poll
  // slowly instead - it resumes by itself when the frame shows again.
  function frameVisible() {
    if (document.hidden || !container.clientWidth) return false;
    const r = container.getBoundingClientRect();
    return r.bottom > 0 && r.top < window.innerHeight;
  }
  function animate(now) {
    now = now || performance.now();
    if (!frameVisible()) { setTimeout(() => animate(performance.now()), 500); return; }
    requestAnimationFrame(animate);
    const t = now / 1000;
    // Blink timing
    if (now > blinkAt) { blinking = true; if (now > blinkAt + 130) { blinking = false; blinkAt = now + 2200 + Math.random() * 2200; } }

    // Head targets: follow the child; gentle scan when nobody is there;
    // sad = head down; thinking = slight tilt.
    let targetYaw, targetPitch;
    if (faceTarget) {
      targetYaw = THREE.MathUtils.clamp((0.5 - faceTarget.cx) * 1.1, -0.55, 0.55);
      targetPitch = THREE.MathUtils.clamp((faceTarget.cy - 0.42) * 0.55, -0.22, 0.30);
    } else {
      targetYaw = Math.sin(t * 0.35) * 0.16;
      targetPitch = 0.02;
    }
    if (state === 'sad') targetPitch += 0.22;
    yaw += (targetYaw - yaw) * 0.06;
    pitch += (targetPitch - pitch) * 0.06;
    head.rotation.y = yaw;
    head.rotation.x = pitch;
    head.rotation.z = state === 'thinking' ? Math.sin(t * 1.4) * 0.05 + 0.06 : Math.sin(t * 0.8) * 0.012;

    // Body life: breathing bob, happy bounce, arm wave on happy/greeting.
    robot.position.y = Math.sin(t * 1.6) * 0.015 + (state === 'happy' ? Math.abs(Math.sin(t * 5)) * 0.03 : 0);
    const wave = state === 'happy' ? Math.sin(t * 6) * 0.5 : 0;
    armR.rotation.z = 0.25 + (state === 'happy' ? 2.2 + wave * 0.3 : Math.sin(t * 1.6) * 0.05);
    armL.rotation.z = -0.25 - Math.sin(t * 1.6 + 1) * 0.05 - (state === 'happy' ? 0.15 : 0);
    if (state === 'listening') { armR.rotation.z = 0.7; armL.rotation.z = -0.7; } // hands up, attentive

    ledMat.color.setHex(LED_COLORS[state] || LED_COLORS.idle);
    ledMat.emissive.setHex(LED_COLORS[state] || LED_COLORS.idle);

    if (now - lastFaceDraw > 60) { drawFace(now); lastFaceDraw = now; }
    if (readout && now - lastReadout > 250) {
      lastReadout = now;
      const yawDeg = Math.round(THREE.MathUtils.radToDeg(yaw));
      const pitchDeg = Math.round(THREE.MathUtils.radToDeg(pitch));
      window.MiloServo = { yawDeg, pitchDeg, state };
      readout.textContent = `Mô phỏng phần cứng — Cổ: quay ${yawDeg}° · ngẩng/cúi ${pitchDeg}° · Trạng thái: ${state} · Đèn LED: ${state}`;
    }
    renderer.render(scene, camera);
  }
  requestAnimationFrame(animate);

  window.addEventListener('resize', () => renderer.setSize(W(), H()));
  drawFace(performance.now());
  console.info('[MILO 3D] Simulated robot ready.');
}
