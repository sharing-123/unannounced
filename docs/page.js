import * as M from './math.js'

const $ = s => document.querySelector(s)
const still = matchMedia('(prefers-reduced-motion: reduce)').matches
const pct = (v, d = 1) => (100 * v).toFixed(d) + ' percent'
const data = await (await fetch('data.json')).json()
for (const el of document.querySelectorAll('[data-n]')) el.textContent = typeof data.n[el.dataset.n] === 'number' && data.n[el.dataset.n] > 2100 ? data.n[el.dataset.n].toLocaleString('en') : data.n[el.dataset.n]

let world = null
let CUTS, POOLS
try {
  const w = await import('./world.js')
  CUTS = w.CUTS; POOLS = w.POOLS
  world = w.createWorld($('#world'), data, still)
} catch (e) {
  console.warn('3D is off', e)
  document.documentElement.classList.add('nogl')
  CUTS = [0.2, 0.4, 0.6, 0.8, 1, 1.2, 1.4, 1.6, 1.8, 2, 2.5, 3, 3.5, 4, 5, 6, 7, 8, 10]
  POOLS = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 30, 40, 60, 100, 200, 400, 1000]
}

// Price chart, predicted against observed.
{
  const names = { stratified: 'One random day per block', 'ledger 0.25': 'Ledger, quarter floor', 'cap 0.25': 'Capped coin, quarter floor', 'ledger 0.5': 'Ledger, half floor', 'cap 0.5': 'Capped coin, half floor', 'ledger 0.75': 'Ledger, three quarter floor', 'cap 0.75': 'Capped coin, three quarter floor', coin: 'Plain coin' }
  const hue = ['#ffa866', '#f1e7e1', '#9fb2e6'], W = 640, x0 = 232, x1 = 622, step = 34
  const hi = Math.max(...data.tests.flatMap(t => Object.values(t.rows).map(r => Math.max(r.hi, r.pred_ratio)))), X = v => x0 + (v - 1) / (Math.ceil(hi * 10) / 10 - 1) * (x1 - x0)
  let s = ''
  for (let v = 1; v <= hi + 0.05; v += 0.1) s += `<line x1="${X(v)}" x2="${X(v)}" y1="34" y2="${48 + 8 * step}" stroke="#f1e7e1" stroke-opacity="${v < 1.01 ? 0.4 : 0.08}"/><text x="${X(v)}" y="${66 + 8 * step}" text-anchor="middle">${v < 1.01 ? '1' : v.toFixed(1)}</text>`
  Object.entries(names).forEach(([k, label], j) => {
    const y = 58 + j * step
    s += `<text class="n" x="0" y="${y + 4}">${label}</text>`
    data.tests.forEach((t, i) => {
      const r = t.rows[k], yy = y + (i - 1) * 9
      s += `<g><title>${t.label}, ${label}. Observed ${r.ratio.toFixed(3)}, predicted ${r.pred_ratio.toFixed(3)}</title><line x1="${X(r.lo)}" x2="${X(r.hi)}" y1="${yy}" y2="${yy}" stroke="${hue[i]}" stroke-opacity=".5" stroke-width="1.6"/><circle cx="${X(r.ratio)}" cy="${yy}" r="3.6" fill="${hue[i]}"/><circle cx="${X(r.pred_ratio)}" cy="${yy}" r="5.4" fill="none" stroke="${hue[i]}" stroke-width="1.4"/></g>`
    })
  })
  data.tests.forEach((t, i) => { s += `<circle cx="${[4, 236, 392][i]}" cy="12" r="4" fill="${hue[i]}"/><text class="n" x="${[14, 246, 402][i]}" y="16">${t.short}</text>` })
  $('#price').innerHTML = `<svg viewBox="0 0 ${W} ${96 + 8 * step}" role="img" aria-label="Predicted and observed price of eight schedules in three test sets">${s}<text x="${x1}" y="${90 + 8 * step}" text-anchor="end">Error relative to the published calendar</text></svg>`
  $('#priceNote').textContent = data.n.price_note
}

