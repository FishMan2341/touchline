// Touchline: the playable clip. Two canvases (TV picture, plan of the pitch) drawn from data.json.
// Board seconds come from the Python package's own on-screen test; this file only adds them up and draws.
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const C = { grass: "#12683f", mow: "#176f45", line: "#f4faf6", off: "#0b1f15", ink: "#0c1411", lamp: "#ffffff", brand: "#ffd400", stand: "#0c1411" };
const OFFSET = 4, BOARD = 0.9, DRAWN = 2;          // metres behind the line, real height, how much taller boards are drawn
const LEFT = 105, RIGHT = 172, N = 239;
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const pounds = v => "£" + Math.round(v).toLocaleString("en-GB");
const clock = s => { s = Math.round(s); return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")} s`; };

// Walk around the pitch: up the left end, along the far side, down the right end.
const WALK = [...Array(67).keys()].map(i => LEFT + i).concat([...Array(105).keys()], [...Array(67).keys()].map(i => N - 1 - i));
const STOPS = [0, 67, 172, 239];
// Panels of 7 to 9 m that respect the price zones.
const PANELS = [];
{ let i = 0; for (const n of [9, 9, 9, 8, 7, 7, 7, 7, 7, 8, 9, 9, 9]) { PANELS.push([i, i + n]); i += n; }
  for (const s of [LEFT, RIGHT]) { i = s; for (const n of [7, 7, 8, 7, 8, 7, 8, 7, 8]) { PANELS.push([i, i + n]); i += n; } } }

export function makeScene(D) {
  const [L, W] = D.pitch, seat = D.seat;
  // Ends of each 1 m board piece, ordered so that text reads left to right from the pitch.
  const seg = [];
  for (let i = 0; i < 105; i++) { const x = (i - 52) * L / 105; seg.push([[x - .5, W / 2 + OFFSET], [x + .5, W / 2 + OFFSET]]); }
  for (const s of [-1, 1]) for (let i = 0; i < 67; i++) {
    const y = (i - 33) * W / 68, x = s * (L / 2 + OFFSET), a = [x, y - .5], b = [x, y + .5];
    seg.push(s < 0 ? [a, b] : [b, a]);
  }
  const arc = (cx, cy, r, a, b) => [...Array(33).keys()].map(i => { const t = a + (b - a) * i / 32; return [cx + r * Math.cos(t), cy + r * Math.sin(t)]; });
  const lines = [[[-L / 2, -W / 2], [L / 2, -W / 2], [L / 2, W / 2], [-L / 2, W / 2], [-L / 2, -W / 2]], [[0, -W / 2], [0, W / 2]], arc(0, 0, 9.15, 0, 2 * Math.PI)];
  for (const s of [-1, 1]) {
    for (const [d, w] of [[16.5, 40.32], [5.5, 18.32]]) lines.push([[s * L / 2, -w / 2], [s * (L / 2 - d), -w / 2], [s * (L / 2 - d), w / 2], [s * L / 2, w / 2]]);
    const h = Math.acos(5.5 / 9.15), c = s < 0 ? 0 : Math.PI;
    lines.push(arc(s * (L / 2 - 11), 0, 9.15, c - h, c + h));
  }
  const fine = lines.map(p => p.flatMap((a, i) => { if (!i) return [a]; const b = p[i - 1], n = Math.ceil(Math.hypot(a[0] - b[0], a[1] - b[1]) / 4);
    return [...Array(n).keys()].map(k => [b[0] + (a[0] - b[0]) * (k + 1) / n, b[1] + (a[1] - b[1]) * (k + 1) / n]); }));

  const last = D.pose.length - 1;
  const mix = (a, b, k) => a + (b - a) * k;
  function at(t) {
    const f = clamp(t * D.fps, 0, last), i = Math.floor(f), j = Math.min(last, i + 1), k = f - i;
    const [pan, tilt, foc] = [0, 1, 2].map(c => mix(D.pose[i][c], D.pose[j][c], k) * D.pose_scale[c]);
    const s = Math.sin(pan), c = Math.cos(pan), sp = Math.sin(tilt), cp = Math.cos(tilt);
    const cam = { f: foc, d: [s * cp, c * cp, -sp], r: [c, -s, 0], u: [s * sp, c * sp, cp] };
    const people = [];
    for (let p = 0; p < 22; p++) {
      const a = D.players[i], b = D.players[j], q = p * 3, far = Math.hypot(a[q] - b[q], a[q + 1] - b[q + 1]) > 40;
      people.push([far ? a[q] / 10 : mix(a[q], b[q], k) / 10, far ? a[q + 1] / 10 : mix(a[q + 1], b[q + 1], k) / 10, a[q + 2], p < 11 ? 0 : 1]);
    }
    const ball = [0, 1, 2].map(c => mix(D.ball_cm[i][c], D.ball_cm[j][c], k) / 100);
    return { cam, people, ball, frame: i };
  }
  // Point on the board line at walk distance v; sides never mix because boards stop at corners.
  const along = (v, b) => { const k = b.at < 67 ? 0 : b.at < 172 ? 1 : 2; return k === 0 ? [-L / 2 - OFFSET, (v - 33.5) * W / 68] : k === 1 ? [(v - 119.5) * L / 105, W / 2 + OFFSET] : [L / 2 + OFFSET, (205.5 - v) * W / 68]; };
  const span = b => [along(b.at + .5 - b.length / 2, b), along(b.at + .5 + b.length / 2, b)];
  const seconds = (i, t) => { const f = t * D.fps; let n = 0; for (const [a, b] of D.on[i]) { if (f <= a) break; n += Math.min(b, f) - a; } return n / D.fps; };
  const isOn = (i, frame) => D.on[i].some(([a, b]) => frame >= a && frame < b);

  // ---- TV picture
  const label = document.createElement("canvas"), lx = label.getContext("2d");
  function tv(cv, t, brand) {
    const w = cv.width, h = cv.height, g = cv.getContext("2d"), S = at(t), { f, d, r, u } = S.cam;
    const toCam = p => { const x = p[0] - seat[0], y = p[1] - seat[1], z = (p[2] || 0) - seat[2]; return [x * r[0] + y * r[1], x * u[0] + y * u[1] + z * u[2], x * d[0] + y * d[1] + z * d[2]]; };
    const toPx = c => [(f * c[0] / c[2] + 1) / 2 * w, h / 2 - f * c[1] / c[2] * w / 2];
    const px = p => { const c = toCam(p); return c[2] > 1 ? toPx(c) : null; };
    const poly = (pts, fill) => {
      const q = pts.map(toCam), out = [];
      q.forEach((a, i) => { const b = q[(i + 1) % q.length]; if (a[2] >= 2) out.push(a); if ((a[2] >= 2) !== (b[2] >= 2)) { const k = (2 - a[2]) / (b[2] - a[2]); out.push(a.map((v, c) => v + (b[c] - v) * k)); } });
      if (out.length < 3) return;
      g.beginPath(); out.forEach((c, i) => { const [x, y] = toPx(c); i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.closePath(); g.fillStyle = fill; g.fill();
    };
    g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = C.stand; g.fillRect(0, 0, w, h);
    const X = L / 2 + OFFSET, Y = W / 2 + OFFSET;
    poly([[-X, -52], [X, -52], [X, Y], [-X, Y]], C.grass);
    for (let i = 0; i < 18; i += 2) poly([[-L / 2 + i * L / 18, -W / 2], [-L / 2 + (i + 1) * L / 18, -W / 2], [-L / 2 + (i + 1) * L / 18, W / 2], [-L / 2 + i * L / 18, W / 2]], C.mow);
    g.strokeStyle = C.line; g.lineCap = "round";
    for (const p of fine) for (let i = 1; i < p.length; i++) {
      const a = toCam(p[i - 1]), b = toCam(p[i]); if (a[2] < 2 || b[2] < 2) continue;
      g.lineWidth = Math.max(1, f * w / 2 * .14 / ((a[2] + b[2]) / 2)); const A = toPx(a), B = toPx(b);
      g.beginPath(); g.moveTo(...A); g.lineTo(...B); g.stroke();
    }
    // a flat texture bent onto a board: a few thin slices, each a plain affine copy
    const paste = (tex, tw, a, b, slices) => {
      for (let k = 0; k < slices; k++) {
        const P = q => { const v = q / slices; return [a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v]; };
        const p0 = P(k), p1 = P(k + 1), H = BOARD * DRAWN, A = px([...p0, H]), B = px([...p1, H]), Z = px([...p0, 0]); if (!A || !B || !Z) continue;
        const sw = tw / slices, sh = tex.height;
        g.setTransform((B[0] - A[0]) / sw, (B[1] - A[1]) / sw, (Z[0] - A[0]) / sh, (Z[1] - A[1]) / sh, A[0], A[1]);
        g.drawImage(tex, k * sw, 0, sw, sh, 0, 0, sw * 1.03, sh);
      }
      g.setTransform(1, 0, 0, 1, 0, 0);
    };
    const quad = (a, b, fill) => { const H = BOARD * DRAWN; poly([[...a, 0], [...b, 0], [...b, H], [...a, H]], fill); };
    const ends = ([i, j]) => { const a = seg[i], b = seg[j - 1]; return i >= RIGHT ? [b[0], a[1]] : [a[0], b[1]]; };
    const write = (text, m, bg, fg) => {
      const hh = 72, ww = Math.round(m / (BOARD * DRAWN) * hh); label.width = ww; label.height = hh; lx.fillStyle = bg; lx.fillRect(0, 0, ww, hh);
      lx.font = `800 52px "Archivo Wide"`; lx.textAlign = "center"; lx.textBaseline = "middle"; lx.fillStyle = fg;
      const k = Math.min(1, (ww - 16) / lx.measureText(text).width); lx.setTransform(k, 0, 0, Math.max(k, .72), ww / 2, hh / 2 + 3); lx.fillText(text, 0, 0); lx.setTransform(1, 0, 0, 1, 0, 0); return ww;
    };
    for (const P of PANELS) {
      const [a, b] = ends(P), A = px([...a, 0]), B = px([...b, 0]);
      if (!A || !B || Math.max(A[0], B[0]) < -20 || Math.min(A[0], B[0]) > w + 20) continue;
      let s = 0; for (let i = P[0]; i < P[1]; i++) s += seconds(i, t); s /= P[1] - P[0];
      const k = clamp(s / 26, 0, 1), v = Math.round(34 + 221 * k ** .8), bg = `rgb(${v},${Math.min(255, v + 8)},${v})`;
      quad(a, b, bg);
      // write the seconds on the widest part of the panel the visitor's board leaves free
      const m = P[1] - P[0], proj = q => ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2);
      let free = [0, 1]; const same = P[0] >= RIGHT ? brand.at >= 172 : P[0] >= LEFT ? brand.at < 67 : brand.at >= 67 && brand.at < 172;
      if (same) { const [u0, u1] = span(brand).map(proj).map(v => clamp(v, 0, 1)); if (u1 > u0) free = u0 > 1 - u1 ? [0, u0] : [u1, 1]; }
      const fm = (free[1] - free[0]) * m, on = v => [a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v];
      if (fm > 4.5) paste(label, write(`${Math.round(s)} s`, fm, bg, v > 105 ? C.ink : "#dfe9e3"), on(free[0]), on(free[1]), 5);
      const e = px([...a, 0]), e2 = px([...a, BOARD * DRAWN]); g.strokeStyle = C.ink; g.lineWidth = Math.max(1, w / 700); g.beginPath(); g.moveTo(...e); g.lineTo(...e2); g.stroke();
    }
    { const [a, b] = span(brand); quad(a, b, C.brand); paste(label, write(brand.name || " ", brand.length, C.brand, C.ink), a, b, 14); }
    // goals, drawn after the boards behind them
    for (const s of [-1, 1]) { const q = [[s * L / 2, -3.66, 0], [s * L / 2, -3.66, 2.44], [s * L / 2, 3.66, 2.44], [s * L / 2, 3.66, 0]].map(px); if (q.some(p => !p)) continue;
      g.strokeStyle = C.lamp; g.lineWidth = Math.max(1.5, w / 380); g.lineJoin = "round"; g.beginPath(); q.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.stroke(); }
    const bits = S.people.filter(p => p[2]).map(p => ({ p, c: toCam(p) })).concat({ ball: 1, p: S.ball, c: toCam([S.ball[0], S.ball[1], 0]) }).filter(o => o.c[2] > 2).sort((a, b) => b.c[2] - a.c[2]);
    for (const o of bits) {
      const m = f * w / 2 / o.c[2], [x, y] = toPx(o.c);                      // pixels per metre there
      g.fillStyle = "rgba(6,30,18,.45)"; g.beginPath(); g.ellipse(x, y, m * (o.ball ? .3 : .62), m * (o.ball ? .1 : .2), 0, 0, 7); g.fill();
      if (o.ball) { const b = px(S.ball), R = Math.max(2.4, m * .2); g.fillStyle = C.lamp; g.strokeStyle = C.ink; g.lineWidth = Math.max(1, R / 3); g.beginPath(); g.arc(b[0], b[1] - R, R, 0, 7); g.fill(); g.stroke(); continue; }
      g.fillStyle = o.p[3] ? C.ink : C.lamp; g.beginPath(); g.moveTo(x - m * .13, y); g.lineTo(x - m * .33, y - m * 1.45); g.quadraticCurveTo(x, y - m * 1.75, x + m * .33, y - m * 1.45); g.lineTo(x + m * .13, y); g.closePath(); g.fill();
      if (o.p[3]) { g.strokeStyle = "rgba(255,255,255,.5)"; g.lineWidth = Math.max(1, m * .035); g.stroke(); }
      g.beginPath(); g.arc(x, y - m * 1.9, m * .24, 0, 7); g.fill(); if (o.p[3]) g.stroke();
    }
  }

  // ---- plan of the pitch, with airtime growing outward from every metre of board
  const VIEW = { x: 79, top: 60, bottom: 62.5 };
  const planRatio = (VIEW.top + VIEW.bottom) / (2 * VIEW.x);
  const out = i => i < LEFT ? [0, 1] : i < RIGHT ? [-1, 0] : [1, 0];
  function plan(cv, t, brand, average, dpr = 1) {
    const w = cv.width, k = w / (2 * VIEW.x), g = cv.getContext("2d"), S = at(t), { f, d, r, u } = S.cam;
    const P = (x, y) => [(x + VIEW.x) * k, (VIEW.top - y) * k];
    const box = (x0, y0, x1, y1, fill) => { const [a, b] = P(x0, y1), [c, e] = P(x1, y0); g.fillStyle = fill; g.fillRect(a, b, c - a, e - b); };
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, w, cv.height);
    for (let i = 0; i < 18; i += 2) box(-L / 2 + i * L / 18, -W / 2, -L / 2 + (i + 1) * L / 18, W / 2, C.mow);
    if (!average) {
      const foot = (X, Y) => { const v = [0, 1, 2].map(c => d[c] + X / f * r[c] + Y * 9 / 16 / f * u[c]), q = v[2] < -1e-6 ? -seat[2] / v[2] : Infinity, lim = v[1] > 0 ? (W / 2 + OFFSET - seat[1]) / v[1] : Infinity, s = Math.min(q, lim, 150 / Math.hypot(v[0], v[1])); return P(seat[0] + s * v[0], seat[1] + s * v[1]); };
      const q = [foot(-1, 1), foot(1, 1), foot(1, -1), foot(-1, -1)], c = P(seat[0], seat[1]);
      g.save(); g.beginPath(); { const [x, y] = P(-L / 2 - OFFSET, W / 2 + OFFSET); g.rect(x, y, (L + 2 * OFFSET) * k, cv.height); } g.clip();
      g.fillStyle = "rgba(255,255,255,.17)"; g.beginPath(); q.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath(); g.fill(); g.restore();
      g.strokeStyle = "rgba(255,255,255,.55)"; g.lineWidth = dpr; g.beginPath(); g.moveTo(...q[3]); g.lineTo(...c); g.lineTo(...q[2]); g.stroke();
    }
    g.strokeStyle = C.line; g.lineWidth = 1.25 * dpr; g.lineJoin = "miter";
    for (const p of lines) { g.beginPath(); p.forEach((q, i) => i ? g.lineTo(...P(...q)) : g.moveTo(...P(...q))); g.stroke(); }
    const mine = new Set(cover(brand).filter(c => c[1] > .4).map(c => c[0]));
    const unit = average ? 17 / 1425 : 17 / 34, thick = 2, gap = .5, X = L / 2 + OFFSET, Y = W / 2 + OFFSET;
    g.font = `500 ${11 * dpr}px Archivo`; g.textBaseline = "middle";
    for (const [v, txt] of average ? [[600, "10 min"], [1200, "20 min"]] : [[15, "15 s"], [30, "30 s"]]) {
      const o = thick + gap + v * unit; g.strokeStyle = "rgba(255,255,255,.3)"; g.lineWidth = dpr;
      g.beginPath(); [[-X - o, -33.5], [-X - o, 33.5]].forEach((p, i) => i ? g.lineTo(...P(...p)) : g.moveTo(...P(...p))); g.moveTo(...P(X + o, -33.5)); g.lineTo(...P(X + o, 33.5)); g.moveTo(...P(-52.5, Y + o)); g.lineTo(...P(52.5, Y + o)); g.stroke();
      g.fillStyle = "#fff"; g.textAlign = "left"; g.fillText(txt, ...P(54, Y + o));
    }
    for (let i = 0; i < N; i++) {
      const [ox, oy] = out(i), on = !average && isOn(i, S.frame), c = [(seg[i][0][0] + seg[i][1][0]) / 2, (seg[i][0][1] + seg[i][1][1]) / 2], v = (average ? D.match_seconds[i] : seconds(i, t)) * unit, me = mine.has(i);
      const strip = (a, b, fill) => ox ? box(Math.min(c[0] + ox * a, c[0] + ox * b), c[1] - .51, Math.max(c[0] + ox * a, c[0] + ox * b), c[1] + .51, fill) : box(c[0] - .51, c[1] + a, c[0] + .51, c[1] + b, fill);
      strip(0, thick, on ? C.lamp : C.off);
      if (v > 0) strip(thick + gap, thick + gap + v, me ? C.brand : average || on ? "rgba(255,255,255,.92)" : "rgba(255,255,255,.62)");
    }
    { const [a, b] = span(brand), [ox, oy] = brand.at < 67 ? [-thick, 0] : brand.at < 172 ? [0, thick] : [thick, 0]; box(Math.min(a[0], b[0], a[0] + ox), Math.min(a[1], b[1], a[1] + oy), Math.max(a[0], b[0], b[0] + ox), Math.max(a[1], b[1], b[1] + oy), C.brand); }
    if (!average) for (const p of S.people) { const [x, y] = P(p[0], p[1]); g.beginPath(); g.arc(x, y, 2.6 * dpr, 0, 7); g.fillStyle = p[3] ? C.ink : C.lamp; g.fill(); }
    if (!average) { const [x, y] = P(S.ball[0], S.ball[1]); g.beginPath(); g.arc(x, y, 2.4 * dpr, 0, 7); g.fillStyle = C.lamp; g.fill(); g.lineWidth = 1.5 * dpr; g.strokeStyle = C.ink; g.stroke(); }
    const [cx, cy] = P(seat[0], seat[1]); g.fillStyle = "#fff"; g.fillRect(cx - 7 * dpr, cy - 4 * dpr, 14 * dpr, 9 * dpr); g.fillRect(cx - 3 * dpr, cy - 8 * dpr, 6 * dpr, 5 * dpr);
    g.font = `600 ${12 * dpr}px Archivo`; g.textAlign = "left"; g.fillText("Main TV camera", cx + 13 * dpr, cy + dpr);
    g.textAlign = "right"; const brief = w / dpr < 480; g.fillText(brief ? "Far" : "Far half", ...P(-X - 1, W / 2 + 3.5)); g.fillText(brief ? "Near" : "Near half", ...P(-X - 6, -28));
  }
  const spot = b => { const [p, q] = span(b), [ox, oy] = b.at < 67 ? [-1, 0] : b.at < 172 ? [0, 1] : [1, 0]; return { x: (p[0] + q[0]) / 2 + ox, y: (p[1] + q[1]) / 2 + oy }; };
  return { tv, plan, seconds, isOn, spot, VIEW, planRatio, duration: D.pose.length / D.fps };
}

// Metres a board covers, as [segment, fraction].
const cover = b => { const a = b.at + .5 - b.length / 2, z = a + b.length, o = []; for (let v = Math.floor(a); v < z; v++) o.push([WALK[v], Math.min(z, v + 1) - Math.max(a, v)]); return o; };

// Keep a board on one straight side; `dir` lets a key press step round a corner.
export function settle(at, length, dir = 0) {
  at = clamp(Math.floor(at), 0, N - 1);
  const pad = Math.ceil(length / 2 - .5), k = at < 67 ? 0 : at < 172 ? 1 : 2, lo = STOPS[k] + pad, hi = STOPS[k + 1] - 1 - pad;
  if (dir > 0 && at > hi && k < 2) return STOPS[k + 1] + pad;
  if (dir < 0 && at < lo && k > 0) return STOPS[k] - 1 - pad;
  return clamp(at, lo, hi);
}

function describe(at) {
  if (at >= 67 && at < 172) { const m = at - 119; return m === 0 ? "Far touchline, at halfway" : `Far touchline, ${Math.abs(m)} m ${m < 0 ? "left" : "right"} of halfway`; }
  const right = at >= 172, m = right ? 205 - at : at - 33;
  return `Behind the ${right ? "right" : "left"} goal, ` + (m === 0 ? "level with its centre" : `${Math.abs(m)} m toward the ${m > 0 ? "far" : "near"} side`);
}

async function main() {
  const D = await (await fetch(new URL("data.json", import.meta.url))).json(), scene = makeScene(D);
  await Promise.all([document.fonts.load('800 40px "Archivo Wide"'), document.fonts.load("500 12px Archivo")]).catch(() => 0);
  const tvc = $("#tv"), pc = $("#plan"), handle = $("#handle"), play = $("#play-toggle"), scrub = $("#scrub"), pos = $("#position"), len = $("#length"), name = $("#brand");
  const st = { t: calm.matches ? 58 : 27, playing: false, speed: 3, average: false, brand: { at: 185, length: 6, name: "YOUR BRAND" } };
  let visible = true, prev = 0;
  const fit = () => { const dpr = Math.min(2, devicePixelRatio || 1); st.dpr = dpr;
    for (const [c, ratio] of [[tvc, 9 / 16], [pc, scene.planRatio]]) { const w = Math.round(c.clientWidth * dpr); if (c.width !== w) { c.width = w; c.height = Math.round(w * ratio); } } };
  const sum = a => cover(st.brand).reduce((s, [i, w]) => s + w * a[i], 0);
  const inClip = () => cover(st.brand).reduce((s, [i, w]) => s + w * scene.seconds(i, st.t), 0) / st.brand.length;
  function draw() {
    fit(); scene.tv(tvc, st.t, st.brand); scene.plan(pc, st.t, st.brand, st.average, st.dpr);
    const q = scene.spot(st.brand), k = pc.clientWidth / (2 * scene.VIEW.x);
    handle.style.transform = `translate(${(q.x + scene.VIEW.x) * k}px, ${(scene.VIEW.top - q.y) * k}px)`;
    $("#clip-seconds").textContent = `${Math.round(inClip())} s`; $("#clip-of").textContent = `of ${Math.round(st.t)} s played`;
    const c = Math.floor(D.start_second + st.t); $("#clock").textContent = `${Math.floor(c / 60)}:${String(c % 60).padStart(2, "0")}`;
    if (document.activeElement !== scrub || st.playing) scrub.value = st.t;
    scrub.setAttribute("aria-valuetext", `${Math.round(st.t)} of ${scene.duration} seconds`);
  }
  function price() {
    const b = st.brand, map = sum(D.map) * 1e5, club = sum(D.rochdale) * 1e5, top = 5000 * b.length / 6, where = describe(b.at), times = club / map;
    pos.value = b.at; pos.setAttribute("aria-valuetext", where); $("#where").textContent = where;
    $("#match-time").textContent = clock(sum(D.match_seconds) / b.length);
    $("#by-map").textContent = $("#near-map").textContent = pounds(map); $("#by-club").textContent = $("#near-club").textContent = pounds(club);
    $("#bar-map").style.width = `${map / top * 100}%`; $("#bar-club").style.width = `${club / top * 100}%`;
    $("#verdict").textContent = times > 1.05 ? `The list price is ${times.toFixed(1)} times this board's share of main-camera exposure.` : times < .95 ? `This board gets ${(1 / times).toFixed(1)} times the main-camera exposure its list price would suggest.` : "The list price and the exposure agree here.";
    $$("[data-brand]").forEach(e => e.textContent = b.name || "Your brand");
    $$("[data-yours]").forEach(e => e.textContent = { share: (sum(D.map) * 100).toFixed(1) + "% of exposure", price: pounds(map) + " by exposure" }[e.dataset.yours]);
    $$("[data-go]").forEach(e => e.setAttribute("aria-pressed", String(settle(+e.dataset.go, b.length) === b.at)));
  }
  const move = (at, dir) => { st.brand.at = settle(at, st.brand.length, dir); price(); draw(); };
  const setPlay = on => { if (on && st.t >= scene.duration) st.t = 0; st.playing = on; play.textContent = on ? "Pause" : st.t >= scene.duration ? "Replay" : "Play"; if (on) { prev = 0; requestAnimationFrame(tick); } };
  function tick(now) {
    if (!st.playing) return;
    if (visible && !document.hidden) { if (prev) st.t = Math.min(scene.duration, st.t + Math.min(.1, (now - prev) / 1000) * st.speed); prev = now; draw(); if (st.t >= scene.duration) return setPlay(false); } else prev = 0;
    requestAnimationFrame(tick);
  }
  play.onclick = () => setPlay(!st.playing);
  scrub.oninput = () => { setPlay(false); st.t = +scrub.value; draw(); play.textContent = st.t >= scene.duration ? "Replay" : "Play"; };
  $$("[name=speed]").forEach(r => r.onchange = () => st.speed = +r.value);
  $$("[name=view]").forEach(r => r.onchange = () => { st.average = r.value === "match"; draw(); });
  pos.oninput = () => { const v = +pos.value; move(v, Math.abs(v - st.brand.at) === 1 ? v - st.brand.at : 0); };
  len.onchange = () => { st.brand.length = +len.value; move(st.brand.at); };
  name.oninput = () => { st.brand.name = name.value.trim().toUpperCase(); price(); draw(); };
  $$("[data-go]").forEach(b => b.onclick = () => move(+b.dataset.go));
  // Drag anywhere near the boards: take the nearest metre on the walk round the pitch.
  const nearest = e => { const r = pc.getBoundingClientRect(), k = r.width / (2 * scene.VIEW.x), x = (e.clientX - r.left) / k - scene.VIEW.x, y = scene.VIEW.top - (e.clientY - r.top) / k;
    let best = 0, bd = 1e9; for (let i = 0; i < N; i++) { const q = scene.spot({ at: i, length: 1 }), v = (q.x - x) ** 2 + (q.y - y) ** 2; if (v < bd) { bd = v; best = i; } } return best; };
  handle.addEventListener("pointerdown", e => { e.preventDefault(); handle.setPointerCapture(e.pointerId); handle.classList.add("held"); });
  handle.addEventListener("pointermove", e => { if (handle.hasPointerCapture(e.pointerId)) move(nearest(e)); });
  for (const n of ["pointerup", "pointercancel"]) handle.addEventListener(n, () => handle.classList.remove("held"));
  pc.addEventListener("click", e => move(nearest(e)));
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe($("#stage"));
  new ResizeObserver(draw).observe($("#stage"));
  calm.addEventListener("change", () => calm.matches && setPlay(false));
  $("#stage").classList.add("ready"); price(); draw(); setPlay(!calm.matches);
}

// Chart values on hover; the same numbers are in the tables under each chart.
function tips() {
  const tip = document.createElement("div"); tip.className = "tip"; tip.hidden = true; document.body.append(tip);
  document.addEventListener("pointerover", e => { const m = e.target.closest?.("[data-tip]"); tip.hidden = !m; if (m) tip.textContent = m.dataset.tip; });
  document.addEventListener("pointermove", e => { if (!tip.hidden) { const w = tip.offsetWidth; tip.style.transform = `translate(${clamp(e.clientX - w / 2, 8, innerWidth - w - 8)}px, ${e.clientY - tip.offsetHeight - 14}px)`; } });
}

if ($("#stage")) { tips(); main().catch(e => { console.error(e); $("#stage").classList.add("failed"); }); }
