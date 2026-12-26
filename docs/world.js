// One set of 365 blocks that changes formation as the reader scrolls.
import * as THREE from './vendor/three.module.min.js'
import { EffectComposer } from './vendor/postprocessing/EffectComposer.js'
import { RenderPass } from './vendor/postprocessing/RenderPass.js'
import { UnrealBloomPass } from './vendor/postprocessing/UnrealBloomPass.js'
import { OutputPass } from './vendor/postprocessing/OutputPass.js'
import { RoomEnvironment } from './vendor/environments/RoomEnvironment.js'
import { calendar, coin, ledger, bestShare, rng } from './math.js'

const N = 365, TAU = Math.PI * 2
const C = {
  stone: new THREE.Color('#6c5f70'), dim: new THREE.Color('#352b3a'), ember: new THREE.Color('#ff9a52'),
  blood: new THREE.Color('#8e2333'), bone: new THREE.Color('#d8cbc9'), ghost: new THREE.Color('#5d6f94'),
}
export const CUTS = [0.2, 0.4, 0.6, 0.8, 1, 1.2, 1.4, 1.6, 1.8, 2, 2.5, 3, 3.5, 4, 5, 6, 7, 8, 10]
export const POOLS = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 30, 40, 60, 100, 200, 400, 1000]

const ease = t => t * t * (3 - 2 * t)
const clamp = (v, a, b) => Math.min(b, Math.max(a, v))

