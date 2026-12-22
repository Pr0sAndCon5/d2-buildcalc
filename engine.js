// Fight simulation for calc.py page. Same maths as calc.py score: within a bucket values add, buckets multiply,
// 'dr' combines as 1 - prod(1 - v). An effect with "trigger" is on or off at each moment of the simulated fight;
// one without uses its "uptime" (a slider on the page), so a build with no triggers scores exactly like calc.py score.
function fightEvents(f) {
  // shortcut: one fixed fight pattern (a pack every 15 s, kills spread over 9.6 s of it); make it data if builds need others
  const T = f.seconds, kills = [], grenades = [], orbs = [];
  const n = Math.max(1, Math.round(f.kills * 1.5));
  for (let w = 0; w < T; w += 15)
    for (let i = 0; i < n; i++) {
      const t = w + 0.6 + i * (9 / n) + ((i * 7 + w) % 5) * 0.08;
      if (t < T) kills.push(t);
    }
  kills.forEach((t, i) => { if ((i + 1) % f.orbEvery === 0) orbs.push(t); });
  for (let t = 1; t < T; t += f.grenade) grenades.push(t);
  return { kill: kills, grenade: grenades, orb: orbs };
}

function runBuild(build, f, uptimes) {
  const dt = 0.25, T = f.seconds, ev = fightEvents(f), eff = build.effects;
  const since = (list, t) => { let d = Infinity; for (const x of list) if (x <= t) d = t - x; return d; };
  const near = (t) => (t % 15 < 9.6 ? Math.max(0, f.enemies - ev.kill.filter((k) => k <= t && Math.floor(k / 15) === Math.floor(t / 15)).length) : 0);
  const active = (e, t, seen) => {
    const g = e.trigger;
    if (!g) return null;
    if ((g.not_vs || []).includes(f.target)) return false;
    if (g.on === 'while') {
      const o = eff.find((x) => x.name === g.effect);
      if (!o || seen.includes(o.name)) return false;
      const v = active(o, t, seen.concat(e.name));
      return v === null ? true : v;
    }
    if (g.on === 'near') return near(t) >= (g.min || 1);
    if (g.on === 'combat') return t >= (g.after || 0);
    return since(ev[g.on] || [], t) <= (g.for || 0);
  };
  // u: 1/0 for a triggered effect at time t, else its uptime (slider value or file value)
  const u = (e, t) => { const a = active(e, t - 0.01, []); return a === null ? (uptimes[e.name] ?? e.uptime ?? 1) : (a ? 1 : 0); };
  const mult = (tags, t, peak) => {
    const b = {};
    for (const e of eff) {
      if (e.bucket === 'dr' || !(e.applies || []).some((x) => tags.includes(x))) continue;
      if (peak && (e.trigger?.not_vs || []).includes(f.target)) continue;
      b[e.bucket] = (b[e.bucket] || 0) + e.value * (peak ? 1 : u(e, t));
    }
    return Object.values(b).reduce((m, s) => m * (1 + s), 1);
  };
  const hits = ev.kill.length ? ev.kill : [T / 2];
  const inst = {};
  let total = 0;
  for (const [name, s] of Object.entries(build.instances)) {
    const avg = hits.reduce((a, t) => a + mult(s.tags || [], t, false), 0) / hits.length;
    inst[name] = { base: s.base, avg, peak: mult(s.tags || [], 0, true) };
    if (s.base) total += s.base * avg * hits.length * (s.rate ?? 1);
  }
  const lanes = {};
  let drSum = 0, ticks = 0;
  for (let t = 0; t < T; t += dt, ticks++) {
    drSum += 1 - eff.filter((e) => e.bucket === 'dr').reduce((k, e) => k * (1 - e.value * u(e, t)), 1);
    for (const e of eff) if (e.trigger) (lanes[e.name] = lanes[e.name] || []).push(u(e, t));
  }
  return { inst, total, dr: drSum / ticks, lanes, kills: ev.kill, hits: hits.length };
}

if (typeof module !== 'undefined') module.exports = { runBuild, fightEvents };
