# 任务 A 验收记录（资产与建模）

记录时间 2026-12-05
记录人 王语瑄（A 负责人）
环境 Windows 11 本地，Blender 5.0.1，Python 3.13.18，Edge 内核内置浏览器

## 一、验收方式

1. 在项目根目录起本地服务器，`python -m http.server 8000`
2. 浏览器打开 `http://localhost:8000/cartoon_line_viewer.html`
3. 依次切换三个 GLB，读取页面右下角统计，逐个点选零件，切换渲染模式
4. 用画布像素直出（`canvas.toDataURL`）保存 PNG，存入 `docs/viewer_shots/`

注意不能双击 HTML 直接打开，`file://` 会被 CORS 拦掉，模型加载一定失败。

## 二、三个模型的加载结果

| 模型 | 文件 | 零件数 | 三角面 | 低阈值边段（25°） | 高阈值边段（76°） | 结论 |
| --- | --- | --- | --- | --- | --- | --- |
| 书桌 | desk_complex.glb | 20 | 240 | 240 | 240 | 通过 |
| 家电 | appliance_complex.glb | 7 | 2132 | 236 | 0 | 通过，但有阈值问题 |
| 齿轮箱 | mechanical_complex.glb | 9 | 324 | 210 | 200 | 通过 |

零件名与 `models/part_naming_table.csv` 完全一致，网页零件列表逐个可点，没有出现 `.001` 重名。

## 三、交互验证

| 验证项 | 操作 | 结果 |
| --- | --- | --- |
| 模型切换 | 下拉依次选三项 | 通过，相机自动重新取景 |
| 列表点选 | 点 Knob_01、Gear_Large、Drawer_Front | 通过，选中件保持原色，其余去色并降透明度 |
| 画布拾取 | 在书桌书架盒子上点一下 | 通过，选中 Shelf_Board |
| 模式切换 | 纯轮廓 / 强调选中零件 | 通过，两种模式均可出图 |
| 导出 PNG | 页面导出按钮同款取图 | 通过，输出 1300×1000 以上，`preserveDrawingBuffer` 生效 |

## 四、截图存档（docs/viewer_shots/）

| 文件 | 内容 |
| --- | --- |
| desk_emphasis_DeskTop.png | 书桌默认视图，选中桌面 |
| desk_emphasis_Drawer_Front.png | 书桌改选抽屉面板，上下文件去色 |
| desk_outline_Shelf_Board.png | 书桌纯轮廓模式 |
| appliance_emphasis_default.png | 家电默认视图，选中机身 |
| appliance_emphasis_Knob_01.png | 家电改选顶部旋钮 |
| mechanical_emphasis_Base_Plate.png | 齿轮箱默认视图，选中底板 |
| mechanical_emphasis_Gear_Large.png | 齿轮箱改选大齿轮 |

## 五、留给 D 的三个问题

1. 家电模型在 76° 高阈值下强边段为 0，圆角件基本不产生高阈值边，说明一个固定阈值套三个模型不成立，需要按模型分别标定阈值，这正好是 D 的实验变量。
2. 强调状态下非选中件的区分度偏弱，目前只有去色加 0.32 透明度，边界没有明显变少，建议把高阈值继续抬高或拉大透明度差。
3. 页面加载后会自动选中第一个零件（书桌 DeskTop、家电 Body、齿轮箱 Base_Plate），这与 README 6.3 写的默认不选中不一致，要么改代码，要么改文档口径。

## 六、复跑命令

改模型后重新生成 GLB。

```
& "D:\blender\blender.exe" --background --python "tools\build_desk.py"
& "D:\blender\blender.exe" --background --python "tools\build_appliance.py"
& "D:\blender\blender.exe" --background --python "tools\build_mechanical.py"
```

核对零件名与面数。

```
python tools\dump_parts.py
```

重新起服务验收。

```
python -m http.server 8000
```

端口被占用就换 8010。
