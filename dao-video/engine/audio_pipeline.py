"""Audio Pipeline — 全流程配音管线

优化版文案 → Voice Director → TTS → 后制 → 完整配音

这是第二层和第三层的统一入口。
"""
import json
from pathlib import Path
from .oral_optimizer import OralOptimizer
from .voice_director import VoiceDirector, direct_voice
from .tts_provider import TTSProvider
from .audio_post import AudioPostProducer
class AudioPipeline:
    """全流程配音管线。

    三合一入口：
    1. 口播优化（optional，如果已优化则跳过）
    2. Voice Director → 配音方案
    3. TTS 生成 → 后制拼接

    用法：
        pipeline = AudioPipeline()
        result = pipeline.run(variables={...})
    """

    def __init__(self, shared_audio_dir: str = ""):
        self.shared_dir = shared_audio_dir or "~/xsh-work/共享/audio"
        self.tts = TTSProvider()

    def run(
        self,
        variables: dict,
        optimize: bool = False,
        output_dir: str = "",
    ) -> dict:
        """执行完整配音管线。

        Args:
            variables: AVE variables dict（需包含 subtitle 或 subtitle_raw）
            optimize: 是否先用 LLM 优化文案
            output_dir: 输出目录

        Returns:
            {
                "voice_plan": {...},
                "audio_path": "xxx.mp3",
                "optimized_variables": {...},
                "ambient": "xxx.wav",
                "breath_count": 3,
            }
        """
        if optimize:
            optimizer = OralOptimizer()
            variables = optimizer.optimize_to_variables(
                variables.get("subtitle", []),
                title=variables.get("title", ""),
            )

        # Voice Director 生成方案
        voice_plan = direct_voice(variables)

        # TTS 生成
        name = variables.get("title", "output")
        audio_path = self.tts.generate(
            variables,
            voice_plan=voice_plan,
            output_name=name,
        )

        result = {
            "voice_plan": voice_plan,
            "audio_path": audio_path,
            "optimized_variables": variables,
            "ambient": voice_plan.get("ambient", {}).get("track", ""),
            "breath_count": len(voice_plan.get("breath", {}).get("plan", [])),
        }

        return result
# ── 便捷函数 ──

def produce_audio(
    variables: dict,
    optimize: bool = False,
    output_dir: str = "",
) -> dict:
    """一行生成完整配音。"""
    return AudioPipeline().run(variables, optimize=optimize, output_dir=output_dir)
