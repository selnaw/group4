# 素材与代码来源清单

课程政策要求：允许使用开源代码与现成算法，但必须注明来源。本文件是本项目的统一记录，报告与答辩按此处引用。

## 一、三维模型

三个模型全部由本组用 Blender 的 bpy 脚本自行建模（原版 5.0.1，书桌修复用 5.1.2），未下载任何外部模型、贴图或扫描数据。

| 模型 | 文件 | 生成脚本 | 零件数 | 三角面 |
| --- | --- | --- | --- | --- |
| 书桌 | `models/desk_complex.glb` | `tools/build_desk.py` | 20 | 240 |
| 家电 | `models/appliance_complex.glb` | `tools/build_appliance.py` | 7 | 2132 |
| 齿轮箱 | `models/mechanical_complex.glb` | `tools/build_mechanical.py` | 9 | 324 |

因此模型部分没有第三方许可证问题。零件命名表见 `models/part_naming_table.csv`。

## 二、渲染代码

| 依赖 | 版本 | 许可证 | 用途 | 来源 |
| --- | --- | --- | --- | --- |
| Three.js | 0.160.0 | MIT | WebGL 渲染、场景管理、射线拾取 | https://github.com/mrdoob/three.js |
| OrbitControls | 随 Three.js examples | MIT | 旋转、缩放、平移 | https://threejs.org/examples/ |
| GLTFLoader | 随 Three.js examples | MIT | 读取 GLB | https://threejs.org/examples/ |
| OBJLoader | 随 Three.js examples | MIT | 读取备用 OBJ | https://threejs.org/examples/ |
| LineSegments2、LineMaterial | 随 Three.js examples | MIT | 绘制可调宽度的线段 | https://github.com/mrdoob/three.js/tree/r160/examples/jsm/lines |
| JSZip | 3.10.1 | MIT 或 GPLv3 | 浏览器内打包批量导出 ZIP | https://github.com/Stuk/jszip |

最终演示使用固定版本文件，保存在 `vendor/`。Three.js 通过 import map 加载，
JSZip 通过相对路径动态导入。许可证随依赖保存在 `vendor/three/LICENSE` 和
`vendor/jszip/LICENSE.markdown`，演示时不需要访问 CDN。

## 三、算法与论文依据

| 技术 | 出处 | 在本项目中的用途 |
| --- | --- | --- |
| 非真实感渲染与技术插图的可读性 | Gooch B., Gooch A., Shirley P., Cohen E. *A Non-Photorealistic Lighting Model for Automatic Technical Illustration.* SIGGRAPH 1998. | 立论依据，说明去除照片级光照、改用色阶着色有助于读形状 |
| 卡通着色 | Three.js 官方示例 `webgl_materials_toon` | 三档色阶的卡通材质 |
| 视点相关轮廓 | 本组实现 `core/edgeClassify.js` | 依据共享边两侧的面朝向变化提取轮廓 |
| 按二面角提取折痕边 | Three.js 文档 `EdgesGeometry` 的 thresholdAngle 参数 | 折痕边与边界边的区分 |

## 四、本项目自己的贡献

以下内容为原创，不来自任何外部代码：

- 按选中零件动态分配低阈值与高阈值两套边缘集合的规则
- 选中件不透明度 1.0、周围件约 0.32 的层次策略
- 双阈值边缘集合的预计算与缓存切换
- 对比图参数表结构、指标定义（边留存率、目标外线条像素加权和）与实验设计

## 五、工具

| 工具 | 版本 | 用途 | 许可证说明 |
| --- | --- | --- | --- |
| Blender | 5.0.1、5.1.2 | 建模、导出 GLB、渲染预览 | GPL，仅作为工具使用，不影响本项目产物的授权 |
| Python | 3.13 | 跑 bpy 脚本与统计脚本 | PSF |
| Playwright | 1.66.0 | 自动出图与浏览器验收 | Apache-2.0 |
| Git | 已装 | 版本管理 | GPL |

## 六、写作时怎么引用

正文第一次出现某技术时给编号，例如

> 卡通着色将光照量化为三档色阶 [2]，轮廓取自一侧朝向相机、另一侧背向相机的共享边。

参考文献列表按正文出现顺序排列，格式统一用作者加年份加会议或链接。答辩被问到「这部分是谁做的」时，指到本文件的对应章节。
