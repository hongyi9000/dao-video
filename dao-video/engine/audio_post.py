"""音频后制引擎 — 逐句拼接 + 呼吸 + 环境声 + BGM

输入：segments + 各句子 WAV + 配音方案
输出：完整配音 WAV
"""
import os
import random
import subprocess
import tempfile
from pathlib import Path
FFMPEG = "/opt/homebrew/Cellar/ffmpeg-full/8.1.2_1/bin/ffmpeg"
class AudioPostProducer:
    """音频后制引擎。

    职责：
    - 逐句 WAV 拼接
    - 呼吸插入
    - 环境声混音
    - BGM 叠加
    """

    def __init__(self, shared_audio_dir: str = ""):
        """
        Args:
            shared_audio_dir: 共享音频素材目录 (~/xsh-work/共享/audio/)
        """
        self.shared_dir = Path(
            shared_audio_dir or os.path.expanduser("~/xsh-work/共享/audio")
        )

    def produce(
        self,
        sentence_wavs: list[str],
        segments: list[dict],
        voice_plan: dict,
        output_path: str,
        silence_pad: bool = True,
    ) -> str:
        """执行完整后制。

        Args:
            sentence_wavs: 每句的 WAV 文件路径列表（与 segments 一一对应）
            segments: 优化后的 segments（含 pause）
            voice_plan: Voice Director 输出的配音方案
            output_path: 输出 WAV 路径
            silence_pad: 是否在句间插入停顿静音

        Returns:
            输出文件路径
        """
        if len(sentence_wavs) != len(segments):
            raise ValueError(
                f"sentence_wavs 数量({len(sentence_wavs)})与 segments({len(segments)})不匹配"
            )

        # 1. 构建拼接列表
        parts = self._build_concat_list(
            sentence_wavs, segments, voice_plan, silence_pad
        )

        # 2. 拼接为主音频
        main_wav = self._concat(parts, output_path)

        # 3. 环境声
        if voice_plan.get("ambient", {}).get("enabled"):
            main_wav = self._mix_ambient(main_wav, voice_plan, output_path)

        # 4. BGM
        if voice_plan.get("bgm", {}).get("enabled"):
            main_wav = self._mix_bgm(main_wav, voice_plan, output_path)

        return main_wav

    def _build_concat_list(
        self,
        sentence_wavs: list[str],
        segments: list[dict],
        voice_plan: dict,
        silence_pad: bool,
    ) -> list[str]:
        """构建拼接列表：句子 → 静音 → 呼吸 → 句子 → ..."""
        parts = []
        breath_plan = voice_plan.get("breath", {}).get("plan", [])

        for i, (wav, seg) in enumerate(zip(sentence_wavs, segments)):
            parts.append(wav)

            pause_ms = seg.get("pause", 300)

            # 检查是否需要插呼吸
            breaths_here = [
                b for b in breath_plan if b.get("after_segment") == i
            ]

            if breaths_here:
                breath_file = self._resolve_breath(breaths_here[0]["breath_file"])
                if breath_file:
                    parts.append(breath_file)
                    # 呼吸后留小停顿
                    pause_ms = max(0, pause_ms - 500)

            # 句间停顿静音
            if silence_pad and pause_ms > 0:
                silence = self._gen_silence(pause_ms)
                if silence:
                    parts.append(silence)

        return parts

    def _concat(self, parts: list[str], output_path: str) -> str:
        """FFmpeg 拼接音频。"""
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        if len(parts) == 1:
            subprocess.run(
                ["cp", parts[0], output_path], check=True, timeout=30
            )
            return output_path

        # 写 concat 文件
        concat_file = output_path + ".concat.txt"
        with open(concat_file, "w") as f:
            for p in parts:
                f.write(f"file '{os.path.abspath(p)}'\n")

        subprocess.run(
            [
                FFMPEG, "-y", "-f", "concat", "-safe", "0",
                "-i", concat_file, "-c", "copy", output_path,
            ],
            capture_output=True, text=True, timeout=60, check=True,
        )
        os.remove(concat_file)
        return output_path

    def _mix_ambient(self, main_wav: str, voice_plan: dict, output_path: str) -> str:
        """混入环境声。"""
        ambient_cfg = voice_plan.get("ambient", {})
        track = ambient_cfg.get("track", "")
        volume = ambient_cfg.get("volume", 0.03)

        ambient_file = self.shared_dir / "ambient" / track
        if not ambient_file.is_file():
            return main_wav

        # 获取主音频时长
        dur = self._get_duration(main_wav)
        if dur <= 0:
            return main_wav

        tmp = output_path + ".ambient.wav"
        subprocess.run(
            [
                FFMPEG, "-y",
                "-i", main_wav,
                "-stream_loop", "-1", "-i", str(ambient_file),
                "-t", str(dur),
                "-filter_complex", f"[1:a]volume={volume}[bg];[0:a][bg]amix=inputs=2:duration=first",
                "-c:a", "pcm_s16le", tmp,
            ],
            capture_output=True, text=True, timeout=60, check=True,
        )
        os.replace(tmp, main_wav)
        return main_wav

    def _mix_bgm(self, main_wav: str, voice_plan: dict, output_path: str) -> str:
        """混入 BGM。"""
        bgm_cfg = voice_plan.get("bgm", {})
        track = bgm_cfg.get("track", "")
        volume = bgm_cfg.get("volume", 0.15)

        bgm_file = self.shared_dir / "bgm" / track
        if not bgm_file.is_file():
            return main_wav

        dur = self._get_duration(main_wav)
        if dur <= 0:
            return main_wav

        tmp = output_path + ".bgm.wav"
        subprocess.run(
            [
                FFMPEG, "-y",
                "-i", main_wav,
                "-stream_loop", "-1", "-i", str(bgm_file),
                "-t", str(dur),
                "-filter_complex", f"[1:a]volume={volume}[bg];[0:a][bg]amix=inputs=2:duration=first",
                "-c:a", "pcm_s16le", tmp,
            ],
            capture_output=True, text=True, timeout=60, check=True,
        )
        os.replace(tmp, main_wav)
        return main_wav

    def _resolve_breath(self, filename: str) -> str | None:
        """查找呼吸音效文件。"""
        p = self.shared_dir / "breath" / filename
        return str(p) if p.is_file() else None

    def _gen_silence(self, ms: int) -> str | None:
        """生成静音片段。"""
        if ms <= 0:
            return None

        dur = ms / 1000.0
        tmp = os.path.join(tempfile.gettempdir(), f"ave_silence_{ms}.wav")
        if os.path.isfile(tmp):
            return tmp

        subprocess.run(
            [
                FFMPEG, "-y", "-f", "lavfi",
                "-i", f"anullsrc=r=44100:cl=mono",
                "-t", str(dur),
                "-c:a", "pcm_s16le", tmp,
            ],
            capture_output=True, text=True, timeout=10, check=True,
        )
        return tmp

    def _get_duration(self, path: str) -> float:
        r = subprocess.run(
            [
                "ffprobe", "-v", "quiet",
                "-show_entries", "format=duration",
                "-of", "csv=p=0", path,
            ],
            capture_output=True, text=True, timeout=30,
        )
        return float(r.stdout.strip()) if r.stdout.strip() else 0.0
