"""Subtitle Engine — 文案 → ASS 字幕（短句分段，按词语截断）"""
import os
import re
import subprocess

from domain.render_context import RenderContext


def generate_ass(ctx: RenderContext, audio_path: str = "",
                 output_path: str = "", max_chars: int = 8,
                 karaoke: bool = False) -> str:
    """生成 ASS 字幕。

    规则：
    - 每段显示一个完整的短句（≤ max_chars 字）
    - 超过 max_chars 时按词语截断到下一段
    - 一段显示完清空，显示下一段
    - karaoke=True 时：逐字渐显（ASS \\k 逐字高亮）
    """
    subtitle_data = ctx.variables.get("subtitle", "")
    if isinstance(subtitle_data, list):
        text = " ".join(subtitle_data)
    else:
        text = str(subtitle_data)

    if not text.strip():
        return ""

    duration = _get_audio_duration(audio_path) if audio_path and os.path.isfile(audio_path) else 30.0

    # 拆分成短句片段
    phrases = _split_phrases(text, max_chars)
    time_per_phrase = duration / max(len(phrases), 1)

    style_name = "Karaoke" if karaoke else "Default"
    ass = _ass_header(karaoke=karaoke)
    current_time = 0.0

    for i, phrase in enumerate(phrases):
        start = current_time
        end = current_time + time_per_phrase
        current_time = end

        if karaoke:
            # 逐字卡拉 OK：{\k<厘秒>} 包裹每个字
            phrase_duration_cs = max(int((end - start) * 100), 10)
            char_duration_cs = max(phrase_duration_cs // len(phrase), 1)
            karaoke_text = "".join(
                "{\\k" + str(char_duration_cs) + "}" + ch
                for ch in phrase
            )
            ass += f"Dialogue: 0,{_fmt(start)},{_fmt(end)},{style_name},,0,0,0,,{karaoke_text}\n"
        else:
            # 每段完整显示，不累积
            ass += f"Dialogue: 0,{_fmt(start)},{_fmt(end)},{style_name},,0,0,0,,{phrase}\n"

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(ass)

    ctx.info(f"字幕: {len(phrases)} 段 → {output_path}")
    return output_path


def _split_phrases(text: str, max_chars: int = 8) -> list[str]:
    """将文案拆分为短句片段。

    规则：
    1. 按句号/问号/感叹号/分号切分 → 句子
    2. 按逗号切分长句子 → 短句
    3. 短句 > max_chars → 按 4 字一组截断（尽量保持语义完整）
    """
    # 统一标点
    text = text.replace("，", ",").replace("；", ";").replace("：", ":")
    text = text.replace("。", "。").replace("？", "？").replace("！", "！")

    result = []

    # 第1层：按句尾标点切分
    sentences = re.split(r"(?<=[。？！])", text)
    sentences = [s.strip() for s in sentences if s.strip()]

    for sent in sentences:
        # 第2层：按逗号切分
        parts = re.split(r"(?<=[,;])", sent)
        parts = [p.strip().rstrip(",").rstrip(";") for p in parts if p.strip()]

        for part in parts:
            if len(part) <= max_chars:
                result.append(part)
            else:
                # 第3层：超长部分按词组截断（4-8字一组）
                result.extend(_chunk_text(part, max_chars))

    # 去除标点符号
    result = [re.sub(r'[　-〿＀-￯，。？！、；：""'']+', '', r).strip() for r in result]
    return [r for r in result if len(r) > 1]


def _chunk_text(text: str, max_chars: int = 8) -> list[str]:
    """将长文本按语义分组截断。

    尽量保持 2 字词完整，每组 4-8 字。
    """
    chunks = []
    i = 0
    while i < len(text):
        # 尽量取到 max_chars 字
        end = min(i + max_chars, len(text))

        # 如果还没到文本末尾，尝试在逗号或完整词边界截断
        if end < len(text):
            # 从后往前找合适的截断点
            cut = end
            for j in range(end, i, -1):
                sub = text[i:j]
                if len(sub) % 2 == 0 and len(sub) >= 4:
                    cut = j
                    break
            chunks.append(text[i:cut])
            i = cut
        else:
            chunks.append(text[i:end])
            i = end

    # 合并过短的尾部
    merged = []
    for c in chunks:
        if merged and len(merged[-1]) + len(c) <= max_chars:
            merged[-1] += c
        else:
            merged.append(c)
    return merged


def _get_audio_duration(path: str) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "csv=p=0", path],
        capture_output=True, text=True, timeout=30,
    )
    return float(r.stdout.strip())


_ASS_SCRIPT_INFO = """[Script Info]
Title: AVE Subtitles
ScriptType: v4.00+
WrapStyle: 1
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
"""

_STYLE_DEFAULT = "Style: Default,Ma Shan Zheng,100,&H00D0E0E8,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2.5,1.5,8,60,60,500,1\n"

# 卡拉 OK 模式（ASS 标准约定）：
#   PrimaryColour  (&H00D0E0E8) = 待播字颜色（暖白）
#   SecondaryColour(&H00FFD700) = 已播字高亮色（金色）
_STYLE_KARAOKE = "Style: Karaoke,Ma Shan Zheng,100,&H00D0E0E8,&H00FFD700,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2.5,1.5,8,60,60,500,1\n"

_EVENTS_HEADER = """
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ass_header(karaoke: bool = False) -> str:
    style = _STYLE_KARAOKE if karaoke else _STYLE_DEFAULT
    return _ASS_SCRIPT_INFO + style + _EVENTS_HEADER


def _fmt(sec: float) -> str:
    h, m = int(sec // 3600), int((sec % 3600) // 60)
    s = sec % 60
    cs = int((s - int(s)) * 100)
    return f"{h}:{m:02d}:{int(s):02d}.{cs:02d}"
