// 录制源仅为 WebGL 画布，不请求麦克风、摄像头或屏幕权限。
export function createRecorder(canvas, button, status, { canStart, onChange, save, render }) {
  let session = null;
  const available = !!(window.MediaRecorder && canvas.captureStream);
  const mime = available && ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"]
    .find(type => MediaRecorder.isTypeSupported(type));

  function sync() {
    button.disabled = !mime || (session ? session.stopping : !canStart());
    button.textContent = !session ? "开始录制画布" : session.stopping ? "正在保存…" : "停止并下载";
  }

  function finish(item, error) {
    if (item !== session) return;
    clearInterval(item.timer);
    for (const track of item.stream.getTracks()) track.stop();
    session = null;
    sync();
    onChange();
    if (error || !item.chunks.length) {
      status.textContent = error || "没有可保存的画面，请重新录制。";
      return;
    }
    try {
      save(new Blob(item.chunks, { type: "video/webm" }));
      status.textContent = "已生成 WebM，请检查浏览器下载。";
    } catch {
      status.textContent = "保存失败，请检查浏览器下载设置。";
    }
  }

  function stop() {
    const item = session;
    if (!item || item.stopping) return;
    item.stopping = true;
    sync();
    try {
      if (item.recorder.state !== "inactive") item.recorder.stop();
    } catch {
      finish(item, "停止录制失败，请重试。");
    }
  }

  button.addEventListener("click", () => {
    if (session) return stop();
    if (!canStart() || !mime) return;
    let stream;
    try {
      stream = canvas.captureStream(30);
      const recorder = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: 6000000 });
      const item = { stream, recorder, chunks: [], stopping: false };
      session = item;
      recorder.ondataavailable = e => { if (e.data.size) item.chunks.push(e.data); };
      recorder.onerror = () => finish(item, "录制中断，请检查浏览器支持。");
      recorder.onstop = () => finish(item);
      recorder.start(1000);
      const started = performance.now();
      status.textContent = "录制中 · 0 秒";
      item.timer = setInterval(() => {
        const seconds = Math.floor((performance.now() - started) / 1000);
        status.textContent = "录制中 · " + seconds + " 秒";
        if (seconds >= 300) stop();
      }, 500);
      sync();
      onChange();
      render();
    } catch {
      if (session) finish(session, "录制启动失败，请重试。");
      else {
        stream?.getTracks().forEach(t => t.stop());
        status.textContent = "无法录制，请检查浏览器支持。";
      }
    }
  });
  window.addEventListener("resize", stop);
  if (!mime) status.textContent = "此浏览器不支持 WebM 画布录制。";
  sync();
  return { sync, active: () => session !== null };
}
