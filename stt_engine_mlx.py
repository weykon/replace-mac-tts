"""
MLX Whisper 语音识别引擎
专为 Apple Silicon 优化，速度超快！
"""

import numpy as np
import logging
import tempfile
import soundfile as sf
from pathlib import Path

logger = logging.getLogger(__name__)


class STTEngine:
    """语音转文字引擎 - 使用 MLX Whisper（Apple Silicon 专用）"""

    def __init__(self, model_size="small", language="zh", fp16=True):
        """
        初始化 STT 引擎

        Args:
            model_size: 模型大小 (tiny, base, small, medium, large)
            language: 语言代码 (zh, en, etc.)
            fp16: 占位参数（MLX 自动优化）
        """
        self.model_size = model_size
        self.language = language
        self.model = None

        logger.info(f"初始化 MLX Whisper 引擎: model={model_size}, language={language}")

    def load_model(self):
        """加载 Whisper 模型"""
        if self.model is not None:
            logger.info("模型已加载，跳过")
            return

        try:
            import mlx_whisper

            logger.info(f"正在加载 MLX Whisper {self.model_size} 模型...")
            logger.info("✨ 使用 Apple Silicon GPU 加速")

            # MLX Whisper 使用 HuggingFace 仓库路径
            # 格式：mlx-community/whisper-{size}-mlx
            model_repo = f"mlx-community/whisper-{self.model_size}-mlx"
            self.model = model_repo
            self.mlx_whisper = mlx_whisper

            logger.info(f"模型仓库: {model_repo}")

            logger.info("✓ 模型加载成功")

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

            # MLX Whisper 转录
            result = self.mlx_whisper.transcribe(
                str(audio_path),
                path_or_hf_repo=self.model,
                language=self.language,
                task="transcribe",  # 使用轉錄模式而非翻譯
                word_timestamps=False,  # 不需要詞級時間戳
            )

            text = result["text"].strip()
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

            # MLX Whisper 需要音频文件，保存为临时文件
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                tmp_path = tmp_file.name
                sf.write(tmp_path, audio_data, sample_rate)

            try:
                # 转录临时文件
                result = self.mlx_whisper.transcribe(
                    tmp_path,
                    path_or_hf_repo=self.model,
                    language=self.language,
                    task="transcribe",  # 使用轉錄模式而非翻譯
                    word_timestamps=False,
                )

                text = result["text"].strip()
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
            self.mlx_whisper = None
