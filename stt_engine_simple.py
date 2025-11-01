"""
Faster-Whisper 语音识别引擎
使用 faster-whisper（基于 CTranslate2）避免编译问题
性能更好，无需编译 llvmlite
"""

import numpy as np
from pathlib import Path
import logging
import tempfile
import soundfile as sf

logger = logging.getLogger(__name__)


class STTEngine:
    """语音转文字引擎 - 使用 faster-whisper"""

    def __init__(self, model_size="small", language="zh", fp16=True):
        """
        初始化 STT 引擎

        Args:
            model_size: 模型大小 (tiny, base, small, medium, large)
            language: 语言代码 (zh, en, etc.)
            fp16: 是否使用 FP16 精度（仅 GPU，CPU 忽略）
        """
        self.model_size = model_size
        self.language = language
        self.fp16 = fp16
        self.model = None

        logger.info(f"初始化 STT 引擎: model={model_size}, language={language}")

    def load_model(self):
        """加载 Whisper 模型"""
        if self.model is not None:
            logger.info("模型已加载，跳过")
            return

        try:
            from faster_whisper import WhisperModel

            logger.info(f"正在加载 {self.model_size} 模型...")

            # faster-whisper 使用 CPU，设置线程数
            # device 可以是 "cpu" 或 "cuda"（Mac 上用 cpu）
            # compute_type 可以是 "int8", "float16", "float32"
            self.model = WhisperModel(
                self.model_size,
                device="cpu",
                compute_type="int8",  # 使用 int8 量化以减少内存和提高速度
                cpu_threads=4,        # 使用 4 个线程
            )

            logger.info("模型加载成功")
        except Exception as e:
            logger.error(f"模型加载失败: {e}")
            raise

    def transcribe(self, audio_path):
        """
        转录音频文件

        Args:
            audio_path: 音频文件路径

        Returns:
            str: 识别的文本
        """
        if self.model is None:
            self.load_model()

        try:
            logger.info(f"开始转录: {audio_path}")

            # faster-whisper 转录
            segments, info = self.model.transcribe(
                str(audio_path),
                language=self.language,
                vad_filter=True,  # 使用 VAD 过滤静音
                beam_size=5,      # beam search 大小
            )

            # 收集所有片段的文本
            text = " ".join([segment.text for segment in segments]).strip()

            logger.info(f"转录完成: {text[:50]}...")
            return text

        except Exception as e:
            logger.error(f"转录失败: {e}")
            raise

    def transcribe_numpy(self, audio_data, sample_rate=16000):
        """
        转录 numpy 数组格式的音频

        Args:
            audio_data: numpy 数组格式的音频数据
            sample_rate: 采样率

        Returns:
            str: 识别的文本
        """
        if self.model is None:
            self.load_model()

        try:
            # 确保数据是 float32 格式且范围在 [-1, 1]
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)

            # 归一化到 [-1, 1]
            if len(audio_data) > 0:
                max_val = np.abs(audio_data).max()
                if max_val > 1.0:
                    audio_data = audio_data / max_val

            logger.info(f"转录音频数组: shape={audio_data.shape}, sample_rate={sample_rate}")

            # 如果采样率不是 16kHz，需要重采样
            if sample_rate != 16000:
                import scipy.signal as signal
                num_samples = int(len(audio_data) * 16000 / sample_rate)
                audio_data = signal.resample(audio_data, num_samples)
                sample_rate = 16000
                logger.info(f"重采样到 16kHz: new_shape={audio_data.shape}")

            # faster-whisper 需要音频文件，所以保存为临时文件
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                tmp_path = tmp_file.name
                sf.write(tmp_path, audio_data, sample_rate)
                logger.info(f"保存临时文件: {tmp_path}")

            try:
                # 转录临时文件
                segments, info = self.model.transcribe(
                    tmp_path,
                    language=self.language,
                    vad_filter=True,
                    beam_size=5,
                )

                # 收集所有片段的文本
                text = " ".join([segment.text for segment in segments]).strip()

                logger.info(f"转录完成: {text[:50]}...")
                return text

            finally:
                # 删除临时文件
                Path(tmp_path).unlink(missing_ok=True)

        except Exception as e:
            logger.error(f"转录失败: {e}")
            raise

    def unload_model(self):
        """卸载模型以释放内存"""
        if self.model is not None:
            logger.info("卸载模型")
            self.model = None
