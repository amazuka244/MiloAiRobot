// MILO 3D Chameleon - the chameleon character as a real 3D figure.
// Built from Three.js primitives (no model file needed): teal scaled
// body, big eyes that look at the child and blink, a jaw that opens
// while speaking, goggles, backpack, and a curled tail that sways.
// The head follows the child's face (milo:face-position) exactly like
// the robot's neck servos do, and the body reacts to MILO's state
// (read from #avatar's data-state, the same source as everything else).
import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js';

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

try { init(); } catch (e) {
  console.warn('[MILO 3D Chameleon] WebGL unavailable, falling back to 2D image:', e);
  if (stage) stage.classList.add('character-chameleon');
}

function init() {
  const W = () => container.clientWidth || 640;
  const H = () => container.clientHeight || 420;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, W() / H(), 0.1, 100);
  camera.position.set(0, 1.35, 5.2);
  camera.lookAt(0, 1.0, 0);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setSize(W(), H());
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  container.appendChild(renderer.domElement);

  scene.add(new THREE.AmbientLight(0xffffff, 0.85));
  const key = new THREE.DirectionalLight(0xffffff, 1.7);
  key.position.set(2.5, 4, 3);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x7fe3c0, 0.8);
  rim.position.set(-3, 2, -2);
  scene.add(rim);

  const MAT = {
    skin: new THREE.MeshStandardMaterial({ color: 0x35bfae, roughness: 0.55 }),
    skinDark: new THREE.MeshStandardMaterial({ color: 0x1f8f80, roughness: 0.6 }),
    belly: new THREE.MeshStandardMaterial({ color: 0xc9ecd2, roughness: 0.6 }),
    leather: new THREE.MeshStandardMaterial({ color: 0x8b5a2b, roughness: 0.8 }),
    brass: new THREE.MeshStandardMaterial({ color: 0xb08d4f, roughness: 0.35, metalness: 0.6 }),
    lens: new THREE.MeshStandardMaterial({ color: 0xd98a2b, roughness: 0.15, metalness: 0.3, transparent: true, opacity: 0.75 }),
    white: new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.25 }),
    dark: new THREE.MeshStandardMaterial({ color: 0x1a2b33, roughness: 0.3 }),
    mouth: new THREE.MeshStandardMaterial({ color: 0x7a2e35, roughness: 0.7 }),
  };

  const cham = new THREE.Group();
  scene.add(cham);

  // ---- body ----
  const body = new THREE.Group();
  body.position.y = 0.95;
  cham.add(body);
  const torso = new THREE.Mesh(new THREE.SphereGeometry(0.52, 32, 24), MAT.skin);
  torso.scale.set(1, 1.18, 0.82);
  body.add(torso);
  const belly = new THREE.Mesh(new THREE.SphereGeometry(0.42, 24, 18), MAT.belly);
  belly.scale.set(0.92, 1.05, 0.55);
  belly.position.set(0, -0.05, 0.24);
  body.add(belly);
  // back ridge bumps
  for (let i = 0; i < 5; i++) {
    const bump = new THREE.Mesh(new THREE.SphereGeometry(0.09 - i * 0.008, 12, 8), MAT.skinDark);
    bump.position.set(0, 0.5 - i * 0.2, -0.4 + i * 0.02);
    body.add(bump);
  }
  // belt with compass
  const belt = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.045, 10, 32), MAT.leather);
  belt.rotation.x = Math.PI / 2;
  belt.position.y = -0.32;
  belt.scale.set(1, 1, 0.82);
  body.add(belt);
  const compass = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.04, 20), MAT.brass);
  compass.rotation.x = Math.PI / 2;
  compass.position.set(0.18, -0.32, 0.42);
  body.add(compass);

  // ---- backpack ----
  const pack = new THREE.Group();
  pack.position.set(0, 0.08, -0.48);
  body.add(pack);
  const packBody = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.72, 0.24), MAT.leather);
  packBody.geometry.computeVertexNormals();
  pack.add(packBody);
  const packFlap = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.26, 0.26), MAT.leather);
  packFlap.position.y = 0.28;
  pack.add(packFlap);
  for (const s of [-1, 1]) {
    const strap = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.7, 0.03), MAT.leather);
    strap.position.set(0.26 * s, 0.05, 0.5);
    strap.rotation.x = -0.15;
    body.add(strap);
  }

  // ---- arms / legs (pivot groups for waving and walking) ----
  function limb(x, y, len, r, mat) {
    const g = new THREE.Group();
    g.position.set(x, y, 0);
    const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r * 1.15, len, 14), mat);
    m.position.y = -len / 2;
    g.add(m);
    const hand = new THREE.Mesh(new THREE.SphereGeometry(r * 1.5, 14, 10), mat);
    hand.position.y = -len;
    hand.scale.set(1, 0.8, 1);
    g.add(hand);
    return g;
  }
  const armL = limb(-0.52, 1.35, 0.5, 0.075, MAT.skin);
  const armR = limb(0.52, 1.35, 0.5, 0.075, MAT.skin);
  cham.add(armL, armR);
  const legL = limb(-0.24, 0.42, 0.42, 0.09, MAT.skin);
  const legR = limb(0.24, 0.42, 0.42, 0.09, MAT.skin);
  cham.add(legL, legR);
  for (const leg of [legL, legR]) {
    const foot = new THREE.Mesh(new THREE.SphereGeometry(0.13, 14, 10), MAT.skinDark);
    foot.scale.set(1.3, 0.5, 1.5);
    foot.position.set(0, -0.44, 0.06);
    leg.add(foot);
  }

  // ---- curled tail (row of shrinking spheres along a spiral) ----
  const tail = new THREE.Group();
  tail.position.set(0.1, 0.55, -0.42);
  cham.add(tail);
  const tailSegs = [];
  for (let i = 0; i < 11; i++) {
    const a = i * 0.62;
    const r = 0.11 - i * 0.008;
    const seg = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 10), i % 2 ? MAT.skin : MAT.skinDark);
    seg.position.set(Math.sin(a) * 0.16 * (i / 10 + 0.4), -i * 0.055, -Math.cos(a) * 0.16 * (i / 10 + 0.3));
    tail.add(seg);
    tailSegs.push(seg);
  }

  // ---- head ----
  const neck = new THREE.Group();
  neck.position.y = 1.62;
  cham.add(neck);
  const head = new THREE.Group();
  head.position.y = 0.12;
  neck.add(head);
  const skull = new THREE.Mesh(new THREE.SphereGeometry(0.42, 32, 24), MAT.skin);
  skull.scale.set(1, 0.92, 0.95);
  skull.position.y = 0.3;
  head.add(skull);
  // snout
  const snout = new THREE.Mesh(new THREE.SphereGeometry(0.26, 20, 14), MAT.skin);
  snout.scale.set(1.15, 0.75, 0.9);
  snout.position.set(0, 0.18, 0.3);
  head.add(snout);
  // crest spikes
  for (let i = 0; i < 3; i++) {
    const spike = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.2, 8), MAT.skinDark);
    spike.position.set(0, 0.68 + i * 0.02, 0.05 - i * 0.1);
    spike.rotation.x = -0.4 - i * 0.25;
    head.add(spike);
  }
  // eyes: white ball + pupil, on stalks that swivel
  const eyes = [];
  for (const s of [-1, 1]) {
    const eyeG = new THREE.Group();
    eyeG.position.set(0.2 * s, 0.42, 0.28);
    const white = new THREE.Mesh(new THREE.SphereGeometry(0.13, 18, 14), MAT.white);
    eyeG.add(white);
    const pupil = new THREE.Mesh(new THREE.SphereGeometry(0.065, 14, 10), MAT.dark);
    pupil.position.set(0, 0, 0.085);
    eyeG.add(pupil);
    const glint = new THREE.Mesh(new THREE.SphereGeometry(0.02, 8, 6), MAT.white);
    glint.position.set(0.035, 0.045, 0.13);
    eyeG.add(glint);
    head.add(eyeG);
    eyes.push({ group: eyeG, white, pupil });
  }
  // goggles on the forehead
  const goggles = new THREE.Group();
  goggles.position.set(0, 0.62, 0.22);
  goggles.rotation.x = -0.5;
  head.add(goggles);
  for (const s of [-1, 1]) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.115, 0.028, 10, 24), MAT.leather);
    ring.position.x = 0.16 * s;
    goggles.add(ring);
    const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.02, 20), MAT.lens);
    lens.rotation.x = Math.PI / 2;
    lens.position.x = 0.16 * s;
    goggles.add(lens);
  }
  const goggleBand = new THREE.Mesh(new THREE.TorusGeometry(0.4, 0.02, 8, 32), MAT.leather);
  goggleBand.rotation.x = Math.PI / 2;
  goggleBand.position.y = 0.62;
  goggleBand.scale.set(1, 1, 0.6);
  head.add(goggleBand);
  // mouth: dark opening + lower jaw that drops while speaking
  const mouth = new THREE.Mesh(new THREE.CircleGeometry(0.16, 20), MAT.mouth);
  mouth.scale.set(1.4, 0.5, 1);
  mouth.position.set(0, 0.02, 0.4);
  head.add(mouth);
  const jaw = new THREE.Group();
  jaw.position.set(0, 0.02, 0.38);
  head.add(jaw);
  const jawMesh = new THREE.Mesh(new THREE.SphereGeometry(0.14, 14, 10), MAT.skin);
  jawMesh.scale.set(1.3, 0.45, 0.7);
  jawMesh.position.y = -0.05;
  jaw.add(jawMesh);

  // ---- animation ----
  let blinkAt = performance.now() + 2400;
  let blinking = false;
  let yaw = 0, pitch = 0;

  function animate(now) {
    requestAnimationFrame(animate);
    const t = now / 1000;
    if (now > blinkAt) { blinking = true; if (now > blinkAt + 130) { blinking = false; blinkAt = now + 2200 + Math.random() * 2200; } }

    // head follows the child; idle scanning when nobody is there
    let targetYaw, targetPitch;
    if (faceTarget) {
      targetYaw = THREE.MathUtils.clamp((0.5 - faceTarget.cx) * 0.9, -0.5, 0.5);
      targetPitch = THREE.MathUtils.clamp((faceTarget.cy - 0.42) * 0.5, -0.2, 0.28);
    } else {
      targetYaw = Math.sin(t * 0.4) * 0.18;
      targetPitch = 0.02;
    }
    if (state === 'sad') targetPitch += 0.22;
    yaw += (targetYaw - yaw) * 0.06;
    pitch += (targetPitch - pitch) * 0.06;
    head.rotation.y = yaw;
    head.rotation.x = pitch;
    head.rotation.z = state === 'thinking' ? 0.14 + Math.sin(t * 1.4) * 0.04 : Math.sin(t * 0.8) * 0.015;

    // eyes look toward the child, blink by squashing
    const eyeScaleY = blinking ? 0.12 : 1;
    for (const e of eyes) {
      e.white.scale.y = eyeScaleY;
      e.pupil.scale.y = eyeScaleY;
      e.pupil.position.x = THREE.MathUtils.clamp(-yaw * 0.5, -0.04, 0.04);
      e.pupil.position.y = THREE.MathUtils.clamp(-pitch * 0.4, -0.03, 0.03);
    }

    // jaw + mouth while speaking
    const speaking = state === 'speaking';
    const jawOpen = speaking ? 0.25 + Math.abs(Math.sin(now / 90)) * 0.35 : 0;
    jaw.rotation.x = jawOpen;
    mouth.scale.y = 0.5 + (speaking ? Math.abs(Math.sin(now / 90)) * 0.9 : 0);

    // breathing + tail sway
    torso.scale.y = 1.18 * (1 + Math.sin(t * 1.8) * 0.015);
    tail.rotation.y = Math.sin(t * 1.2) * 0.18;
    tail.rotation.x = Math.sin(t * 0.9) * 0.06;

    // body by state
    let hop = 0;
    if (state === 'happy') {
      hop = Math.abs(Math.sin(t * 5)) * 0.09;
      armR.rotation.z = -2.1 + Math.sin(t * 6) * 0.35; // wave
      armL.rotation.z = 0.3;
    } else if (state === 'listening') {
      cham.rotation.x = 0.06; // lean in
      armR.rotation.z = -0.5; armL.rotation.z = 0.5;
    } else if (state === 'sad') {
      cham.rotation.x = 0.02;
      cham.position.y = -0.04;
      armR.rotation.z = -0.15; armL.rotation.z = 0.15;
    } else {
      cham.rotation.x = 0;
      cham.position.y = 0;
      armR.rotation.z = -0.15 - Math.sin(t * 1.6) * 0.05;
      armL.rotation.z = 0.15 + Math.sin(t * 1.6 + 1) * 0.05;
    }
    cham.position.y += hop + Math.sin(t * 1.6) * 0.012;

    renderer.render(scene, camera);
  }
  requestAnimationFrame(animate);
  window.addEventListener('resize', () => {
    camera.aspect = W() / H();
    camera.updateProjectionMatrix();
    renderer.setSize(W(), H());
  });
  console.info('[MILO 3D Chameleon] ready.');
}