// State means, one calendar against separate ledgers.
{
  const rows = [['1-1', '1 site'], ['2-4', '2 to 4'], ['5-9', '5 to 9'], ['10-19', '10 to 19'], ['20-200', '20 or more']], X = v => 110 + v * 78
  const top = Math.max(...rows.map(([k]) => data.pool[k]['shared calendar'].rmse_pct))
  let s = ''
  rows.forEach(([k, label], j) => {
    const y = 20 + j * 34, a = data.pool[k]['shared calendar'].rmse_pct, b = data.pool[k]['ledger 0.5'].rmse_pct
    s += `<text class="n" x="0" y="${y + 5}">${label}</text><line x1="${X(a)}" x2="${X(b)}" y1="${y}" y2="${y}" stroke="${b < a ? '#ffa866' : '#c4384a'}" stroke-width="3" stroke-opacity=".55"/><circle cx="${X(a)}" cy="${y}" r="6" fill="#b9abb4"/><circle cx="${X(b)}" cy="${y}" r="6" fill="#ffa866"/><text x="${X(a) + (a > b ? 13 : -13)}" y="${y + 5}" text-anchor="${a > b ? 'start' : 'end'}">${a.toFixed(1)}</text><text class="n" x="${X(b) + (a > b ? -13 : 13)}" y="${y + 5}" text-anchor="${a > b ? 'end' : 'start'}">${b.toFixed(1)}</text>`
  })
  $('#flock').innerHTML = `<svg viewBox="0 0 ${X(top) + 60} 180" role="img" aria-label="Error of the state mean by number of sites">${s}</svg><p class="fine">Error of the state mean in percent, by number of sites. Grey, one calendar. Amber, own ledgers at half floor.</p>`
  for (const b of document.querySelectorAll('[data-flock]')) b.onclick = () => {
    for (const o of document.querySelectorAll('[data-flock]')) o.setAttribute('aria-checked', o === b)
    world?.setOwn(b.dataset.flock === 'own')
  }
}

$('#redraw').onclick = () => {
  const d = world ? world.redraw() : M.ledger(365, 6, 1 / 12, Math.random)
  $('#redrawNote').textContent = `${d.hits.filter(Boolean).length} filters used. The calendar uses 61.`
}

// The polluter's game.
{
  let mode = 'calendar', g
  const start = () => {
    const x = mode === 'calendar' ? { hits: M.calendar(60, 6, 3) } : M.ledger(60, 6, 1 / 12, M.secureRandom)
    // The player sees the first twelve mornings before choosing.
    g = { hits: x.hits, day: 12, dirty: new Set(), caught: 0 }
    draw()
  }
  const draw = () => {
    $('#strip').innerHTML = g.hits.map((h, t) => `<i class="${t < g.day ? 'past' : ''} ${t < g.day && h ? 'seen' : ''} ${g.dirty.has(t) ? 'dirty' : ''} ${t === g.day ? 'now' : ''}"></i>`).join('')
    const over = g.dirty.size === 5 || g.day >= 60
    $('#burn').disabled = $('#wait').disabled = over
    const left = 5 - g.dirty.size
    $('#verdict').textContent = over
      ? `${g.caught ? `Caught on ${g.caught} of ${g.dirty.size} dirty days.` : `You hid all ${g.dirty.size}.`} ${mode === 'calendar' ? 'Anyone who can count to six wins this every time.' : `Even a perfect player hides five in a row at most ${pct(M.escape(1 / 12, 5), 0)} of the time.`}`
      : g.dirty.size || g.day > 12 ? `${left} left to hide. ${g.caught ? `Caught ${g.caught} so far.` : 'Not caught yet.'}` : 'Twelve mornings have passed. What do you do today?'
    world?.setSiege({ ...g })
  }
  $('#burn').onclick = () => { g.dirty.add(g.day); if (g.hits[g.day]) g.caught++; g.day++; draw() }
  $('#wait').onclick = () => { g.day++; draw() }
  $('#again').onclick = start
  for (const b of document.querySelectorAll('[data-mode]')) b.onclick = () => {
    mode = b.dataset.mode
    for (const o of document.querySelectorAll('[data-mode]')) o.setAttribute('aria-checked', o === b)
    start()
  }
  start()
}

// The decision.
{
  const f = data.floor, r = 1 / 6
  const go = () => {
    const cut = CUTS[+$('#cut').value], pooled = POOLS[+$('#pool').value], leaked = $('#leaked').checked
    $('#cutOut').textContent = cut + ' percent'; $('#poolOut').textContent = pooled
    const s = M.bestShare(cut / 100, pooled, f.shares, f.mse, r, leaked)
    const err = v => Math.sqrt(M.totalError(v, cut / 100, pooled, f.shares, f.mse, r, leaked))
    const n = Math.ceil(M.tippingPool(0.5, cut / 100, f.shares, f.mse, r, leaked))
    $('#advice').textContent = (s === 0
      ? `Keep the calendar if accuracy is all that matters. Its error is ${pct(err(0), 2)}.`
      : `Use a floor near ${Math.round(s * 100)} percent of the sampling rate. Error falls from ${pct(err(0), 2)} to ${pct(err(s), 2)}.`)
      + ` The half floor ledger overtakes the calendar at ${n.toLocaleString('en')} site-year${n === 1 ? '' : 's'}.`
    world?.choose({ cut, pooled, leaked })
  }
  for (const id of ['#cut', '#pool', '#leaked']) $(id).oninput = go
  $('#cut').value = CUTS.indexOf(1.6); $('#pool').value = POOLS.indexOf(20); go()
}

