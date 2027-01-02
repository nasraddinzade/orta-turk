#!/usr/bin/env python3
"""Собирает texts/teleprompter.html из текста texts/01-instagram.md (или другого файла)."""
import html, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "texts/01-instagram.md"
body = src.read_text(encoding="utf-8").split("## Перевод")[0]
blocks = [b.strip() for b in body.split("\n\n")]
blocks = [b for b in blocks if b and not b.startswith("#") and not b.startswith("Устный текст")]

PAGE = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Суфлёр Orta Türk</title>
<meta name="claude:search" content="Суфлёр для чтения на камеру. Крупный текст на общем тюркском языке Orta Türk сам едет вверх, скорость и размер меняются, можно останавливаться после каждого абзаца. Телепромптер на чёрном фоне.">
<style>
:root{--size:44px;--width:720px}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;overflow:hidden;background:#000;color:#fff;font-family:system-ui,"Segoe UI",Roboto,Arial,sans-serif}
#stage{position:fixed;inset:0 0 118px 0;overflow:hidden;cursor:pointer}
#text{width:min(var(--width),94vw);margin:0 auto;padding-top:24px;will-change:transform}
#text p{font-size:var(--size);line-height:1.4;text-align:center;padding-bottom:.9em;opacity:.35}
#text p.on{opacity:1}
#mark{position:fixed;left:8px;top:calc(24px + var(--size)*.35);width:0;height:0;border:12px solid transparent;border-left-color:#ffb300}
#count{position:fixed;inset:0 0 118px 0;display:none;align-items:center;justify-content:center;font-size:160px;color:#ffb300;pointer-events:none}
#bar{position:fixed;left:0;right:0;bottom:0;height:118px;background:#151515;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;font-size:14px}
.row{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:8px}
button{background:#2b2b2b;color:#fff;border:0;border-radius:8px;padding:9px 13px;font:inherit;cursor:pointer}
button.main{background:#ffb300;color:#000;font-weight:700;min-width:96px}
label{display:flex;align-items:center;gap:6px;color:#ccc}
#hint{color:#888;font-size:12px;text-align:center;padding:0 8px}
@media(max-width:700px){#hint{display:none}}
</style>
</head>
<body>
<div id="stage"><div id="text"></div></div>
<div id="mark"></div>
<div id="count"></div>
<div id="bar">
  <div class="row">
    <button id="play" class="main">Старт</button>
    <button id="restart">Сначала</button>
    <button id="slower">Медленнее</button>
    <span id="dur"></span>
    <button id="faster">Быстрее</button>
    <button id="smaller">A−</button>
    <button id="bigger">A+</button>
    <label><input type="checkbox" id="stop"> стоп после абзаца</label>
  </div>
  <div id="hint">Пробел старт и пауза. Стрелки влево и вправо меняют абзац, вверх и вниз скорость. R в начало, F на весь экран. Колёсиком можно подвинуть текст.</div>
</div>
<script>
const BLOCKS = __BLOCKS__;
const $ = id => document.getElementById(id);
const text = $("text");
BLOCKS.forEach(b => { const p = document.createElement("p"); p.textContent = b; text.appendChild(p); });
const ps = [...text.children];
let store = {};
try { store = JSON.parse(localStorage.getItem("prompter")) || {}; } catch (e) {}
let size = store.size || 44, seconds = store.seconds || 70;
$("stop").checked = !!store.stop;
let pos = 0, playing = false, timer = null, last = 0;

const tops = () => ps.map(p => p.offsetTop - ps[0].offsetTop);
const end = () => tops()[ps.length - 1];
const current = () => { const t = tops(); let i = 0; t.forEach((y, k) => { if (y <= pos + size * .5) i = k; }); return i; };
function save() { try { localStorage.setItem("prompter", JSON.stringify({size, seconds, stop: $("stop").checked})); } catch (e) {} }
function draw() {
  text.style.transform = "translateY(" + -pos + "px)";
  const c = current();
  ps.forEach((p, i) => p.classList.toggle("on", i === c));
  $("dur").textContent = "весь текст за " + seconds + " с";
  $("play").textContent = playing || timer ? "Пауза" : "Старт";
}
function pause() { playing = false; clearInterval(timer); timer = null; $("count").style.display = "none"; draw(); }
function start() {
  if (pos >= end()) pos = 0;
  let n = 3;
  const c = $("count");
  c.textContent = n; c.style.display = "flex";
  timer = setInterval(() => {
    n--;
    if (n > 0) { c.textContent = n; return; }
    clearInterval(timer); timer = null; c.style.display = "none";
    playing = true; last = performance.now(); requestAnimationFrame(step); draw();
  }, 800);
  draw();
}
const toggle = () => (playing || timer) ? pause() : start();
function step(now) {
  if (!playing) return;
  const dt = Math.max(0, Math.min((now - last) / 1000, .1)); last = now;
  const total = end() + ps[ps.length - 1].offsetHeight;
  let next = pos + total / seconds * dt;
  const t = tops();
  if ($("stop").checked) {
    const b = t.find(y => y > pos + .001);
    if (b !== undefined && next >= b) { pos = b; pause(); return; }
  }
  if (next >= end()) { pos = end(); pause(); return; }
  pos = next; draw(); requestAnimationFrame(step);
}
function jump(d) {
  pause();
  const t = tops(); let i = current();
  if (d < 0 && pos > t[i] + 2) d = 0;
  pos = t[Math.max(0, Math.min(ps.length - 1, i + d))]; draw();
}
function resize(d) {
  const i = current();
  size = Math.max(24, Math.min(96, size + d));
  document.documentElement.style.setProperty("--size", size + "px");
  document.documentElement.style.setProperty("--width", size * 16 + "px");
  pos = tops()[i]; save(); draw();
}
function speed(d) { seconds = Math.max(30, Math.min(180, seconds + d)); save(); draw(); }
$("play").onclick = toggle;
$("stage").onclick = toggle;
$("restart").onclick = () => { pause(); pos = 0; draw(); };
$("slower").onclick = () => speed(5);
$("faster").onclick = () => speed(-5);
$("smaller").onclick = () => resize(-4);
$("bigger").onclick = () => resize(4);
$("stop").onchange = save;
document.querySelectorAll("button,input").forEach(e => e.addEventListener("mouseup", () => e.blur()));
addEventListener("keydown", e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const k = {Space: toggle, ArrowLeft: () => jump(-1), ArrowRight: () => jump(1), ArrowUp: () => speed(-5), ArrowDown: () => speed(5),
    PageUp: () => jump(-1), PageDown: () => jump(1), KeyR: () => $("restart").onclick(),
    KeyF: () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.()}[e.code];
  if (k) { e.preventDefault(); k(); }
});
addEventListener("wheel", e => { pause(); pos = Math.max(0, Math.min(end(), pos + e.deltaY * .5)); draw(); }, {passive: true});
addEventListener("resize", draw);
resize(0);
pos = 0; draw();
</script>
</body>
</html>
"""
out = ROOT / "texts/teleprompter.html"
out.write_text(PAGE.replace("__BLOCKS__", json.dumps(blocks, ensure_ascii=False).replace("</", "<\\/")), encoding="utf-8")
print(len(blocks), "абзацев ->", out)
