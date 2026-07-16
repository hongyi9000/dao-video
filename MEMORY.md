# MEMORY.md — 小毅的长期记忆

> 只记录值得长期保留的洞察、决策、经验。日常流水见 memory/。

---

## 2026-07-09

### 系统配置

- OpenClaw 运行在弘毅的 Mac mini (macOS 25.5.0 ARM64)
- 完成大扫除：删除 10 个模型（deepseek ×2、openwebui ×4、okroute ×1、claude-cli ×4 不可删），新增 2 个（inaiai gemma4 系列）
- 当前默认模型：nvidia/nemotron-3-ultra-550b-a55b
- model-manager skill 已优化：新增 `oc-models` 统一调度器、`restart-gateway.sh`、常见问题对照表

### 角色定位

- 弘毅正式设定小毅为「项目总管」
- 四个项目优先级：小红书(P0) > ComfyUI(P1) > 短剧(P2) > 运维(P3)
- 核心文件：PROJECTS.md（项目状态）、HEARTBEAT.md（巡检清单）

### 教训

- Python 3.9 不兼容 model-manager 脚本的 `dict | list` 类型提示 → 需用 `/opt/homebrew/bin/python3.11` 或 `oc-models` 调度器
- NVIDIA DeepSeek V4 Pro reasoning=true 会导致超时 → 已关闭 reasoning
- Gateway 重启瞬间发消息会 `session initialization conflicted` → 等一秒再发

### 项目调整

- 2026-07-10: 弘毅决定去掉 P1 ComfyUI 和 P2 短剧开发，两个项目不在此处做了
- 剩余项目：小红书电商运营(P0) > 系统运维 Ops(P1)

### 运维代理

- 2026-07-10: 创建独立的「运维代理 Agent」
- 身份文件位于 `agents/运维代理/`（IDENTITY.md、SOUL.md、AGENTS.md、USER.md、TOOLS.md、HEARTBEAT.md、MEMORY.md）
- 注册至 openclaw.json，启用 model-manager 和 gateway-restart 技能
- 定位：系统运维工程师，守护 OpenClaw + Mac mini 稳定运行
- 原则：无异常时不主动出报告，异常时直接介入

### AI Video Engine（AVE）V3.1

- 2026-07-16: AVE 正式立项，替代旧版 dao-short-video-pipeline
- 定位：独立视频渲染引擎，OpenClaw 只是第一个调用方
- 架构：domain/ + engine/ + renderer/ + providers/ 四层分离
- 核心设计：Template 定布局，Variables 定内容，Layout Engine 输出绝对坐标 RenderPlan
- 渲染器可插拔（当前 ffmpeg-full，未来 jianying/html）
- Skill 名称：`ai-video-engine`（已注册）
- CLI: `python3 cli.py render -t dao_default -v variables/demo.json --voice xxx.mp3`
- 素材：~/xsh-work/素材/{图片,logo,music,fonts}
- 输出：~/xsh-work/短视频/{tts_samples,subtitles,videos}

### 关键教训（AVE）

- ffmpeg 默认 brew 安装无 drawtext/ass，需用 ffmpeg-full（keg-only，全路径调用 `/opt/homebrew/Cellar/ffmpeg-full/*/bin/ffmpeg`）
- Python 3.9 不支持 `X | Y` 类型语法，需用 `Union[X, Y]`
- ASS 字幕 Dialogue 的 MarginV 会覆盖 Style 的 MarginV，Dialogue 应设 MarginV=0 以继承 Style 设置
- 模板系统设计：Template 只定义布局（坐标/字体/字号），Variables 只提供内容（文案/素材引用），绝不交叉

### 文档同步规则

- 所有文档（SKILL.md、IMPLEMENTATION.md、README.md 等）修改/创建后，**自动拷贝一份到 `~/xsh-work/`**（Samba 共享，Windows 可直连查看）

### 问题处理三原则（2026-07-16）

1. **先分析，再发言**：遇到问题先查明根本原因，输出要有证据（日志/代码/实测），不允许猜测
2. **给方案，不替决定**：查明原因后给出多个解决方案及优劣对比，由弘毅选择最优方案
3. **不通就停，不折中**：流程执行不下去时，说明原因和卡点，给出可选方案，不允许私自采取妥协/降级方案