export function createWorld(canvas, data, still) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' })
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 0.95
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  const scene = new THREE.Scene()
  scene.background = new THREE.Color('#0c0810')
  scene.fog = new THREE.FogExp2('#0c0810', 0.016)
  const pm = new THREE.PMREMGenerator(renderer)
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture
  scene.environmentIntensity = 0.34
  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 300)

  const key = new THREE.SpotLight('#ffd9b8', 900, 120, 0.62, 0.7, 1.8)
  key.position.set(18, 34, 16); key.castShadow = true
  key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0004; key.shadow.radius = 5
  scene.add(key, key.target)
  const rim = new THREE.DirectionalLight('#a39be0', 0.55); rim.position.set(-14, 30, -20); scene.add(rim)

  // Each block carries its own glow, so a sampled day lights itself.
  const box = new THREE.BoxGeometry(1, 1, 1, 1, 1, 1); box.translate(0, 0.5, 0)
  const glow = new THREE.InstancedBufferAttribute(new Float32Array(N), 1).setUsage(THREE.DynamicDrawUsage)
  box.setAttribute('glow', glow)
  const material = flip => {
    const m = new THREE.MeshPhysicalMaterial({ roughness: 0.3, metalness: 0.12, clearcoat: 1, clearcoatRoughness: 0.18, side: flip ? THREE.BackSide : THREE.FrontSide, transparent: flip, opacity: flip ? 0.6 : 1 })
    m.onBeforeCompile = s => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float glow;varying float vGlow;varying float vUp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGlow=glow;vUp=position.y;')
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vGlow;varying float vUp;').replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\ntotalEmissiveRadiance+=vColor*vGlow*(0.25+0.95*vUp*vUp);${flip ? 'diffuseColor.a*=smoothstep(1.0,0.0,vUp);' : ''}`)
    }
    return m
  }
  const blocks = new THREE.InstancedMesh(box, material(false), N)
  blocks.castShadow = blocks.receiveShadow = true
  blocks.frustumCulled = false
  const mirror = new THREE.InstancedMesh(box, material(true), N)
  mirror.frustumCulled = false; mirror.renderOrder = 1
  blocks.setColorAt(0, C.stone); mirror.instanceColor = blocks.instanceColor
  scene.add(mirror, blocks)

  const floor = new THREE.Mesh(new THREE.CircleGeometry(90, 72), new THREE.MeshPhysicalMaterial({ color: '#0f0a14', roughness: 0.92, metalness: 0, specularIntensity: 0.12, transparent: true, opacity: 0.74 }))
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; floor.renderOrder = 2; scene.add(floor)

  // Haze. One grain for every reading in the archive would be millions, so this is mood and says so nowhere else.
  const grains = 1400, gp = new Float32Array(grains * 3), gr = rng(4)
  for (let i = 0; i < grains; i++) { gp[3 * i] = (gr() - 0.5) * 70; gp[3 * i + 1] = gr() * 20; gp[3 * i + 2] = (gr() - 0.5) * 70 }
  const haze = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(gp, 3)), new THREE.PointsMaterial({ color: '#c9a79a', size: 0.05, transparent: true, opacity: 0.34, depthWrite: false }))
  scene.add(haze)

  // Formations. Each writes x, y, z, width, depth, height, turn, colour, glow for block i.
  const pmv = data.year.x, top = Math.max(...pmv)
  const h = i => 0.35 + 4.6 * Math.sqrt(pmv[i] / top)
  let seed = 11, drawn = ledger(N, 6, 1 / 12, rng(seed)), rival = coin(N, 1 / 6, rng(5))
  let own = false, herd = null
  const flockDraw = () => { herd = Array.from({ length: 13 }, (_, k) => ledger(28, 6, 1 / 12, rng(900 + k)).hits) }
  flockDraw()
  let planHits = null, chosen = { cut: 1.6, pooled: 8, leaked: true }, siege = null
  const cal = calendar(N, 6)
  const out = { x: 0, y: 0, z: 0, w: 0.2, d: 0.2, h: 1, turn: 0, c: new THREE.Color(), g: 0 }
  const set = (x, y, z, w, d, hh, turn, c, g) => { out.x = x; out.y = y; out.z = z; out.w = w; out.d = d; out.h = hh; out.turn = turn; out.c.copy(c); out.g = g }
  const ring = (i, lit) => {
    const a = i / N * TAU, R = 11.5
    set(Math.sin(a) * R, 0, Math.cos(a) * R, 0.145, 0.62, h(i), a, lit ? C.ember : C.stone, lit ? 1.5 : 0)
  }
  const fold = (i, lit, dark) => {
    const row = Math.floor(i / 6), lane = i % 6
    set((lane - 2.5) * 1.5, 0, (row - 30) * 0.62, 0.95, 0.42, h(i) * 0.62, 0, lit ? C.ember : dark, lit ? 1.45 : 0)
  }
  const law = data.law.counts, lawAt = []
  law.forEach((n, b) => { for (let k = 0; k < n; k++) lawAt.push([b, k]) })
  let mapShares = null
  const remap = () => {
    mapShares = CUTS.map(c => POOLS.map(p => bestShare(c / 100, p, data.floor.shares, data.floor.mse, 1 / 6, chosen.leaked)))
  }
  remap()
  const warm = new THREE.Color()
  const form = {
    ring: i => ring(i, cal[i]),
    lanes: i => fold(i, cal[i], C.blood),
    scatter: i => fold(i, drawn.hits[i], C.stone),
    balance: i => {
      const y = drawn.balance[i]
      set((i / N - 0.5) * 25, 0, 0, 0.055, 1.1, 0.5 + 1.25 * (y + 1 / 6), 0, drawn.hits[i] ? C.ember : C.stone, drawn.hits[i] ? 1.2 : 0)
    },
    law: i => {
      const [b, k] = lawAt[i], cols = 5
      set((b - law.length / 2) * 1.02, Math.floor(k / cols) * 0.42, (k % cols - 2) * 0.46, 0.86, 0.4, 0.37, 0, warm.copy(C.ember).lerp(C.blood, clamp((b - 2) / 11, 0, 1)), 0.22)
    },
    flock: i => {
      const site = Math.floor(i / 28), day = i % 28
      if (site > 12) return set(0, -2, 0, 0.01, 0.01, 0.01, 0, C.dim, 0)
      const lit = own ? herd[site][day] : (day + 3) % 6 === 0
      set((day - 13.5) * 0.72, 0, (site - 6) * 1.12, 0.42, 0.72, lit ? 1.9 : 0.4, 0, lit ? C.ember : C.stone, lit ? 1.3 : 0)
    },
    siege: i => {
      if (!siege) return fold(i, false, C.dim)
      const t = i, row = Math.floor(t / 10), on = t < 60
      if (!on) return set((i % 25 - 12) * 1.2, 0, -14 - Math.floor(i / 25) * 1.2, 0.3, 0.3, 0.12, 0, C.dim, 0)
      const past = t < siege.day, seen = past && siege.hits[t], dirty = siege.dirty.has(t)
      set((t % 10 - 4.5) * 1.35, 0, (row - 2.5) * 1.35, 1, 1, dirty ? 2.6 : past ? 0.8 : 0.25, 0, dirty ? C.blood : seen ? C.ember : past ? C.stone : C.dim, seen ? 1.4 : dirty ? 0.8 : t === siege.day ? 1.2 : 0)
    },
    map: i => {
      if (i >= 361) return set(0, -2, 0, 0.01, 0.01, 0.01, 0, C.dim, 0)
      const a = Math.floor(i / 19), b = i % 19, s = mapShares[a][b]
      const hot = Math.abs(CUTS[a] - chosen.cut) < 1e-9 && POOLS[b] === chosen.pooled
      warm.copy(C.dim).lerp(C.ember, s)
      set((b - 9) * 0.82, 0, (9 - a) * 0.82, 0.72, 0.72, 0.18 + 4.6 * s, 0, hot ? C.bone : warm, hot ? 1.7 : 0.12 * s)
    },
    plan: i => ring(i, planHits ? planHits[i % planHits.length] : drawn.hits[i]),
  }
  const shots = {
    ring: { p: [0, 19, 35], t: [0, -0.6, 0], side: 0.262, key: 'Each block is one day at ' + data.year.name + '. Height is fine particle pollution. Lit blocks are the days a one in six calendar would sample.' },
    lanes: { p: [9, 19, 33], t: [0, 0, 2], side: -0.17, key: 'The same year folded into rows of six days. One lane is watched and five are not.' },
    scatter: { p: [-9, 19, 33], t: [0, 0, 2], side: 0.17, key: 'The same year under the ledger at half floor. Watched days fall in every lane.' },
    balance: { p: [-13, 9, 31], t: [0, 2.4, 0], side: -0.215, key: 'Left to right is one year. Height is the balance in samples. Pale line, a plain coin.' },
    law: { p: [-6, 8, 30], t: [0, 2.6, 0], side: 0.285, key: 'How 365 days of the ledger divide by size of surplus. Each step to the right is one third of a sample ahead.' },
    flock: { p: [-13, 19, 30], t: [0, 0, 0], side: -0.265, key: 'Thirteen sites from front to back, twenty eight days from left to right. Lit blocks are samples.' },
    siege: { p: [-3, 14, 19], t: [0, 0, 0], side: 0.2, key: 'Sixty mornings. Lit days were sampled. Red days were dirty.' },
    map: { p: [-15, 19, 27], t: [0, 0.6, 0], side: -0.215, key: 'Left to right, more site-years pooled. Front to back, a stronger reaction. Height is the best floor.' },
    plan: { p: [0, 31, 28], t: [0, 0, 0], side: 0.25, key: 'Your plan on the ring. Before you draw one it shows an example.' },
  }

  const trail = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: '#9fb2e6', transparent: true, opacity: 0 }))
  const zero = new THREE.Mesh(new THREE.BoxGeometry(25.4, 0.015, 0.015), new THREE.MeshBasicMaterial({ color: '#f1e7e1', transparent: true, opacity: 0 }))
  zero.position.set(0, 0.71, 0.62); scene.add(trail, zero)
  const drawTrail = () => trail.geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(rival.balance.flatMap((b, i) => [(i / N - 0.5) * 25, Math.max(0.05, 0.5 + 1.25 * (b + 1 / 6)), 0.62])), 3))
  drawTrail()

  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }))
  composer.addPass(new RenderPass(scene, camera))
  const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.42, 0.7, 0.86); composer.addPass(bloom); composer.addPass(new OutputPass())

  let W = 1, H = 1
  const resize = () => {
    W = innerWidth; H = innerHeight
    const dpr = Math.min(devicePixelRatio || 1, W < 820 ? 1.5 : 1.75)
    renderer.setPixelRatio(dpr); composer.setPixelRatio(dpr)
    renderer.setSize(W, H, false); composer.setSize(W, H)
    camera.aspect = W / H; camera.updateProjectionMatrix()
  }
  resize(); addEventListener('resize', resize)

  const now = Array.from({ length: N }, () => ({ v: new Float32Array(7), c: new THREE.Color(), g: 0 }))
  const mat = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), P = new THREE.Vector3(), S = new THREE.Vector3()
  const tmp = new THREE.Color(), a7 = new Float32Array(7), cam = new THREE.Vector3(), look = new THREE.Vector3(), pt = { x: 0, y: 0 }
  addEventListener('pointermove', e => { pt.x = e.clientX / innerWidth - 0.5; pt.y = e.clientY / innerHeight - 0.5; pt.cx = e.clientX; pt.cy = e.clientY; pt.live = true })
  let first = true, spin = 0, hover = -1
  const ray = new THREE.Raycaster(), v2 = new THREE.Vector2()

  function place(from, to, mix, dt) {
    const settle = first || still ? 1 : 1 - Math.exp(-dt * 7)
    for (let i = 0; i < N; i++) {
      // Blocks leave one after another, so the change of shape can be followed.
      const m = ease(clamp(mix * 1.7 - 0.7 * (i / N), 0, 1)), s = now[i]
      form[from](i); a7.set([out.x, out.y, out.z, out.w, out.d, out.h, out.turn]); tmp.copy(out.c); let g = out.g
      if (m > 0 && to !== from) {
        form[to](i); const b = [out.x, out.y, out.z, out.w, out.d, out.h, out.turn]
        let dturn = b[6] - a7[6]; dturn -= TAU * Math.round(dturn / TAU); b[6] = a7[6] + dturn
        for (let k = 0; k < 7; k++) a7[k] += (b[k] - a7[k]) * m
        a7[1] += Math.sin(m * Math.PI) * 1.8; tmp.lerp(out.c, m); g += (out.g - g) * m
      }
      for (let k = 0; k < 7; k++) s.v[k] += (a7[k] - s.v[k]) * settle
      s.c.lerp(tmp, settle); s.g += (g + (i === hover ? 0.9 : 0) - s.g) * settle
      const v = s.v; q.setFromAxisAngle(up, v[6])
      blocks.setMatrixAt(i, mat.compose(P.set(v[0], v[1], v[2]), q, S.set(v[3], v[5], v[4])))
      mirror.setMatrixAt(i, mat.compose(P.set(v[0], -v[1], v[2]), q, S.set(v[3], -v[5], v[4])))
      blocks.setColorAt(i, s.c); glow.array[i] = s.g
    }
    blocks.instanceMatrix.needsUpdate = mirror.instanceMatrix.needsUpdate = blocks.instanceColor.needsUpdate = glow.needsUpdate = true
    first = false
  }

  function frame(from, to, mix, time, dt) {
    const narrow = W < 820, m = ease(mix), A = shots[from], B = shots[to]
    if (first) { spin = 0 }
    place(from, to, mix, dt)
    const ringy = (from === 'ring' || from === 'plan' ? 1 - m : 0) + (to === 'ring' || to === 'plan' ? (from === to ? 0 : m) : 0)
    if (!still) spin += dt * 0.045 * ringy
    const turn = spin * ringy
    cam.fromArray(A.p).lerp(P.fromArray(B.p), m); look.fromArray(A.t).lerp(S.fromArray(B.t), m)
    const wide = narrow ? clamp(0.8 / camera.aspect, 1, 2) : clamp(1.5 / camera.aspect, 1, 1.5) * clamp(1330 / W, 1, 1.35)
    cam.sub(look).multiplyScalar(wide).applyAxisAngle(up, turn + (still ? 0 : pt.x * 0.1)); cam.y += still ? 0 : -pt.y * 0.8; cam.add(look)
    camera.position.copy(cam); camera.lookAt(look)
    const side = A.side + (B.side - A.side) * m
    camera.setViewOffset(W, H, narrow ? 0 : -side * W, narrow ? H * 0.24 : 0, W, H)
    const bal = (from === 'balance' ? 1 - m : 0) + (to === 'balance' && from !== to ? m : 0)
    trail.material.opacity = 0.75 * bal ** 2; zero.material.opacity = 0.3 * bal ** 2; trail.visible = zero.visible = bal > 0.01
    if (!still) haze.rotation.y = time * 0.006
    bloom.strength = narrow ? 0.32 : 0.42
    composer.render()
  }

  function pick() {
    if (!pt.live) return -1
    ray.setFromCamera(v2.set(pt.x * 2, -pt.y * 2), camera)
    blocks.computeBoundingSphere()
    const hit = ray.intersectObject(blocks, false)[0]
    hover = hit ? hit.instanceId : -1
    return hover
  }

  return {
    frame, pick, pointer: pt, key: s => shots[s].key, left: s => shots[s].side < 0,
    redraw() { drawn = ledger(N, 6, 1 / 12, rng(++seed)); rival = coin(N, 1 / 6, rng(seed + 400)); drawTrail(); return drawn },
    drawn: () => drawn, choose(c) { chosen = { ...chosen, ...c }; if ('leaked' in c) remap() }, share: i => i < 361 ? { cut: CUTS[Math.floor(i / 19)], pooled: POOLS[i % 19], share: mapShares[Math.floor(i / 19)][i % 19] } : null,
    setPlan(hits) { planHits = hits }, setSiege(s) { siege = s }, setOwn(v) { own = v },
  }
}