// Plans that can be sealed.
{
  const d0 = new Date(); $('#pStart').value = new Date(d0.getFullYear() + 1, 0, 1, 12).toISOString().slice(0, 10)
  let plan = []
  const save = (name, type, text) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000) }
  $('#make').onclick = async () => {
    const days = Math.round(+$('#pDays').value), every = +$('#pEvery').value, t0 = Date.parse($('#pStart').value + 'T00:00:00Z')
    if (!(days >= 30 && days <= 1100) || Number.isNaN(t0)) { $('#planOut').textContent = 'Enter a first day and between 30 and 1100 days.'; return }
    const { hits } = M.ledger(days, every, +$('#pFloor').value / every, M.secureRandom)
    plan = hits.flatMap((h, t) => h ? [new Date(t0 + t * 864e5).toISOString().slice(0, 10)] : [])
    const secret = Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2, '0')).join('')
    const mark = crypto.subtle ? await M.seal(plan, secret) : 'needs a secure page'
    $('#planOut').innerHTML = `${plan.length} sampling days. Publish this seal<br><code>${mark}</code><br>and keep this key with the dates<br><code>${secret}</code>`
    $('#csv').disabled = $('#ics').disabled = false
    world?.setPlan(hits)
  }
  $('#csv').onclick = () => save('plan.csv', 'text/csv', 'date\n' + plan.join('\n') + '\n')
  $('#ics').onclick = () => {
    const stamp = new Date().toISOString().replace(/[-:]|\.\d+/g, '')
    save('plan.ics', 'text/calendar', ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//unannounced//EN', ...plan.flatMap(d => ['BEGIN:VEVENT', `UID:${d}@unannounced`, `DTSTAMP:${stamp}`, `DTSTART;VALUE=DATE:${d.replaceAll('-', '')}`, 'SUMMARY:Take a sample', 'END:VEVENT']), 'END:VCALENDAR', ''].join('\r\n'))
  }
}

// Scroll. Each section holds its shape for most of its height, then hands over.
if (world) {
  const secs = [...document.querySelectorAll('[data-scene]')], name = s => s.dataset.scene
  let last = 0, live = true, shown = ''
  const where = () => {
    const y = scrollY, vh = innerHeight
    for (let i = secs.length - 1; i >= 0; i--) {
      const top = secs[i].offsetTop
      if (y >= top - 1 || i === 0) {
        const next = secs[i + 1]; if (!next) return [name(secs[i]), name(secs[i]), 0]
        return [name(secs[i]), name(next), Math.min(1, Math.max(0, (y - (next.offsetTop - vh * 1.0)) / (vh * 0.95)))]
      }
    }
  }
  const say = (from, to, mix) => {
    const k = mix > 0.5 ? to : from
    if (k !== shown) { shown = k; $('#key').textContent = world.key(k); $('#key').classList.toggle('left', world.left(k)) }
    const i = world.pointer.live ? world.pick() : -1, tip = $('#tip')
    let text = ''
    if (i >= 0 && mix < 0.05) {
      const day = new Date(Date.UTC(data.year.year, 0, 1 + i)).toLocaleDateString('en', { day: 'numeric', month: 'long', timeZone: 'UTC' })
      if (['ring', 'lanes', 'scatter'].includes(k)) text = `${day}, ${data.year.x[i].toFixed(1)} µg/m³`
      if (k === 'balance') text = `Day ${i + 1}, balance ${world.drawn().balance[i].toFixed(2)} samples`
      if (k === 'map') { const s = world.share(i); if (s) text = `Cut ${s.cut} percent, ${s.pooled} pooled, floor ${Math.round(100 * s.share)} percent of the rate` }
    }
    tip.style.opacity = text ? 1 : 0
    if (text) { tip.textContent = text; tip.style.transform = `translate(${Math.min(innerWidth - tip.offsetWidth - 10, world.pointer.cx + 14)}px,${world.pointer.cy + 16}px)` }
  }
  const tick = t => {
    if (live) { const dt = Math.min(0.05, (t - last) / 1000 || 0.016); last = t; const w = where(); world.frame(...w, t / 1000, dt); say(...w) }
    requestAnimationFrame(tick)
  }
  document.addEventListener('visibilitychange', () => { live = !document.hidden })
  requestAnimationFrame(tick)
}
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js')
document.documentElement.dataset.ready = 'yes'
