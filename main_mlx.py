#!/usr/bin/env python3
"""
粤语语音输入 - MLX 超快版本
专为 Apple Silicon 优化，使用 GPU 加速
比 CPU 版本快 5-10 倍！
"""

import rumps
import threading
from stt_engine_mlx import STTEngine  # 使用 MLX 引擎
from audio_recorder import AudioRecorder
import pyperclip
import subprocess
import time
import numpy as np
import sounddevice as sd

class VoiceApp(rumps.App):
    """MLX 超快语音输入应用"""

    def __init__(self):
        super(VoiceApp, self).__init__("⚡", quit_button="退出")  # ⚡ 表示超快版本

        print("⚡ Apple Silicon GPU 加速版本")
        print("正在加载模型...")

        self.stt = STTEngine(model_size="small", language="zh")
        self.stt.load_model()

        self.recorder = AudioRecorder(
            sample_rate=16000,
            channels=1,
            max_duration=30,
            silence_threshold=0.01,
            silence_duration=2.0
        )

        # 录音状态
        self.is_recording = False
        self.should_stop = False

        print("✓ 准备就绪！（GPU 加速）")

        # 创建菜单项
        self.record_button = rumps.MenuItem("开始录音", callback=self.toggle_recording)

        # 创建菜单
        self.menu = [
            self.record_button,
            rumps.separator,
            rumps.MenuItem("💡 再次点击停止", callback=None),
        ]

    def toggle_recording(self, _):
        """切换录音状态"""
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self):
        """开始录音"""
        if self.is_recording:
            return

        print("\n🎤 开始录音...")
        self.is_recording = True
        self.should_stop = False

        # 更新菜单
        self.record_button.title = "⏹ 停止录音"

        # 在后台线程录音
        threading.Thread(target=self._recording_worker, daemon=True).start()

    def stop_recording(self):
        """停止录音"""
        if not self.is_recording:
            return

        print("⏹ 手动停止")
        self.should_stop = True
        self.is_recording = False
        self.record_button.title = "开始录音"

    def _recording_worker(self):
        """录音工作线程"""
        try:
            # 录音
            audio_data = self._record_with_manual_stop()

            if audio_data is None or len(audio_data) == 0:
                print("❌ 没有录到音频")
                self.is_recording = False
                self.record_button.title = "开始录音"
                return

            print("⚡ 正在识别（GPU 加速）...")

            # MLX 识别（超快！）
            text = self.stt.transcribe_numpy(
                audio_data.flatten(),
                sample_rate=self.recorder.sample_rate
            )

            if not text:
                print("❌ 识别失败")
                self.is_recording = False
                self.record_button.title = "开始录音"
                return

            print(f"✓ 识别结果: {text}")

            # 复制和粘贴
            pyperclip.copy(text)
            subprocess.run(['osascript', '-e', 'tell application "System Events" to keystroke "v" using command down'])

            print(f"✓ 已粘贴")

        except Exception as e:
            print(f"❌ 错误: {e}")

        finally:
            self.is_recording = False
            self.record_button.title = "开始录音"

    def _record_with_manual_stop(self):
        """支持手动停止的录音"""
        print("🎙️  录音中... (说话或再次点击停止)")

        frames = []
        silence_frames = 0
        silence_threshold_frames = int(self.recorder.silence_duration * self.recorder.sample_rate / 1024)

        def audio_callback(indata, frame_count, time_info, status):
            if self.should_stop:
                raise sd.CallbackStop()
            frames.append(indata.copy())

        try:
            with sd.InputStream(
                samplerate=self.recorder.sample_rate,
                channels=self.recorder.channels,
                callback=audio_callback,
                blocksize=1024,
            ):
                start_time = time.time()
                while not self.should_stop:
                    time.sleep(0.1)

                    # 超时检测
                    if time.time() - start_time > self.recorder.max_duration:
                        print("⏰ 达到最大录音时长")
                        break

                    # 静音检测
                    if len(frames) > 10:
                        recent_audio = np.concatenate(frames[-10:])
                        if np.abs(recent_audio).max() < self.recorder.silence_threshold:
                            silence_frames += 1
                            if silence_frames > silence_threshold_frames:
                                print("🔇 检测到静音")
                                break
                        else:
                            silence_frames = 0

        except Exception as e:
            print(f"录音错误: {e}")
            return None

        if not frames:
            return None

        audio_data = np.concatenate(frames, axis=0)
        return audio_data

if __name__ == '__main__':
    print("=" * 60)
    print("⚡ 粤语语音输入 - MLX 超快版本")
    print("=" * 60)
    print("✨ Apple Silicon GPU 加速")
    print("⚡ 识别速度提升 5-10 倍")
    print("💡 再次点击菜单停止录音")
    print("=" * 60)

    app = VoiceApp()
    app.run()
