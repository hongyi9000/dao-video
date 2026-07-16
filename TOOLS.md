# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

Add whatever helps you do your job. This is your cheat sheet.

### Edge-TTS 语音配置

#### 小红书道家文化配音（2026-07-15 定版）

- **声线：** `zh-CN-YunjianNeural`（云健 · 男 · 阳光磁性）
- **语速：** `-20%`（娓娓道来）
- **音调：** 标准（不调整）
- **音量：** 标准
- **用途：** 道家文化/东方饰品小红书视频配音
- **参考文件：** `xiaohongshu_test27.mp3`（道家文案最终版）
- **命令行模板：**
  ```bash
  /Users/hongyi/Library/Python/3.9/bin/edge-tts \
    --voice=zh-CN-YunjianNeural \
    --rate=-20% \
    --text="文案内容" \
    --write-media=输出文件.mp3
  ```

### 视频流水线 V3.0（2026-07-16 更新）

完整流水线脚本在 `scripts/dao_video/`：

```
scripts/dao_video/
├── generate_tts.sh         # 配音生成（云健，rate=-20%）
├── generate_subtitles.sh   # Whisper 字幕初稿（可选/旧版）
├── fix_subtitles.py        # 字幕修正（按文案重写时间轴）
├── composite.py            # 🆕 模板驱动视频合成引擎（V3.0 核心）
├── render_ink_video.py     # 旧版水墨帧生成（保留兼容）
├── build_video.sh          # 旧版 FFmpeg 合成（保留兼容）
├── run_pipeline.sh          # 🆕 一键流水线（V3.0，接入 composite.py）
└── templates/
    └── dao_default.json    # 🆕 默认道家模板（JSON 图层定义）
```

**素材管理：** `~/xsh-work/素材/`（图片/Logo/音乐/模板）
**输出目录：** `~/xsh-work/短视频/`（tts_samples/subtitles/videos）

**一键使用（V3.0）：**
```bash
cd /Users/hongyi/.openclaw/workspace/main
bash scripts/dao_video/run_pipeline.sh "主题名" "文案内容"
```

输出到 `~/xsh-work/短视频/`：
- `tts_samples/<主题名>.mp3`
- `subtitles/<主题名>.srt`
- `videos/<主题名>.mp4`

**模板合成（核心命令）：**
```bash
python3 scripts/dao_video/composite.py \
  scripts/dao_video/templates/dao_default.json \
  ~/xsh-work/短视频/subtitles/主题名.srt \
  ~/xsh-work/素材/ \
  ~/xsh-work/短视频/videos/主题名.mp4 \
  --audio ~/xsh-work/短视频/tts_samples/主题名.mp3
```

**单步使用：**
```bash
# 仅生成配音
bash scripts/dao_video/generate_tts.sh "文案内容" ~/xsh-work/短视频/tts_samples/自定义.mp3

# 生成字幕
python3 scripts/dao_video/fix_subtitles.py \
  --text "文案" --audio audio.mp3 \
  --output ~/xsh-work/短视频/subtitles/自定义.srt

# 模板合成视频（V3.0 推荐）
python3 scripts/dao_video/composite.py \
  scripts/dao_video/templates/dao_default.json \
  字幕.srt ~/xsh-work/素材/ 输出.mp4 --audio 配音.mp3
```

## Related

- [Agent workspace](/concepts/agent-workspace)
