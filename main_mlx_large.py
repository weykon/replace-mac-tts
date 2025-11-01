#!/usr/bin/env python3
"""
粤语语音输入 - MLX Large-v3 版本
最高準確度，速度較慢（10-15秒）
專為對準確度要求極高的場景設計
"""

import rumps
import threading
from stt_engine_mlx import STTEngine  # 使用 MLX 引擎
from audio_recorder import AudioRecorder
from global_hotkey_simple import GlobalHotkey  # 全局快捷键（簡化版）
import pyperclip
import subprocess
import time
import numpy as np
import sounddevice as sd

class VoiceApp(rumps.App):
    """MLX Large-v3 超高準確度语音输入应用"""

    def __init__(self):
        super(VoiceApp, self).__init__("🎯", quit_button="退出")  # 🎯 表示高準確度版本

        print("🎯 Apple Silicon GPU 加速版本 (Large-v3)")
        print("正在加载模型...（Large 模型較大，需要更多時間）")

        self.stt = STTEngine(model_size="large-v3", language="zh")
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
        self.recording_start_time = 0  # 錄音開始時間

        # 全局快捷键（Ctrl+Space）
        self.hotkey = GlobalHotkey(callback=self.toggle_recording)

        print("✓ 准备就绪！（GPU 加速 + Large-v3 模型）")
        print("⌨️  全局快捷键: Ctrl+Space")

        # 创建菜单项
        self.record_button = rumps.MenuItem("开始录音", callback=self.toggle_recording)

        # 创建菜单
        self.menu = [
            self.record_button,
            rumps.separator,
            rumps.MenuItem("🎯 Large-v3 模型", callback=None),
            rumps.MenuItem("⌨️  Ctrl+Space", callback=None),
            rumps.MenuItem("💡 再次点击/按键停止", callback=None),
        ]

        # 启动全局快捷键
        try:
            self.hotkey.start()
        except Exception as e:
            print(f"⚠️  快捷键启动失败: {e}")
            print("   请在 系统设置 -> 隐私与安全性 -> 辅助功能 中授权")

    @rumps.timer(0.5)
    def update_recording_timer(self, _):
        """更新錄音計時顯示（每 0.5 秒執行一次）"""
        if self.is_recording and self.recording_start_time > 0:
            elapsed = int(time.time() - self.recording_start_time)
            max_duration = int(self.recorder.max_duration)
            self.record_button.title = f"⏹ 停止 ({elapsed}秒/{max_duration}秒)"

    def toggle_recording(self, _=None):
        """切换录音状态（支持菜单和快捷键调用）"""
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
        self.recording_start_time = time.time()  # 記錄開始時間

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
        self.recording_start_time = 0  # 重置計時
        self.record_button.title = "开始录音"

    def _recording_worker(self):
        """录音工作线程"""
        try:
            # 录音
            audio_data = self._record_with_manual_stop()

            if audio_data is None or len(audio_data) == 0:
                print("❌ 没有录到音频")
                self.is_recording = False
                self.recording_start_time = 0
                self.record_button.title = "开始录音"
                return

            print("🎯 正在识别（Large-v3 模型 + GPU 加速）...")
            print("   這可能需要 10-15 秒，但準確度最高...")

            # MLX Large-v3 識別（最高準確度！）
            text = self.stt.transcribe_numpy(
                audio_data.flatten(),
                sample_rate=self.recorder.sample_rate
            )

            if not text:
                print("❌ 识别失败")
                self.is_recording = False
                self.recording_start_time = 0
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
            self.recording_start_time = 0  # 重置計時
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

                    elapsed = time.time() - start_time

                    # 超时检测
                    if elapsed > self.recorder.max_duration:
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
    print("🎯 粤语语音输入 - MLX Large-v3 版本")
    print("=" * 60)
    print("✨ Apple Silicon GPU 加速")
    print("🎯 使用 Large-v3 模型 - 最高准确度")
    print("⏱️  录音时显示计时")
    print("⌨️  全局快捷键: Ctrl+Space （簡單易按）")
    print("💡 再次点击菜单/按键停止录音")
    print("⚠️  識別速度較慢（10-15秒），但準確度最高")
    print("=" * 60)
    print()
    print("⚠️  首次使用需要授权辅助功能权限：")
    print("   系统设置 -> 隐私与安全性 -> 辅助功能")
    print("=" * 60)

    app = VoiceApp()
    app.run()
