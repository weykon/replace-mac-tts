"""
音频录制模块
支持实时录音和静音检测
"""

import sounddevice as sd
import numpy as np
import scipy.io.wavfile as wavfile
from pathlib import Path
import logging
import threading
import time

logger = logging.getLogger(__name__)


class AudioRecorder:
    """音频录制器"""

    def __init__(
        self,
        sample_rate=16000,
        channels=1,
        max_duration=30,
        silence_threshold=0.01,
        silence_duration=2.0,
    ):
        """
        初始化录音器

        Args:
            sample_rate: 采样率（Hz）
            channels: 声道数
            max_duration: 最大录音时长（秒）
            silence_threshold: 静音检测阈值（0-1）
            silence_duration: 静音持续多久自动停止（秒）
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.max_duration = max_duration
        self.silence_threshold = silence_threshold
        self.silence_duration = silence_duration

        self.is_recording = False
        self.audio_data = []
        self.stream = None

        logger.info(
            f"音频录制器初始化: rate={sample_rate}, channels={channels}"
        )

    def start_recording(self):
        """开始录音"""
        if self.is_recording:
            logger.warning("已在录音中")
            return

        logger.info("开始录音")
        self.is_recording = True
        self.audio_data = []

        # 音频回调函数
        def audio_callback(indata, frames, time_info, status):
            if status:
                logger.warning(f"音频状态: {status}")
            if self.is_recording:
                self.audio_data.append(indata.copy())

        # 创建音频流
        self.stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            callback=audio_callback,
            dtype=np.float32,
        )

        self.stream.start()

    def stop_recording(self):
        """停止录音"""
        if not self.is_recording:
            logger.warning("未在录音中")
            return None

        logger.info("停止录音")
        self.is_recording = False

        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

        # 合并音频数据
        if not self.audio_data:
            logger.warning("没有录制到音频数据")
            return None

        audio_array = np.concatenate(self.audio_data, axis=0)
        logger.info(f"录音完成: shape={audio_array.shape}")

        return audio_array

    def record_with_silence_detection(self):
        """
        录音并自动检测静音停止

        Returns:
            numpy.ndarray: 音频数据
        """
        self.start_recording()

        silence_start = None
        start_time = time.time()

        try:
            while self.is_recording:
                # 检查是否超过最大时长
                elapsed = time.time() - start_time
                if elapsed > self.max_duration:
                    logger.info(f"达到最大录音时长 {self.max_duration}s")
                    break

                # 检查静音
                if self.audio_data:
                    recent_audio = self.audio_data[-1]
                    volume = np.abs(recent_audio).mean()

                    if volume < self.silence_threshold:
                        if silence_start is None:
                            silence_start = time.time()
                        elif time.time() - silence_start > self.silence_duration:
                            logger.info(
                                f"检测到静音 {self.silence_duration}s，自动停止"
                            )
                            break
                    else:
                        silence_start = None

                time.sleep(0.1)

        except KeyboardInterrupt:
            logger.info("用户中断录音")

        return self.stop_recording()

    def save_to_file(self, audio_data, filepath):
        """
        保存音频到文件

        Args:
            audio_data: 音频数据（numpy 数组）
            filepath: 保存路径
        """
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        # 转换为 int16 格式
        audio_int16 = (audio_data * 32767).astype(np.int16)

        wavfile.write(filepath, self.sample_rate, audio_int16)
        logger.info(f"音频已保存: {filepath}")

    def get_input_devices(self):
        """获取可用的输入设备列表"""
        devices = sd.query_devices()
        input_devices = [
            d for d in devices if d["max_input_channels"] > 0
        ]
        return input_devices

    def set_input_device(self, device_id):
        """设置输入设备"""
        sd.default.device = device_id
        logger.info(f"已设置输入设备: {device_id}")
