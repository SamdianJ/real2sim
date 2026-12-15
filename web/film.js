"use strict";
(() => {
  const zh = document.documentElement.lang.startsWith("zh");
  const videos = [];
  for (const box of document.querySelectorAll(".film")) {
    const video = box.querySelector("video");
    const clock = JSON.parse(box.querySelector(".source-clock").textContent);
    const fps = +box.dataset.fps;
    const buttons = [...box.querySelectorAll(".segments button")];
    const render = time => {
      const n = Math.min(clock.length-1, Math.max(0, Math.floor(time*fps+0.0001)));
      const sim = clock[n];
      const active = [];
      for (const el of buttons) {
        const hit = sim >= +el.dataset.a &&
          (sim < +el.dataset.b || (el.dataset.end==="1" && sim===+el.dataset.b));
        el.setAttribute("aria-pressed", String(hit));
        if (hit) active.push(el.lastElementChild.textContent);
      }
      box.querySelector(".pt").textContent = time.toFixed(3);
      box.querySelector(".st").textContent = sim.toFixed(3);
      box.querySelector(".frame").textContent = n;
      box.querySelector(".active-phases").textContent =
        active.join(" · ") || (zh ? "阶段间隔" : "Between stages");
    };
    let pending = null;
    const load = () => {
      if (box.dataset.loaded) return;
      box.dataset.loaded = "yes";
      // Native file:// captions may be blocked by browser origin rules.
      // The bilingual stage display below the video works in both modes.
      if (location.protocol !== "file:") {
        for (const track of video.querySelectorAll("track")) track.src = track.dataset.src;
      }
      video.preload = "metadata";
      video.load();
    };
    for (const btn of buttons) {
      btn.onclick = () => {
        load();
        const target = (+btn.dataset.frame + 0.05)/fps;
        if (video.readyState >= 1) video.currentTime = target;
        else pending = target;
        render(target);
        const promise = video.play();
        if (promise) promise.catch(() => render(video.currentTime));
      };
    }
    video.addEventListener("loadedmetadata", () => {
      if (pending !== null) { video.currentTime = pending; pending = null; }
      render(video.currentTime);
    });
    for (const event of ["timeupdate", "seeked", "pause", "ended"]) {
      video.addEventListener(event, () => render(video.currentTime));
    }
    if (video.requestVideoFrameCallback) {
      const onFrame = (_, info) => {
        if (!video.paused) render(info.mediaTime);
        video.requestVideoFrameCallback(onFrame);
      };
      video.requestVideoFrameCallback(onFrame);
    }
    videos.push({video, panel:box.closest(".panel"), load});
    render(0);
  }
  function sync() {
    for (const {video, panel, load} of videos) {
      if (panel.hidden) video.pause();
      else load();
    }
  }
  window.addEventListener("hashchange", sync);
  sync();
})();
