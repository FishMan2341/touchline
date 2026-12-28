// The one thing to play with: an ad that slides round the field, and its airtime. The times are worked out by the Python price tool.
(() => {
const $ = i => document.getElementById(i), D = JSON.parse($("data").textContent), field = $("field"), ad = $("ad");
document.documentElement.classList.add("js");
// Where the ad can go: up behind the left goal, along the far side, down behind the right goal.
const spots = [];
for (let y = 30; y >= -30; y--) spots.push([-58.5, y, -90, "Behind the left goal"]);
for (let x = -49; x <= 49; x++) spots.push([x, -40, 0, "Along the far side"]);
for (let y = -30; y <= 30; y++) spots.push([58.5, y, 90, "Behind the right goal"]);
let at = 0;
function put(i) {
  at = Math.max(0, Math.min(spots.length - 1, i));
  const [x, y, turn, where] = spots[at];
  ad.setAttribute("transform", `translate(${x} ${y}) rotate(${turn})`);
  $("time").textContent = D.time[at];
  ad.setAttribute("aria-valuenow", at);
  ad.setAttribute("aria-valuetext", `${where}${turn ? y < 0 ? ", far half" : y > 0 ? ", near half" : ", in the middle" : ""}: ${D.time[at]}`);
}
const nearest = e => {
  const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(field.getScreenCTM().inverse());
  let best = 0, gap = Infinity;
  spots.forEach(([x, y], i) => { const d = (x - p.x) ** 2 + (y - p.y) ** 2; if (d < gap) { gap = d; best = i; } });
  return best;
};
ad.addEventListener("pointerdown", e => { ad.setPointerCapture(e.pointerId); ad.classList.add("held"); });
ad.addEventListener("pointermove", e => { if (ad.hasPointerCapture(e.pointerId)) put(nearest(e)); });
ad.addEventListener("lostpointercapture", () => ad.classList.remove("held"));
field.addEventListener("click", e => { if (!ad.contains(e.target)) put(nearest(e)); });
ad.addEventListener("keydown", e => {
  const turn = spots[at][2], up = turn < 0 ? 1 : turn > 0 ? -1 : 0;
  const step = { ArrowRight: 1, ArrowLeft: -1, ArrowUp: up, ArrowDown: -up, PageUp: 10, PageDown: -10, Home: -spots.length, End: spots.length }[e.key];
  if (step === undefined) return;
  e.preventDefault(); put(at + step);
});
ad.setAttribute("aria-valuemax", spots.length - 1);
put(D.at);
})();
