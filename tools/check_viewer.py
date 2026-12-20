"""复测查看器。所有插桩仅添加在测试页面内，录制使用模拟数据。"""
from run_experiment import ROOT, serve, sync_playwright


def instrument(route):
    if route.request.url.endswith("/models/furniture.obj"):
        return route.fulfill(path=ROOT / "models/furniture.obj", content_type="text/plain")
    if not route.request.url.endswith("/cartoon_line_viewer.html"):
        return serve(route)
    source = (ROOT / "cartoon_line_viewer.html").read_text(encoding="utf8")
    hook = "function renderScene() {"
    assert source.count(hook) == 1
    body = source.replace(hook, "window.submits = 0;\n" + hook + "\n  window.submits++;")
    route.fulfill(body=body, content_type="text/html; charset=utf-8")


def benchmark(page, name, ms=3000):
    # 只计算发生过绘制的 rAF 区间。同一次刷新里多次提交不会抬高帧率。
    result = page.evaluate("""ms => new Promise(resolve => {
      let start, last, frameCount=0, count=0, before, intervals=[];
      function tick(t) {
        if(start === undefined) {start=last=t; before=window.submits;}
        if(before!==window.submits){
          frameCount++;
          intervals.push(t-last);
          count+=window.submits-before;
          last=t;
        }
        before=window.submits;
        if(t-start<ms) return requestAnimationFrame(tick);
        intervals.sort((a,b)=>a-b);
        resolve({fps:+(1000*frameCount/(t-start)).toFixed(1),
          p95:+(intervals[Math.ceil(intervals.length*.95)-1]||0).toFixed(1),
          submissions:count, frames:frameCount});
      }
      requestAnimationFrame(tick);
    })""", ms)
    print(name, result, flush=True)
    return result


def controls_and_recording(page):
    for mode in ("compare", "outline", "uniform", "emphasis"):
        page.select_option("#modeSel", mode)
        assert page.is_visible("#compareLabels") == (mode == "compare")
    page.click("#clearSelection")
    assert "已选 0" in page.inner_text("#selectionSummary")
    assert page.is_disabled("#focusBtn")
    page.get_by_text("Drawer_Front", exact=True).click()
    page.get_by_text("Drawer_Handle", exact=True).click(modifiers=["Control"])
    assert "已选 2" in page.inner_text("#selectionSummary")
    page.click("#focusBtn")
    page.wait_for_timeout(720)
    assert "全景" in page.inner_text("#focusBtn")
    page.click("#focusBtn")
    page.wait_for_timeout(720)
    assert "聚焦" in page.inner_text("#focusBtn")
    assert page.evaluate("!!(window.MediaRecorder && HTMLCanvasElement.prototype.captureStream)")
    # 只测试状态与回收路径，不调用真实的 captureStream 或录制 API。
    page.evaluate("""() => {
      document.querySelector("canvas").captureStream=()=>({getTracks:()=>[{stop:()=>window.closedTrack=true}]});
      window.MediaRecorder=class {
        start(){this.state="recording"}
        stop(){this.ondataavailable({data:new Blob(["test"])});this.onstop()}
      };
      HTMLAnchorElement.prototype.click=function(){window.fileName=this.download}
    }""")
    page.click("#record")
    assert page.is_disabled("#batchBtn")
    page.click("#record")
    assert page.evaluate("window.closedTrack && window.fileName.endsWith('.webm')")
    assert page.is_enabled("#batchBtn")
    page.evaluate("""() => {
      document.querySelector("canvas").captureStream=()=>{throw Error("mock failure")}
    }""")
    page.click("#record")
    assert page.is_enabled("#batchBtn") and "无法录制" in page.inner_text("#recordStatus")
    print("viewer controls and simulated recorder OK")


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--disable-background-timer-throttling"])
        page = browser.new_page(viewport={"width": 1900, "height": 1000}, device_scale_factor=1)
        errors = []
        external_requests = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: external_requests.append(req.url)
                if not req.url.startswith("http://127.0.0.1/") else None)
        page.set_default_timeout(6500)
        # 最终演示依赖必须来自本地 vendor，测试故意阻断所有 HTTPS 请求。
        page.route("https://**", lambda route: route.abort())
        page.route("http://127.0.0.1/**", instrument)
        page.goto("http://127.0.0.1/cartoon_line_viewer.html")
        page.wait_for_selector("#partList button", timeout=60000)
        print(browser.version, page.evaluate("""() => {
          const c=document.querySelector("canvas"), g=c.getContext("webgl2");
          const dbg=g.getExtension("WEBGL_debug_renderer_info");
          return [c.width,c.height,dbg&&g.getParameter(dbg.UNMASKED_RENDERER_WEBGL)];
        }"""))
        controls_and_recording(page)
        assert page.evaluate("""async () => {
          const { default: JSZip } = await import("./vendor/jszip/jszip.js");
          const zip = new JSZip();
          zip.file("offline.txt", "ok");
          const bytes = await zip.generateAsync({ type: "uint8array" });
          return bytes.byteLength > 0;
        }""")
        assert not external_requests, external_requests
        page.wait_for_timeout(500)
        idle = benchmark(page, "idle", 2000)
        assert idle["submissions"] == 0
        page.click("#spinBtn")
        page.wait_for_timeout(1000)
        results = [benchmark(page, "desk / emphasis")]
        page.select_option("#modeSel", "compare")
        page.wait_for_timeout(500)
        results.append(benchmark(page, "desk / compare"))
        page.click("#explodeBtn")
        results.append(benchmark(page, "desk / exploding + compare", 2000))
        results.append(benchmark(page, "desk / exploded + compare"))
        page.click("#spinBtn")
        page.click("#explodeBtn")
        page.wait_for_timeout(1250)
        for model, count in [("appliance_complex.glb", 7), ("mechanical_complex.glb", 9),
                             ("furniture.obj", 8), ("desk_complex.glb", 20)]:
            page.select_option("#modelSel", model)
            page.wait_for_function("n => document.querySelectorAll('#partList button').length === n", arg=count)
        for view in ("Front", "Side", "Top"):
            with page.expect_file_chooser() as chooser:
                page.click("#vw" + view)
            chooser.value.set_files(ROOT / "test_images/3view" / (view.lower() + ".png"))
        page.wait_for_function("document.querySelectorAll('#partList button').length === 6")
        page.click("#spinBtn")
        page.wait_for_timeout(600)
        results.append(benchmark(page, "generated / compare"))
        page.click("#spinBtn")
        assert not errors and not page.evaluate("document.body.dataset.renderErr"), errors
        browser.close()
        if any(item["fps"] < 30 for item in results):
            raise AssertionError("有场景低于 30 FPS，请检查输出和渲染设备")


if __name__ == "__main__":
    run()
