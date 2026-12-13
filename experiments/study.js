const $ = id => document.getElementById(id);
const tasks = [
  ["desk_complex", "front", "Drawer_Front", "抽屉前面板"],
  ["desk_complex", "side", "Leg_FR", "右前桌腿"],
  ["desk_complex", "top", "DeskTop", "桌面"],
  ["appliance_complex", "front", "Button_01", "正面按钮"],
  ["appliance_complex", "side", "Handle_Bar", "侧把手"],
  ["appliance_complex", "top", "Lid_01", "上盖"],
  ["mechanical_complex", "front", "Gear_Large", "大齿轮"],
  ["mechanical_complex", "side", "End_Cap", "轴承端盖"],
  ["mechanical_complex", "top", "Shaft_Main", "主轴"]
];
const modes = ["outline", "uniform", "emphasis"];
const picture = $("picture");
const mask = document.createElement("canvas");
mask.width = 1600;
mask.height = 1000;
const ctx = mask.getContext("2d", { willReadFrequently: true });
let participant, order, current, started, active = false, generation = 0;
const rows = [];

function plan(number) {
  // 每名参加者的每个模型、每个视角都各看一次三种模式。连续三人轮换同一题的模式。
  const result = tasks.map(([model, view, target, label], i) => {
    const mode = modes[(Math.floor(i / 3) + i % 3 + number - 1) % 3];
    return { model, view, target, label, mode, imageId: [model, view, mode, target].join("_") };
  });
  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [result[i], result[j]] = [result[j], result[i]];
  }
  return result;
}

async function load(path) {
  const img = new Image();
  img.src = path;
  await img.decode();
  if (img.naturalWidth !== 1600 || img.naturalHeight !== 1000) throw Error(path);
  return img;
}

function waitForNext(message) {
  generation++;
  active = false;
  picture.hidden = $("trial").hidden = true;
  $("pause").hidden = false;
  $("heading").textContent = "第 " + (rows.length + 1) + " 题";
  $("message").textContent = message;
  $("status").textContent = "已记录 " + rows.length + " / 9";
  $("next").disabled = false;
}

$("entry").onsubmit = async e => {
  e.preventDefault();
  const number = $("code").valueAsNumber;
  if (!Number.isInteger(number) || number < 1 || number > 999) return;
  participant = "P" + String(number).padStart(3, "0");
  $("start").disabled = $("code").disabled = true;
  $("notice").textContent = "";
  $("status").textContent = "正在准备图片…";
  try {
    order = plan(number);
    await Promise.all(order.map(async task => {
      [task.image, task.mask] = await Promise.all([
        load("figures/" + task.imageId + ".png"),
        load("figures/masks/" + [task.model, task.view, "full", task.target].join("_") + ".png")
      ]);
    }));
    $("intro").hidden = true;
    waitForNext("点击下方按钮后，图片和目标名称会同时出现。");
  } catch {
    $("notice").textContent = "实验图片或遮罩加载失败，请确认归档完整后重试。";
    $("start").disabled = $("code").disabled = false;
    $("status").textContent = "未开始";
  }
};

$("next").onclick = async () => {
  const token = ++generation;
  $("next").disabled = true;
  current = order[rows.length];
  picture.src = current.image.src;
  try {
    await picture.decode();
    ctx.drawImage(current.mask, 0, 0);
  } catch {
    waitForNext("图片不可用，请检查实验文件后重试。");
    return;
  }
  requestAnimationFrame(() => {
    if (token !== generation || document.hidden) return;
    $("part").textContent = current.label;
    $("pause").hidden = true;
    $("trial").hidden = picture.hidden = false;
    started = performance.now();
    active = true;
  });
};

// 切换标签页、失焦、改变画幅都作废当前计时，已完成的试次保留。
function interrupt() {
  if (!$("trial").hidden || (!$("pause").hidden && $("next").disabled)) {
    waitForNext("显示已中断。请重新显示本题，计时将重新开始。");
  }
}
document.addEventListener("visibilitychange", () => { if (document.hidden) interrupt(); });
window.addEventListener("blur", interrupt);
window.addEventListener("resize", interrupt);
picture.onpointerdown = e => {
  if (!active || e.button !== 0 || !e.isPrimary) return;
  const ms = Math.round(performance.now() - started);
  const rect = picture.getBoundingClientRect();
  const x = Math.floor((e.clientX - rect.left) * 1600 / rect.width);
  const y = Math.floor((e.clientY - rect.top) * 1000 / rect.height);
  if (x < 0 || x >= 1600 || y < 0 || y >= 1000) return;
  active = false;
  const correct = Number(ctx.getImageData(x, y, 1, 1).data[0] > 0);
  rows.push({ participant, trial: rows.length + 1, imageId: current.imageId, mode: current.mode,
    x, y, clickAccuracy: correct, clickTimeMs: ms });
  if (rows.length < order.length) {
    waitForNext("上一次点击已记录。准备好后继续。");
    return;
  }
  $("trial").hidden = true;
  $("finish").hidden = false;
  $("status").textContent = "已记录 9 / 9";
  const csv = [Object.keys(rows[0]), ...rows.map(r => Object.values(r))].map(r => r.join(",")).join("\r\n");
  const link = $("download");
  link.href = URL.createObjectURL(new Blob([csv + "\r\n"], { type: "text/csv;charset=utf-8" }));
  link.download = "study_" + participant + ".csv";
  link.onclick = () => { $("again").disabled = false; };
};
$("again").onclick = () => {
  URL.revokeObjectURL($("download").href);
  location.reload();
};
