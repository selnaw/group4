本目录存放批量导出的 36 张对比图（F11 批量导出）

生成方式
  查看器左侧面板 → 批量导出 → 导出 36 张对比图（zip）
  每张 1600 × 1000，pixelRatio 固定为 1，与界面缩放无关

文件命名
  模型_视角_模式_选中件.png
  例：desk_complex_front_outline_Drawer_Front.png

36 张的组成（3 模型 × 3 视角 × 4 模式）
  模型：desk_complex（书桌 20 零件）、appliance_complex（家电 7 零件）、mechanical_complex（齿轮箱 9 零件）
  视角：front 正面、side 侧面、top 斜俯视
  模式：outline 仅外轮廓、uniform 统一彩色分件、emphasis 强调选中件、compare 并排对照

每张图选中的零件（按视角取该视角看得见的件）
  desk        front = Drawer_Front   side = Leg_FR      top = DeskTop
  appliance   front = Button_01      side = Handle_Bar  top = Lid_01
  mechanical  front = Gear_Large     side = End_Cap     top = Shaft_Main

compare 模式的两栏含义
  左栏：统一阈值，所有零件用同样的特征边缘，彩色保留
  右栏：选中零件用低阈值强调、保留原色，其余零件高阈值加降低透明度
  两栏共用同一台相机与同一取景，只切换阈值与材质，便于横向对比

配套参数表
  同 zip 内的 params.csv 记录了每张图的相机位置、目标点、两档阈值、线不透明度与画幅尺寸
  字段与 README 7.2 的 RenderParams 一致，imageId 与 7.3 的 Metrics.imageId 同一口径，可直接用于复算

完整重跑（在项目根目录）
  首次安装依赖 python -m pip install -r tools/requirements-experiment.txt
  全部重跑 python tools/run_experiment.py
  离线复算 python tools/metrics.py

归档文件
  params.csv 每张图一行，含相机参数、画幅、单栏宽度及线宽
  evidence/ 45 张逐视口测量图，含可见目标边段编号和线条覆盖值
  masks/ 18 张统一模式目标遮罩，单图和并排分别取景
  metrics.csv 逐图指标，按 imageId 与 pane 区分并排左右栏
  summary.csv 分模式均值，charts/summary.png 为汇总图
  网页下载包仅包含出图、参数表和说明。测量方法详见 docs/F11_批量导出说明.md
