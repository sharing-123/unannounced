// The same rules as src/unannounced/core.py, kept free of the page so node can test them.
export const certainDays = (r, m) => (r - m) / (1 - m)
export const leakBias = (cut, r, m) => cut * certainDays(r, m) * (1 / r - 1)
export const escape = (m, v) => (1 - m) ** v

export function rng(seed) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export function secureRandom() {
  const b = new Uint32Array(2)
  crypto.getRandomValues(b)
  return (b[0] * 2097152 + (b[1] >>> 11)) / 9007199254740992
}

// Balances are kept in whole units of 1/every so nothing drifts.
export function ledger(days, every, floor, random, burn = 400) {
  let units = Math.floor(random() * every)
  const hits = [], balance = [], certain = []
  for (let t = -burn; t < days; t++) {
    const sure = units <= 0
    const hit = random() < floor || sure
    units += (hit ? every : 0) - 1
    if (t >= 0) { hits.push(hit); balance.push(units / every); certain.push(sure) }
  }
  return { hits, balance, certain }
}

export function coin(days, rate, random) {
  let b = 0
  const hits = [], balance = []
  for (let t = 0; t < days; t++) { const h = random() < rate; b += (h ? 1 : 0) - rate; hits.push(h); balance.push(b) }
  return { hits, balance }
}

export const calendar = (days, every, start = 0) => Array.from({ length: days }, (_, t) => (t + every - start) % every === 0)

const lerpCurve = (shares, mse, s) => {
  const k = Math.min(shares.length - 2, Math.max(0, shares.findIndex(v => v >= s) - 1))
  const w = (s - shares[k]) / (shares[k + 1] - shares[k])
  return mse[k] * (1 - w) + mse[k + 1] * w
}

// Squared error of one floor share, with cut and mse in relative units.
export function totalError(share, cut, pooled, shares, mse, rate, leaked) {
  const bias = leaked || share === 0 ? leakBias(cut, rate, share * rate) : 0
  return lerpCurve(shares, mse, share) / pooled + bias * bias
}

export function bestShare(cut, pooled, shares, mse, rate, leaked) {
  let best = [Infinity, 0]
  for (let k = 0; k <= 20; k++) {
    const e = totalError(k / 20, cut, pooled, shares, mse, rate, leaked)
    if (e < best[0] - 1e-15) best = [e, k / 20]
  }
  return best[1]
}

export function tippingPool(share, cut, shares, mse, rate, leaked) {
  const b0 = leakBias(cut, rate, 0), b1 = leaked ? leakBias(cut, rate, share * rate) : 0
  return (lerpCurve(shares, mse, share) - mse[0]) / (b0 * b0 - b1 * b1)
}

export async function seal(plan, secret) {
  const bytes = new TextEncoder().encode(secret + '\n' + JSON.stringify(plan))
  const hash = await crypto.subtle.digest('SHA-256', bytes)
  return [...new Uint8Array(hash)].map(b => b.toString(16).padStart(2, '0')).join('')
}
