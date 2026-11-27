import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

export async function start({ story = false } = {}) {
  const stage = document.querySelector('#stage');
  const model = (await new GLTFLoader().loadAsync('./product/stool.glb')).scene;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xe8e2d7);
  scene.add(model, new THREE.HemisphereLight(0xfffaf0, 0xb5a795, 2.2));
  const light = new THREE.DirectionalLight(0xfff1db, 2);
  light.position.set(3, 5, 4);
  scene.add(light);

  const bounds = new THREE.Box3().setFromObject(model);
  const sphere = bounds.getBoundingSphere(new THREE.Sphere());
  if (!(sphere.radius > 0) || !Number.isFinite(sphere.radius)) throw new Error('Empty model');
  const radius = sphere.radius;
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const camera = new THREE.PerspectiveCamera(35, 1, radius / 100, radius * 100);
  const canvas = renderer.domElement;
  const controls = new OrbitControls(camera, canvas);
  controls.target.copy(sphere.center);
  controls.enablePan = false;
  controls.enabled = !story;
  controls.minDistance = radius * 1.25;
  controls.maxDistance = radius * 12;
  const render = () => renderer.render(scene, camera);
  controls.addEventListener('change', render);
  function resize() {
    const { clientWidth: width, clientHeight: height } = stage;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    render();
  }
  function frame(direction, scale = 1) {
    const vertical = THREE.MathUtils.degToRad(camera.fov / 2);
    const halfAngle = Math.min(vertical, Math.atan(Math.tan(vertical) * camera.aspect));
    const distance = radius * 1.08 / Math.sin(halfAngle);
    camera.position.copy(direction).normalize().multiplyScalar(distance * scale).add(sphere.center);
    controls.update();
  }
  const reset = () => frame(new THREE.Vector3(1, 0.72, 1.4));
  const finishes = new Map();
  model.traverse(obj => {
    if (!obj.isMesh) return;
    for (const mat of [obj.material].flat()) {
      if (mat.name === 'Finish' && mat.color) finishes.set(mat, mat.color.clone());
    }
  });
  const finish = document.querySelector('#finish');
  if (finish) finish.onchange = () => {
    for (const [mat, original] of finishes) {
      mat.color.copy(finish.value === 'natural' ? original : new THREE.Color('#68432c'));
    }
    render();
  };
  canvas.tabIndex = story ? -1 : 0;
  canvas.setAttribute('aria-label', 'โมเดลสตูลสามมิติ ใช้ลูกศรหมุนและปุ่มบวกลบซูม');
  canvas.addEventListener('keydown', e => {
    const offset = camera.position.clone().sub(controls.target);
    const orbit = new THREE.Spherical().setFromVector3(offset);
    switch (e.key) {
      case 'ArrowLeft': orbit.theta -= 0.15; break;
      case 'ArrowRight': orbit.theta += 0.15; break;
      case 'ArrowUp': orbit.phi -= 0.15; break;
      case 'ArrowDown': orbit.phi += 0.15; break;
      case '+': case '=': orbit.radius /= 1.15; break;
      case '-': orbit.radius *= 1.15; break;
      default: return;
    }
    e.preventDefault();
    orbit.makeSafe();
    camera.position.setFromSpherical(orbit).add(controls.target);
    controls.update();
  });
  resize();
  reset();
  render();
  stage.append(canvas);
  const observer = new ResizeObserver(resize);
  observer.observe(stage);
  if (story) {
    canvas.setAttribute('aria-label', 'มุมมองสตูลไม้ตามบทที่อ่าน');
    canvas.style.touchAction = 'pan-y';
    const chapters = [...document.querySelectorAll('[data-view]')];
    const angles = chapters.map(el => Number(el.dataset.view) * Math.PI / 180);
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    let pending = false;
    function showChapter() {
      pending = false;
      const marker = innerHeight * 0.55;
      let index = chapters.findIndex(el => el.getBoundingClientRect().top > marker) - 1;
      if (index === -2) index = chapters.length - 1;
      index = Math.max(index, 0);
      const next = Math.min(index + 1, chapters.length - 1);
      const rect = chapters[index].getBoundingClientRect();
      const progress = reduced.matches ? 0 : THREE.MathUtils.clamp((marker - rect.top) / rect.height, 0, 1);
      const angle = THREE.MathUtils.lerp(angles[index], angles[next], progress);
      frame(new THREE.Vector3(Math.sin(angle), .60, Math.cos(angle)));
    }
    function schedule() {
      if (!pending) requestAnimationFrame(showChapter);
      pending = true;
    }
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule);
    reduced.addEventListener('change', schedule);
    showChapter();
    return;
  }
  document.querySelector('#reset').hidden = false;
  document.querySelector('#reset').onclick = reset;
  document.querySelector('#finish-control').hidden = finishes.size === 0;
  canvas.focus({ preventScroll: true });
}
