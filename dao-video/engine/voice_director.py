"""Voice Director — 配音方案引擎

输入：优化过的 segments JSON
输出：完整配音方案（声线/呼吸/环境声/BGM）
"""


import json
import random
from pathlib import Path



class VoiceDirector:
    """配音导演引擎。

    职责：
    - 分析文案的 segments 元数据
    - 自动匹配声线、环境声、呼吸方案
    - 输出可执行的配音方案
    """

    # 声线库
    VOICE_LIBRARY = {
        "经典":    {"voice_id": "male_55_wisdom",  "speed": 0.82, "pitch": -2, "style": "沉稳厚重"},
        "庄子":    {"voice_id": "male_40_story",    "speed": 0.90, "pitch":  0, "style": "有故事感"},
        "修身":    {"voice_id": "male_40_calm",     "speed": 0.88, "pitch": -1, "style": "温柔沉稳"},
        "焦虑":    {"voice_id": "male_35_friend",   "speed": 0.92, "pitch":  0, "style": "朋友聊天"},
        "晚安":    {"voice_id": "male_35_soft",     "speed": 0.78, "pitch": -2, "style": "轻柔慢语"},
        "女性":    {"voice_id": "female_30_gentle",  "speed": 0.90, "pitch":  0, "style": "温柔知性"},
    }

    # 环境声库
    AMBIENT_LIBRARY = {
        "山":     "bamboo_wind.wav",
        "云":     "bamboo_wind.wav",
        "竹":     "bamboo_wind.wav",
        "修行":   "bamboo_wind.wav",
        "水":     "river_flow.wav",
        "溪":     "river_flow.wav",
        "上善":   "river_flow.wav",
        "茶":     "tea_room.wav",
        "席":     "tea_room.wav",
        "慢":     "tea_room.wav",
        "雨":     "gentle_rain.wav",
        "静":     "gentle_rain.wav",
        "夜":     "gentle_rain.wav",
        "香":     "incense.wav",
        "焚":     "incense.wav",
        "古":     "guqin.wav",
        "琴":     "guqin.wav",
        "鸟":     "forest_birds.wav",
        "晨":     "forest_birds.wav",
        "林":     "forest_birds.wav",
        "木鱼":   "wooden_fish.wav",
        "禅":     "wooden_fish.wav",
    }

    def __init__(self, content_style: str = ""):
        """
        Args:
            content_style: 内容风格标签（经典/庄子/修身/焦虑/晚安/女性）
        """
        self.content_style = content_style

    def analyze(self, segments: list[dict], title: str = "") -> list[dict]:
        """分析 segments，生成完整配音方案。

        Returns:
            配音方案 dict
        """
        # 1. 匹配声线
        voice = self._match_voice(title, segments)

        # 2. 匹配环境声
        ambient = self._match_ambient(title, segments)

        # 3. 呼吸方案
        breath = self._build_breath_plan(segments)

        # 4. 情绪弧线
        emotion_arc = self._extract_emotion_arc(segments)

        return {
            "voice": {
                "provider": "cosyvoice",
                "voice_id": voice.get("voice_id", "male_40_calm"),
                "fallback": "edge-tts:zh-CN-YunjianNeural:rate=-20%",
                "speed": voice.get("speed", 0.88),
                "pitch": voice.get("pitch", -1),
                "style": voice.get("style", ""),
            },
            "breath": {
                "enabled": True,
                "pool": ["breath01.wav", "breath02.wav", "breath03.wav"],
                "plan": breath,  # 逐句呼吸插入计划
                "volume": 0.15,
            },
            "ambient": {
                "enabled": ambient is not None,
                "track": ambient or "",
                "volume": 0.03,
            },
            "bgm": {
                "enabled": False,
                "track": "",
            },
            "session": {
                "emotion_arc": emotion_arc,
                "temperature": 0.7,
            },
        }

    def _match_voice(self, title: str, segments: list[dict]) -> list[dict]:
        """自动匹配声线。"""
        if self.content_style in self.VOICE_LIBRARY:
            return self.VOICE_LIBRARY[self.content_style]

        # 从标题和 emotion 中推断
        all_text = title + "".join(s.get("text", "") for s in segments)
        all_emotions = [s.get("emotion", "") for s in segments]

        if any(kw in all_text for kw in ["道德经", "老子", "经典"]):
            return self.VOICE_LIBRARY["经典"]
        if any(kw in all_text for kw in ["庄子", "逍遥", "蝴蝶"]):
            return self.VOICE_LIBRARY["庄子"]
        if any(kw in all_text for kw in ["焦虑", "累", "静不下来"]):
            return self.VOICE_LIBRARY["焦虑"]
        if any(kw in all_text for kw in ["晚安", "睡眠", "入眠"]):
            return self.VOICE_LIBRARY["晚安"]
        if "温柔" in all_emotions and len(all_emotions) > 0:
            if all_emotions.count("温柔") > len(all_emotions) / 3:
                return self.VOICE_LIBRARY["女性"]

        return self.VOICE_LIBRARY["修身"]  # 默认

    def _match_ambient(self, title: str, segments: list[dict]) -> str | None:
        """自动匹配环境声。"""
        all_text = title + "".join(s.get("text", "") for s in segments)

        scores = {}
        for keyword, track in self.AMBIENT_LIBRARY.items():
            if keyword in all_text:
                scores[track] = scores.get(track, 0) + 1

        if scores:
            return max(scores, key=scores.get)

        # 默认根据账号推断
        if self.content_style in ("经典", "庄子", "修身"):
            return "bamboo_wind.wav"
        if self.content_style == "焦虑":
            return "tea_room.wav"

        return "river_flow.wav"  # 兜底

    def _build_breath_plan(self, segments: list[dict]) -> list[dict]:
        """构建呼吸插入计划。

        Returns:
            [{"after_segment": 索引, "breath_file": "breath01.wav"}, ...]
        """
        plan = []
        breath_pool = ["breath01.wav", "breath02.wav", "breath03.wav"]
        counter = 0

        for i, seg in enumerate(segments):
            pause = seg.get("pause", 300)
            emotion = seg.get("emotion", "")
            prev_emotion = segments[i - 1].get("emotion", "") if i > 0 else ""

            should_breathe = False

            # 段落结束（大停顿后）
            if pause >= 800:
                should_breathe = True
            # 情绪转换
            elif emotion != prev_emotion and i > 0:
                should_breathe = random.random() < 0.4

            if should_breathe:
                plan.append({
                    "after_segment": i,
                    "breath_file": random.choice(breath_pool),
                })
                counter += 1

        # 至少每隔 6 句有一个呼吸
        if counter < len(segments) // 6:
            # 在 random positions 补一些
            ...

        return plan

    def _extract_emotion_arc(self, segments: list[dict]) -> list[str]:
        """提取情绪弧线。"""
        emotions = []
        seen = set()
        for seg in segments:
            e = seg.get("emotion", "平静")
            if e not in seen:
                emotions.append(e)
                seen.add(e)
        return emotions if emotions else ["平静"]


# ── 便捷函数 ──

def direct_voice(variables: list[dict]) -> list[dict]:
    """一行生成配音方案。

    Args:
        variables: 带 segments 的 variables dict
    """
    segments = variables.get("segments", [])
    title = variables.get("title", "")
    style = _detect_style(variables)

    director = VoiceDirector(content_style=style)
    return director.analyze(segments, title)


def _detect_style(variables: list[dict]) -> str:
    """从 variables 检测内容风格。"""
    title = variables.get("title", "")
    all_text = title
    if "subtitle" in variables:
        all_text += " ".join(variables["subtitle"]) if isinstance(variables["subtitle"], list) else variables["subtitle"]

    if any(kw in all_text for kw in ["焦虑", "累", "静不下来", "努力"]):
        return "焦虑"
    if any(kw in all_text for kw in ["道德经", "上善", "老子", "无为"]):
        return "经典"
    if any(kw in all_text for kw in ["庄子", "逍遥"]):
        return "庄子"

    return "修身"
