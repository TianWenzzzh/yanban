# T4 · 演示视频板块 B 录制物料包（自研 140s）

> 依据：`输出/03-演示视频分镜v2.md`（分镜与门禁）+ 夜班工作台新版（B2 升级：用新工作台替代旧 /ui，演示效果更强，且同为自研本地界面）
> 分工：**你出镜/操作录制**，本包提供逐镜操作单、屏幕提示词、剪辑命令；录完把素材目录给我，我负责剪辑校验（时长/水印/禁用镜头逐帧抽查）。
> 总口径：板块 B 全程常驻「**自研（本地）**」角标水印 + 每镜片头 0.5s 全屏字幕 `自研（本地）演示 · 非梧桐平台界面`。

---

## 〇、开录前准备（一次性，约 10 分钟）

| # | 动作 | 命令 / 检查 |
|---|---|---|
| P1 | 拉起本地全栈（7 服务） | `cd code/yanban && bash demo.sh`（或 `docker compose up -d`）；`uv run python healthcheck.py` 应 7/7 |
| P2 | 预跑一条完整任务（给 B2/B5 备好完成态） | 工作台 http://127.0.0.1:8041/ 提交「论文全流程：主题：多智能体协作提升科研效率」，等它跑完（约 5-8 分钟），**别关页面** |
| P3 | 浏览器准备 | 窗口最大化 1080p；**新建无痕窗口**（避免书签/历史入画）；只开工作台标签页 |
| P4 | 终端准备 | 新开 Git Bash，`cd E:\AIC智能体迁移包\code\yanban`，字体调大（≥16pt），清屏 |
| P5 | 公平性自检（门禁7） | 桌面无校名/LOGO 文件；终端提示符不含真实用户名（临时 `export PS1='yanban$ '`）；关闭系统通知（Win+J 聚焦助手） |
| P6 | 录屏设置 | 1080p / 30fps；录屏软件选区=全屏；**先录 10s 静止画面**便于后期对轴 |

> 提示词卡（打印或贴第二屏，逐镜念）：
> B1「这是我们的自研编排层：一个 Leader、五个科研 Partner、一个万桥协议网关。」
> B2「在工作台输入一句话，Leader 自动分解任务，流水线实时可见。」
> B3「同一个能力，AIP 国标协议和 A2A 协议两种面调用，结果逐字一致。」
> B4「上游挂了自动撤架，恢复后自动上架，互联不中断。」
> B5「生成之后模拟审稿，不合格自动修订——质量闭环。」
> B6「本地 AMP 审计：每一次调用、耗时、结果码都留痕。」
> B7「七容器一键部署，整套系统一条命令拉起。」

---

## 一、逐镜操作单

### B1 架构图（20s）
- 画面：`docs/screenshots/video/B1_架构.png`（我另出图；备用：REPORT §3.2.1 ASCII 图的渲染版）
- 操作：全屏展示，光标沿「用户→Leader→Partner/网关→上游」缓慢划过
- 禁止：架构图不得含校名/LOGO

### B2 新版工作台 · 一句话任务全链（30s）
- URL：`http://127.0.0.1:8041/`（单端口静态版）
- 操作序列：
  1. 空态页停留 2s（Hero + 三步向导可见）
  2. 第 1 步输入：「论文全流程：主题：多智能体协作提升科研效率」→ 下一步 → 第 2 步点「跳过，去确认」→ 第 3 步「提交给研伴 🚀」
  3. **重点拍右栏流水线**：4 阶段卡状态徽章从 待执行 → 完成 依次点亮（P2 预跑的任务在记录页回看也可：任务记录 → 点卡片回看）
- 旁白提示词：见上卡 B2
- 备用静态帧：`docs/screenshots/20260918/p3_01_running.png`、`p3_02_completed.png`

### B3 万桥双协议面（25s）
- 首选画面：工作台「协议演示」页（左栏导航）→ 点「运行双协议演示」→ 左 AIP / 右 A2A 结果并排逐字一致
- 终端补拍（可选 +5s）：
  ```bash
  curl -s http://127.0.0.1:8021/health
  curl -s -X POST http://127.0.0.1:8021/rpc -H "Content-Type: application/json" \
    -d '{"tool":"yanban__literature_search","arguments":{"topic":"multi-agent","limit":2}}'
  ```
