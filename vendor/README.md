# 本地运行时依赖

本目录让最终演示无需访问 CDN。版本与 `docs/credits.md`、`cartoon_line_viewer.html` 保持一致。

| 依赖 | 版本 | 本地入口 | 许可证 |
| --- | --- | --- | --- |
| Three.js | 0.160.0 | `three/three.module.js` | MIT，见 `three/LICENSE` |
| Three.js addons | 0.160.0 | `three/addons/` | MIT，见 `three/LICENSE` |
| JSZip | 3.10.1 | `jszip/jszip.js` | MIT 或 GPLv3，见 `jszip/LICENSE.markdown` |

只保留了查看器实际使用到的 addons：OrbitControls、OBJLoader、GLTFLoader、
LineSegments2、LineSegmentsGeometry、LineMaterial 和 BufferGeometryUtils。

文件直接来自 jsDelivr 上对应 npm 包的固定版本。页面通过 import map 加载本地
Three.js；批量导出通过相对路径加载本地 JSZip。启动后即使断网，查看交互和 ZIP
导出仍应工作。
