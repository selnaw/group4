# C 最终演示与接口验收

冻结基线：`1831537 feat(viewer): 加入零件定位实验和画布录制，合并动画绘制请求`。

## 一键离线启动

双击项目根目录的 `StartFinalDemo.cmd`。脚本会：

1. 检查本地 `vendor/` 运行时文件；
2. 在 `127.0.0.1` 上寻找 8000 到 8010 的可用端口；
3. 启动本地 HTTP 服务并打开浏览器；
4. 演示结束后按 Enter 停止服务。

查看器和批量 ZIP 导出所需依赖已放在 `vendor/`，不依赖 jsDelivr。

## 公开接口

### `window.exportExperiment(options, onFrame?)`

批量导出当前查看器中的内置模型。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `models` | `string[]` | 可用值：`desk_complex`、`appliance_complex`、`mechanical_complex` |
| `views` | `string[]` | `front`、`side`、`top` |
| `modes` | `string[]` | `outline`、`uniform`、`emphasis`、`compare` |
| `lowAngle` | `number` | 折痕低阈值，单位度 |
| `highAngle` | `number` | 折痕高阈值，单位度 |
| `onFrame` | `async (frame) => void` | 可选逐图回调，接收 PNG 和测量数据 |

省略数组表示使用该维度的全部值。未传角度时使用左栏当前手动阈值。
函数结束或失败后会恢复原模型、选中件、位移、模式、参数和相机。

示例：

```js
await window.exportExperiment({
  models: ["mechanical_complex"],
  views: ["front", "side"],
  modes: ["uniform", "emphasis"],
  lowAngle: 20,
  highAngle: 55
});
```

当前真正公开的页面级接口只有 `window.exportExperiment`。README 中的
`createViewer` 是后续模块拆分草案，最终报告和答辩不得表述为已发布 API。

### 数据契约

`RenderParams` 和 `Metrics` 字段以 README 7.2、7.3 为准。批量导出的
`imageId`、`params.csv` 文件名和指标主键使用同一字符串，联接键为：

```text
模型_视角_模式_选中件
```

## 最终演示流程

1. 打开书桌，选中 `Drawer_Front`，展示选中件、相邻件和其余件的三级层次。
2. 切换纯轮廓、统一、强调和并排，说明两个极端为什么都不适合装配讲解。
3. 在齿轮箱中选中 `Gear_Large`，旋转到侧板后展示无穿透线，再拉出零件。
4. 对书桌执行拆解演示，说明爆炸图不是预制动画。
5. 上传 `test_images/3view/` 的三张图，说明 visual hull 的体素求交与共面合并。
6. 打开批量导出区，说明固定参数、36 图、参数表和离线 ZIP。
7. 打开零件定位实验，说明匿名编号、9 道随机题和遮罩判分，不现场收集真实数据。
8. 用指标归档收尾：边留存率与目标外线条加权不透明度是渲染证据，真人点击结果
   另行由实验统计回答。

## 验收记录

| 检查项 | 证据 |
| --- | --- |
| 三模型加载与零件数 | `tools/check_viewer.py`，20 / 7 / 9 |
| 四模式、多选、聚焦 | `tools/check_viewer.py` |
| 录制状态与资源回收 | `tools/check_viewer.py`，模拟 MediaRecorder |
| 三视图重建 | `tools/check_viewer.py`，6 个零件 |
| 批量归档完整性 | `tools/test_metrics.py`，36 参数、45 指标、18 遮罩 |
| 实验页与离线统计 | `tools/test_study.py`，3 人流程、27 题 |
| 性能下限 | 浏览器回归全部运动场景高于 30 FPS |

## 已知边界

- 画布录制目前只验证模拟流程，最终成片仍需使用浏览器实拍一次。
- 视觉外壳不能重建凹陷，已知局限应写入讨论章。
- 任务表 T13 的图例与快捷键已作为范围削减移除；页面保留参数面板和画布操作提示。
- 主程序仍为单文件，模块拆分不纳入本次最终交付，避免冻结前引入回归。
