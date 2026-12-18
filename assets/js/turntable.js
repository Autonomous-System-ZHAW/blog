// 360° turntable from pre-rendered frames (layouts/_shortcodes/turntable.html).
// Drag (mouse or touch) or use the arrow keys to turn; turns slowly by itself until touched.
(() => {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  for (const el of document.querySelectorAll(".turntable[data-frames]")) {
    const urls = JSON.parse(el.dataset.frames);
    const img = el.querySelector("img");
    const n = urls.length;
    const pxPerFrame = Math.max(4, el.clientWidth / n * 1.2);
    let i = 0, loaded = false, auto = !reduce, last = 0, drag = null;
    const cache = [];
    const show = k => { i = ((k % n) + n) % n; img.src = urls[i]; };
    const load = () => {
      if (loaded) return; loaded = true;
      let done = 0;
      urls.forEach((u, k) => { const im = new Image(); im.decoding = "async"; im.onload = im.onerror = () => {
        if (++done === n) { el.classList.add("ready"); if (auto) requestAnimationFrame(tick); } }; im.src = u; cache[k] = im; });
    };
    const tick = t => {
      if (!auto) return;
      if (t - last > 160) { show(i - 1); last = t; }
      requestAnimationFrame(tick);
    };
    const stop = () => { auto = false; el.classList.add("touched"); };
    new IntersectionObserver((es, ob) => { if (es[0].isIntersecting) { load(); ob.disconnect(); } }, { rootMargin: "200px" }).observe(el);
    el.addEventListener("pointerdown", e => { load(); stop(); drag = { x: e.clientX, i }; el.setPointerCapture(e.pointerId); el.classList.add("dragging"); });
    el.addEventListener("pointermove", e => { if (drag) show(drag.i + Math.round((e.clientX - drag.x) / pxPerFrame)); });
    const end = () => { drag = null; el.classList.remove("dragging"); };
    el.addEventListener("pointerup", end); el.addEventListener("pointercancel", end);
    el.addEventListener("keydown", e => {
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); load(); stop(); show(i + (e.key === "ArrowRight" ? 1 : -1)); }
    });
  }
})();