- 旁白：B3 卡词

### B4 撤架自愈（25s）
- 终端三条命令（间隔拍 `/health` 变化）：
  ```bash
  curl -s http://127.0.0.1:8021/health          # ① 上游全在线
  docker stop yanban-literature-1                # ② 现场杀上游
  sleep 35 && curl -s http://127.0.0.1:8021/health   # 撤架（探活间隔后消失）
  docker start yanban-literature-1               # ③ 重启上游
  sleep 40 && curl -s http://127.0.0.1:8021/health   # 自动重新上架
  ```
- 注意：此镜会真实停起容器，录完 `docker compose up -d` 兜底；**别在 B2 的任务运行中录这镜**
- 旁白：B4 卡词

### B5 质量闭环（20s）
- 画面 A（10s）：B2 任务完成态的「质量闭环」时间线（第 N 轮 审稿判定 → 已自动修订）
- 画面 B（10s）：`docs/quality_experiment_v2.md` 对照表区域（GD 9.8 / GC 9.2 / 单Agent 8.1 / GA 7.3 / 无闭环 4.9）
- 旁白：B5 卡词；数字**只念表中口径，不新增数字**

### B6 本地 AMP 可观测（14s）
- 终端：`uv run python amp_report.py`（统计表全宽展示 ≥6s）
- 屏幕角标必须醒目（此镜最易被误读为平台数据，旁白务必念「本地自建可观测性」）

### B7 部署拓扑（6s）
- 终端：`docker compose ps`（7 行服务状态）或部署拓扑图（我另出）
- 旁白：B7 卡词

---

## 二、剪辑命令（你交素材后我来跑；也可自己先粗剪）

```bash
# 1) 统一转码到 1080p/30fps/H.264/6Mbps（每段素材）
ffmpeg -i raw_B2.mp4 -vf "scale=1920:1080,fps=30" -c:v libx264 -b:v 6M -maxrate 8M -bufsize 12M \
  -c:a aac -b:a 128k B2.mp4

# 2) 常驻角标水印「自研（本地）」（左上角，微软雅黑，半透明黑底）
ffmpeg -i B2.mp4 -vf "drawtext=fontfile='C\:/Windows/Fonts/msyh.ttc':text='自研（本地）':x=24:y=24:fontsize=30:fontcolor=white@0.92:box=1:boxcolor=black@0.45:boxborderw=10" \
  -c:v libx264 -b:v 6M B2_wm.mp4

# 3) 每镜片头 0.5s 全屏字幕（以 B2 为例，其余同理）
ffmpeg -i B2_wm.mp4 -vf "drawtext=fontfile='C\:/Windows/Fonts/msyh.ttc':text='自研（本地）演示 · 非梧桐平台界面':x=(w-text_w)/2:y=(h-text_h)/2:fontsize=48:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=20:enable='lt(t,0.5)'" \
  -c:v libx264 -b:v 6M B2_final.mp4

# 4) 顺序拼接 B1..B7（板B成片，目标 140s）
printf "file '%s'\n" B1_final.mp4 B2_final.mp4 B3_final.mp4 B4_final.mp4 B5_final.mp4 B6_final.mp4 B7_final.mp4 > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c:v libx264 -b:v 6M 板块B.mp4

# 5) 时长校验（目标 140s±3）
ffprobe -v error -show_entries format=duration -of csv=p=0 板块B.mp4
```

## 三、交片自检（我方负责，你交片后执行）

1. 时长：板块 B 合计 140s±3；整片（含板块 A/片头尾）270s 落在 3–5 分钟
2. 水印：随机抽 10 帧 + 每镜首帧，角标必须常驻
3. 禁用镜头 N1–N9 逐帧抽查（对照 `03-分镜v2.md` 第六节：校名/LOGO/导师/真实姓名/系统通知/个人书签与历史/未打码后台账号区/无水印"平台"暗示/超时黑屏）
4. 体积：成片 ≤300MB（目标 ≤180MB，超了二次压 `-b:v 4M`）
5. 旁白与画面数字一致性（不得出现口径外数字）
