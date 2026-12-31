const form = $("#form"), canvas = $("#map"), pen = canvas.getContext("2d");
const place = { lat: 45.764, lon: 4.8357 }; // Lyon
const EDGES = { south: 41.3, north: 51.2, west: -5.2, east: 9.6 }, STRETCH = Math.cos(46.5 * Math.PI / 180);
let points = [], view, turn = 0;

function color(price) { // dark blue -> brick -> light sand, on a log scale from 900 to 9,000 euro per m2
  const stops = [[51, 80, 124], [192, 106, 84], [255, 217, 160]];
  const x = Math.min(1.999, Math.max(0, Math.log(price / 900) / Math.log(10) * 2)), i = Math.floor(x), f = x - i;
  return `rgb(${stops[i].map((v, k) => Math.round(v + (stops[i + 1][k] - v) * f))})`;
}

function paint() {
  const sharp = Math.min(2, devicePixelRatio || 1), w = canvas.clientWidth, h = canvas.clientHeight;
  canvas.width = w * sharp; canvas.height = h * sharp; pen.setTransform(sharp, 0, 0, sharp, 0, 0);
  const wide = (EDGES.east - EDGES.west) * STRETCH, tall = EDGES.north - EDGES.south, scale = Math.min(w / wide, (h - 16) / tall) * .97;
  view = { scale, x: (w - wide * scale) / 2, y: (h - tall * scale) / 2 };
  const size = Math.max(1.5, scale * .043);
  for (const [lat, lon, price] of points) { const [x, y] = toScreen(lat, lon); pen.fillStyle = color(price); pen.fillRect(x - size / 2, y - size / 2, size, size); }
  const [x, y] = toScreen(place.lat, place.lon);
  pen.beginPath(); pen.moveTo(x, y); pen.bezierCurveTo(x - 4, y - 9, x - 11, y - 14, x - 11, y - 22);
  pen.arc(x, y - 22, 11, Math.PI, 0); pen.bezierCurveTo(x + 11, y - 14, x + 4, y - 9, x, y);
  pen.fillStyle = "#fff"; pen.strokeStyle = "#14233b"; pen.lineWidth = 2; pen.fill(); pen.stroke();
  pen.beginPath(); pen.arc(x, y - 22, 4.5, 0, 7); pen.fillStyle = "#c2461f"; pen.fill();
}
const toScreen = (lat, lon) => [view.x + (lon - EDGES.west) * STRETCH * view.scale, view.y + (EDGES.north - lat) * view.scale];

function move(lat, lon) { place.lat = lat; place.lon = lon; paint(); update(); }

canvas.onclick = e => move(EDGES.north - (e.offsetY - view.y) / view.scale, EDGES.west + (e.offsetX - view.x) / view.scale / STRETCH);
canvas.onkeydown = e => {
  const step = { ArrowUp: [.1, 0], ArrowDown: [-.1, 0], ArrowLeft: [0, -.14], ArrowRight: [0, .14] }[e.key];
  if (step) { e.preventDefault(); move(place.lat + step[0], place.lon + step[1]); }
};

async function update() {
  const f = form.elements, mine = ++turn, house = f.kind.value === "1";
  $("#land").hidden = !house;
  const [area, rooms, land] = $$("output", form);
  area.textContent = `${f.area.value} ${t("m2")}`; rooms.textContent = f.rooms.value; land.textContent = `${num(+f.land.value)} ${t("m2")}`;
  const home = { ...place, is_house: house, area: +f.area.value, rooms: +f.rooms.value, land: house ? +f.land.value : 0 };
  try {
    const r = await api("api/predict", home);
    if (mine !== turn) return;
    const euro = v => "€" + num(Math.round(v / 1000) * 1000);
    $("#price").className = ""; $("#price").textContent = euro(r.price);
    $("#where").textContent = `${r.town.replace(/\d\w+/, s => s.toLowerCase())} (${r.department})`;
    $("#range").textContent = t("range", { low: euro(r.low), high: euro(r.high) });
    $("#similar").innerHTML = r.similar.length ? `<tr><th>${t("km")}</th><th>${t("area")}</th><th>${t("rooms")}</th><th>€</th></tr>` + r.similar.map(s =>
      `<tr><td>${num(s.km, 1)}</td><td>${s.area} ${t("m2")}</td><td>${s.rooms}</td><td>${num(s.price)}</td></tr>`).join("") : `<tr><td>${t("nothing")}</td></tr>`;
  } catch (error) {
    if (mine !== turn) return;
    $("#price").className = "word"; $("#price").textContent = t(["no_sales_here", "too_many_rooms"].includes(error.message) ? error.message : "no_sales_here");
    $("#where").textContent = $("#range").textContent = ""; $("#similar").innerHTML = "";
  }
}

$("#town").oninput = async e => {
  const found = await api("api/towns?q=" + encodeURIComponent(e.target.value));
  $("#found").innerHTML = found.map(([name, dep, lat, lon]) => `<li><button type="button" data-lat="${lat}" data-lon="${lon}">${name} <small>${dep}</small></button></li>`).join("");
};
$("#found").onclick = e => {
  const button = e.target.closest("button"); if (!button) return;
  $("#found").innerHTML = ""; $("#town").value = ""; $("#town").blur();
  move(+button.dataset.lat, +button.dataset.lon);
};
form.onsubmit = e => { e.preventDefault(); $("#found button")?.click(); };
form.oninput = e => { if (e.target.id !== "town") update(); };
addEventListener("resize", paint);
start(async () => { $("#town").placeholder = t("town"); paint(); update(); if (!points.length) { points = await api("api/map"); paint(); } });
