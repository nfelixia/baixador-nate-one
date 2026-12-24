// Fundo vivo do painel NATE ONE: fumaça (paper-design/shaders 0.0.84, Apache-2.0) e partículas.
import { ShaderMount } from "./vendor/shader-mount.js";
import { getShaderColorFromString as c } from "./vendor/get-shader-color-from-string.js";
import { smokeRingFragmentShader } from "./vendor/shaders/smoke-ring.js";
const calmo = matchMedia("(prefers-reduced-motion: reduce)").matches;
const raiz = document.querySelector(".nate"), fumaca = document.querySelector(".fx-smoke"), cv = document.querySelector(".fx-sparks");
const TAM = { u_fit: 1, u_scale: 1, u_rotation: 0, u_originX: .5, u_originY: .5, u_offsetX: 0, u_offsetY: 0, u_worldWidth: 0, u_worldHeight: 0 };
function anel(el, cores, u, vel, max) {
  try { return new ShaderMount(el, smokeRingFragmentShader, { ...TAM, u_colorBack: c("#00000000"), u_colors: cores.map(c), u_colorsCount: cores.length, ...u }, undefined, calmo ? 0 : vel, 0, max ? 1 : undefined, max); }
  catch { /* sem WebGL fica a atmosfera em CSS */ }
}
anel(fumaca, ["#F6C49E", "#E07B45", "#A8461F", "#2E1108"], { u_noiseScale: 2.6, u_thickness: .3, u_radius: .28, u_innerShape: 1.2, u_noiseIterations: 6 }, .35, 960000);
const aro = anel(document.querySelector(".ecl-ring"), ["#FFD2AE", "#E8854F", "#9E4220", "#1A0A05"], { u_noiseScale: 3.2, u_thickness: .12, u_radius: .27, u_innerShape: .5, u_noiseIterations: 6 }, 0);
addEventListener("ocupado", (e) => { if (!calmo) aro?.setSpeed(e.detail ? 1.1 : 0); });

if (!calmo) {
  const g = cv.getContext("2d"), dpr = Math.min(devicePixelRatio || 1, 2), cores = ["255,214,180", "244,160,110", "232,133,79", "255,236,220", "170,205,240"];
  let W, H, t0 = performance.now(), T = 0, raf = 0; const m = { x: -9999, y: -9999 };
  const caber = () => { W = cv.clientWidth; H = cv.clientHeight; cv.width = W * dpr; cv.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0); };
  caber(); addEventListener("resize", caber);
  const nova = () => ({ x: Math.random() * W, y: Math.random() * H, vx: 0, vy: 0, s: Math.random() * 1.5 + .35, life: Math.random(), dur: Math.random() * .003 + .0015, c: cores[Math.random() < .15 ? 4 : Math.random() * 4 | 0], k: Math.random() * 1000 });
  const ps = Array.from({ length: 64 }, nova);
  addEventListener("pointermove", (e) => { m.x = e.clientX; m.y = e.clientY; fumaca.style.transform = `translate(${(e.clientX / innerWidth - .5) * -10}px,${(e.clientY / innerHeight - .5) * -10}px)`; }, { passive: true });
  document.addEventListener("pointerleave", () => { m.x = m.y = -9999; });
  const quadro = (t) => {
    const dt = Math.min(t - t0, 50) / 16; t0 = t; T += dt * .004; g.clearRect(0, 0, W, H);
    if (raiz.dataset.theme === "dark") for (const p of ps) {
      const a = Math.sin(p.x * .0025 + T + p.k) * Math.PI + Math.cos(p.y * .003 - T) * 1.2;
      p.vx += Math.cos(a) * .012 * dt; p.vy += Math.sin(a) * .012 * dt - .004 * dt;
      const dx = p.x - m.x, dy = p.y - m.y, d = Math.hypot(dx, dy) || 1;
      if (d < 120) { const f = (1 - d / 120) * .9; p.vx += (dx / d * f - dy / d * f * .6) * dt; p.vy += (dy / d * f + dx / d * f * .6) * dt; }
      p.vx *= .96; p.vy *= .96; p.x += p.vx * dt; p.y += p.vy * dt; p.life += p.dur * dt;
      if (p.life >= 1) { Object.assign(p, nova()); p.life = 0; }
      const r = p.s * 4, z = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, r);
      z.addColorStop(0, `rgba(${p.c},${Math.sin(p.life * Math.PI) * .44})`); z.addColorStop(1, `rgba(${p.c},0)`);
      g.fillStyle = z; g.beginPath(); g.arc(p.x, p.y, r, 0, 7); g.fill();
    }
    raf = requestAnimationFrame(quadro);
  };
  raf = requestAnimationFrame(quadro);
  document.addEventListener("visibilitychange", () => { cancelAnimationFrame(raf); if (!document.hidden) { t0 = performance.now(); raf = requestAnimationFrame(quadro); } });
}
