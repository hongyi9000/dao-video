"""TTS Provider — 配音引擎抽象层

支持三种后端：
- Edge-TTS（当前默认）：一次性生成，云端
- Qwen3-TTS（新增）：逐句生成，本地 Apple Silicon，支持 speed 控制
- CosyVoice（预留）：逐句生成，支持 emotion/speed/pitch 全控制
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


EDGE_TTS = os.path.expanduser("~/Library/Python/3.9/bin/edge-tts")
QWEN3_MODEL = "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit"


class TTSProvider:
    """TTS 引擎抽象层。"""

    def __init__(self, output_dir: str = "", provider: str = "auto", speed_factor: float = 0.88,
                 ref_audio: str = "", ref_text: str = ""):
        self.output_dir = Path(
            output_dir or os.path.expanduser("~/xsh-work/短视频/tts_samples")
        )
        self._provider = provider
        self._speed_factor = speed_factor
        self._ref_audio = ref_audio
        self._ref_text = ref_text
        self._qwen3_model = None  # lazy load

    def generate(
        self,
        variables: dict,
        voice_plan: Optional[dict] = None,
        output_name: str = "",
    ) -> str:
        """生成配音 MP3。

        provider 选择：
        - "qwen3" → 逐句生成 + 拼接
        - "edge-tts" → 一次性生成
        - "auto" → 有 segments 用 qwen3，否则用 edge-tts
        """
        provider = self._provider
        if provider == "auto":
            has_segments = bool(variables.get("segments"))
            provider = "qwen3" if has_segments else "edge-tts"

        if provider == "qwen3":
            return self._generate_qwen3(variables, output_name)
        else:
            return self._generate_edge_tts(variables, output_name)

    def _generate_qwen3(self, variables: dict, output_name: str) -> str:
        """Qwen3-TTS 逐句生成 + 拼接。"""
        from mlx_audio.tts.generate import generate_audio

        segments = variables.get("segments", [])
        if not segments:
            # 回退 edge-tts
            return self._generate_edge_tts(variables, output_name)

        name = output_name or variables.get("title", "untitled")
        seg_dir = Path(tempfile.mkdtemp(prefix=f"ave_qwen3_{name}_"))
        os.makedirs(str(self.output_dir), exist_ok=True)

        wav_files = []
        ref_audio = None
        ref_text = None

        for i, seg in enumerate(segments):
            text = seg.get("text", "").strip()
            if not text:
                continue

            speed = seg.get("speed", 0.90)
            out = str(seg_dir / f"seg_{i:03d}.wav")

            # 声音克隆：使用预设参考音频，或第一段音频作为参考
            kwargs = {}
            if self._ref_audio and self._ref_text:
                # 用户提供的参考音频（所有段都想用）
                kwargs["ref_audio"] = self._ref_audio
                kwargs["ref_text"] = self._ref_text
            elif ref_audio is not None and ref_text is not None:
                # 第一段生成的音频作为后续参考
                kwargs["ref_audio"] = ref_audio
                kwargs["ref_text"] = ref_text

            # 应用全局速度系数
            effective_speed = round(speed * getattr(self, "_speed_factor", 0.88), 2)

            generate_audio(
                text=text,
                model=QWEN3_MODEL,
                lang_code="zh",
                speed=effective_speed,
                output_path=out,
                verbose=False,
                **kwargs,
            )

            # mlx_audio 输出是目录，找里面的 wav
            actual = Path(out)
            if actual.is_dir():
                wavs = sorted(actual.glob("*.wav"))
                if wavs:
                    wav_path = str(wavs[0])
                    wav_files.append(wav_path)
                    # 第一句完成后设为参考
                    if ref_audio is None:
                        ref_audio = wav_path
                        ref_text = text
            elif actual.is_file():
                wav_path = str(actual)
                wav_files.append(wav_path)
                if ref_audio is None:
                    ref_audio = wav_path
                    ref_text = text

        if not wav_files:
            return self._generate_edge_tts(variables, output_name)

        # FFmpeg 拼接
        output_path = str(self.output_dir / f"{name}.mp3")
        self._concat_wavs(wav_files, output_path)

        return output_path

    def _generate_edge_tts(self, variables: dict, output_name: str) -> str:
        """Edge-TTS 一次性生成。"""
        subtitle = variables.get("subtitle_raw") or variables.get("subtitle", [])

        if isinstance(subtitle, list):
            text = " ".join(subtitle)
        else:
            text = str(subtitle)

        name = output_name or variables.get("title", "untitled")
        output_path = str(self.output_dir / f"{name}.mp3")
        os.makedirs(str(self.output_dir), exist_ok=True)

        cmd = [
            EDGE_TTS, "--voice", "zh-CN-YunjianNeural",
            "--rate", "-20%", "--text", text,
            "--write-media", output_path,
        ]
        subprocess.run(cmd, check=True, timeout=60, capture_output=True)
        return output_path

    def _concat_wavs(self, wav_files: list, output_path: str) -> None:
        """FFmpeg 拼接 WAV → MP3。"""
        if not wav_files:
            return

        concat_file = output_path + ".concat.txt"
        with open(concat_file, "w") as f:
            for w in wav_files:
                f.write(f"file '{os.path.abspath(w)}'\n")

        subprocess.run(
            [
                "/opt/homebrew/Cellar/ffmpeg-full/8.1.2_1/bin/ffmpeg",
                "-y", "-f", "concat", "-safe", "0",
                "-i", concat_file, "-c:a", "libmp3lame", "-b:a", "128k",
                output_path,
            ],
            capture_output=True, text=True, timeout=60, check=True,
        )
        os.remove(concat_file)


def generate_tts(
    variables: dict,
    voice_plan: Optional[dict] = None,
    output_dir: str = "",
    output_name: str = "",
    provider: str = "auto",
) -> str:
    """一行生成 TTS。"""
    return TTSProvider(output_dir=output_dir, provider=provider).generate(
        variables, voice_plan, output_name
    )
