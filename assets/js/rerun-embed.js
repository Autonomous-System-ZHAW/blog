// Rerun viewer in a post (layouts/_shortcodes/rerun.html). Loads by itself when it comes near the screen;
// until then, and while loading, the poster is shown. If loading fails, the button retries.
// The viewer comes from static/lib/rerun/ on this site; usage data ("analytics") is switched off.
// The top bar and side panels are hidden, the time panel stays as a thin play bar.
//
// Video: Rerun's web player showed a loading state for almost every new frame (it flickered), so the
// camera plays in a plain <video> laid over Rerun's empty "Camera" view. Rerun stays the clock: its state
// (playing or paused, current time) is read every 150 ms and the video follows (speed and drift).
(() => {
  const panels = [["top", "hidden"], ["blueprint", "hidden"], ["selection", "hidden"], ["time", "collapsed"]];

  function syncVideo(viewer, video, frames) {
    const ft = frames.frame_t, fps = frames.fps;
    const videoT = t => { // data time (s) -> video time (s), frames are not perfectly evenly spaced
      let lo = 0, hi = ft.length - 1;
      if (t <= ft[0]) return 0;
      if (t >= ft[hi]) return hi / fps;
      while (hi - lo > 1) { const m = (lo + hi) >> 1; if (ft[m] <= t) lo = m; else hi = m; }
      return (lo + (t - ft[lo]) / (ft[hi] - ft[lo])) / fps;
    };
    // Rerun's state (play state, current time) every 150 ms; time updates in between for scrubbing
    let playing = false, hist = [], busy = false;
    const seek = (t, tol) => { const v = videoT(t); if (Math.abs(video.currentTime - v) > tol) video.currentTime = v; };
    const poll = async () => {
      if (busy) return; busy = true;
      try {
        const st = await viewer.getState();
        const rec = (st.recordings || []).find(r => r.storeId === st.activeStoreId) || (st.recordings || [])[0];
        if (!rec || !rec.currentTime || rec.currentTime.timeline !== "time") return;
        const t = Number(rec.currentTime.time) / 1e9, now = performance.now();
        if (rec.playState === "playing") {
          // playback speed from the last second (Rerun's speed setting, or a slow browser)
          hist.push([now, t]); while (hist.length > 2 && now - hist[0][0] > 1000) hist.shift();
          const [w0, t0] = hist[0], r = now - w0 > 300 && t > t0 ? (t - t0) / ((now - w0) / 1000) : 1;
          video.playbackRate = Math.abs(r - 1) < 0.1 ? 1 : Math.min(4, Math.max(0.25, r));
          if (!playing) { playing = true; video.play().catch(() => {}); }
          seek(t, 0.3);
        } else {
          hist = [];
          if (playing) { playing = false; video.pause(); }
          seek(t, 0.04);
        }
      } catch (e) { /* viewer busy or stopped: try again next time */ } finally { busy = false; }
    };
    setInterval(poll, 150);
    viewer.on("time_update", e => { if (!playing) seek(e.time / 1e9, 0.04); });
  }

  for (const fig of document.querySelectorAll("figure.rerun[data-rrd]")) {
    const box = fig.querySelector(".rerun-box"), status = fig.querySelector(".rerun-load");
    const canvas = fig.querySelector(".rerun-canvas"), full = fig.querySelector(".rerun-fullscreen");
    const video = fig.querySelector(".rerun-video");
    let busy = false;
    const load = async () => {
      if (busy) return; busy = true;
      status.disabled = true; status.textContent = "Loading viewer…";
      try {
        const frames = video ? fetch(fig.dataset.frames).then(r => r.json()) : null;
        const { WebViewer } = await import(new URL(fig.dataset.lib, location.href).href);
        const viewer = new WebViewer();
        await viewer.start(new URL(fig.dataset.rrd, location.href).href, canvas,
          { analytics: "off", hideWelcomeScreen: true, theme: "dark", width: "100%", height: "100%" });
        for (const [p, s] of panels) viewer.overridePanelState(p, s);
        if (video) { syncVideo(viewer, video, await frames); video.hidden = false; }
        box.classList.add("ready"); full.hidden = false;
      } catch (e) {
        console.error(e); busy = false;
        status.disabled = false; status.textContent = "The viewer could not be loaded. Try again";
      }
    };
    status.addEventListener("click", load);
    new IntersectionObserver((es, ob) => { if (es[0].isIntersecting) { ob.disconnect(); load(); } }, { rootMargin: "300px" }).observe(fig);
    full.addEventListener("click", () => (document.fullscreenElement ? document.exitFullscreen() : box.requestFullscreen()));
  }
})();
