"""仅在临时目录验证实验页、遮罩坐标与导出流程，测试记录不进入实验归档。"""
import tempfile
import unittest
from pathlib import Path

from analyze_study import analyze, read, sign_test, validate, FIGURES
from run_experiment import sync_playwright, ROOT


class StudyTest(unittest.TestCase):
    def test_sign(self):
        self.assertEqual(sign_test([0, 0]), (0, 1))
        self.assertEqual(sign_test([1] * 12), (12, 2 / 4096))
        self.assertEqual(sign_test([-1, 1, 0]), (2, 1))

    def test_study(self):
        params = {r["imageId"]: r for r in read(FIGURES / "params.csv")}
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            folder = Path(tmp)
            browser = pw.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 1200, "height": 800})
            page.set_default_timeout(7000)
            page.route("http://127.0.0.1/**", lambda r: r.fulfill(path=ROOT / r.request.url.split("/", 3)[3]))
            for number in (1, 2, 3):
                page.goto("http://127.0.0.1/experiments/study.html")
                page.fill("#code", str(number))
                page.click("#start")
                if number == 1:
                    page.click("#next")
                    page.wait_for_selector("#picture")
                    page.set_viewport_size({"width": 1000, "height": 740})
                    page.wait_for_selector("#pause")
                for i in range(9):
                    page.click("#next")
                    page.wait_for_selector("#picture")
                    # 偶数题点目标内，奇数题点图像左上角背景。选离遮罩边沿至少 4 px 的点。
                    xy = page.evaluate("""async hit => {
                      const img = document.getElementById("picture");
                      const rect = img.getBoundingClientRect();
                      if (!hit) return [rect.left + 2, rect.top + 2];
                      const mask = new Image();
                      mask.src = img.src.replace("figures/","figures/masks/")
                        .replace(/_(uniform|outline|emphasis)_/,"_full_");
                      await mask.decode();
                      const c = document.createElement("canvas");
                      c.width=1600; c.height=1000;
                      const ctx = c.getContext("2d");
                      ctx.drawImage(mask,0,0);
                      const data=ctx.getImageData(0,0,1600,1000).data;
                      for(let y=6;y<994;y+=3)for(let x=6;x<1594;x+=3){
                        const i=y*1600+x;
                        if ([0,-4,4,-6400,6400].every(d=>data[4*(i+d)]))
                          return [rect.left+x*rect.width/1600, rect.top+y*rect.height/1000];
                      }
                    }""", i % 2 == 0)
                    page.mouse.click(*xy)
                with page.expect_download() as dl:
                    page.click("#download")
                dest = folder / dl.value.suggested_filename
                dl.value.save_as(dest)
                data = read(dest)
                self.assertEqual(validate(data, params), f"P{number:03}")
                self.assertEqual([int(r["clickAccuracy"]) for r in data], [1, 0] * 4 + [1])
                data[0]["clickAccuracy"] = "0"
                with self.assertRaises(ValueError):
                    validate(data, params)
            browser.close()
            analyze(folder, folder / "results")
            self.assertEqual(len(read(folder / "results/trials.csv")), 27)
            self.assertEqual(len(read(folder / "results/paired.csv")), 6)


if __name__ == "__main__":
    unittest.main()
