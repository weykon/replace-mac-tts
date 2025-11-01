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
from global_hotkey_simple import GlobalHotkey  # 全局快捷键（簡化版）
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

        self.stt = STTEngine(model_size="medium", language="zh")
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
        self.continuous_mode = True  # 連續錄音模式（默認開啟）

        # 全局快捷键（Ctrl+Space）
        self.hotkey = GlobalHotkey(callback=self.toggle_recording)

        print("✓ 准备就绪！（GPU 加速）")
        print("⌨️  全局快捷键: Ctrl+Space")

        # 创建菜单项
        self.record_button = rumps.MenuItem("开始录音", callback=self.toggle_recording)
        self.continuous_toggle = rumps.MenuItem(
            "✅ 連續錄音模式",
            callback=self.toggle_continuous_mode
        )

        # 创建菜单
        self.menu = [
            self.record_button,
            rumps.separator,
            self.continuous_toggle,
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
            # 顯示在圖標上
            self.title = f"⏱️ {elapsed}秒"
            self.record_button.title = f"⏹ 停止錄音"
        else:
            # 沒有錄音時顯示閃電圖標
            self.title = "⚡"

    def toggle_continuous_mode(self, sender):
        """切換連續錄音模式"""
        self.continuous_mode = not self.continuous_mode
        if self.continuous_mode:
            sender.title = "✅ 連續錄音模式"
            print("✅ 連續錄音模式已開啟 - 接近最大時長時自動識別並繼續")
        else:
            sender.title = "⬜ 連續錄音模式"
            print("⬜ 連續錄音模式已關閉")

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
            audio_data, reason = self._record_with_manual_stop()

            if audio_data is None or len(audio_data) == 0:
                print("❌ 没有录到音频")
                self.is_recording = False
                self.recording_start_time = 0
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
                # 連續模式下即使識別失敗也繼續
                if self.continuous_mode and reason == "max_duration":
                    print("🔄 連續模式 - 繼續錄音...")
                    self.recording_start_time = time.time()
                    threading.Thread(target=self._recording_worker, daemon=True).start()
                else:
                    self.is_recording = False
                    self.recording_start_time = 0
                    self.record_button.title = "开始录音"
                return

            print(f"✓ 识别结果: {text}")

            # 复制和粘贴
            pyperclip.copy(text)
            subprocess.run(['osascript', '-e', 'tell application "System Events" to keystroke "v" using command down'])

            print(f"✓ 已粘贴")

            # 如果是連續模式且因為達到最大時長而停止，則繼續錄音
            if self.continuous_mode and reason == "max_duration" and not self.should_stop:
                print("🔄 連續模式 - 繼續錄音...")
                self.recording_start_time = time.time()
                threading.Thread(target=self._recording_worker, daemon=True).start()
            else:
                self.is_recording = False
                self.recording_start_time = 0
                self.record_button.title = "开始录音"

        except Exception as e:
            print(f"❌ 错误: {e}")
            self.is_recording = False
            self.recording_start_time = 0
            self.record_button.title = "开始录音"

    def _record_with_manual_stop(self):
        """支持手动停止的录音，返回 (audio_data, reason)"""
        print("🎙️  录音中... (说话或再次点击停止)")

        frames = []
        silence_frames = 0
        silence_threshold_frames = int(self.recorder.silence_duration * self.recorder.sample_rate / 1024)
        stop_reason = "manual"  # 默認是手動停止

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
                        stop_reason = "max_duration"
                        break

                    # 静音检测
                    if len(frames) > 10:
                        recent_audio = np.concatenate(frames[-10:])
                        if np.abs(recent_audio).max() < self.recorder.silence_threshold:
                            silence_frames += 1
                            if silence_frames > silence_threshold_frames:
                                print("🔇 检测到静音")
                                stop_reason = "silence"
                                break
                        else:
                            silence_frames = 0

        except Exception as e:
            print(f"录音错误: {e}")
            return None, "error"

        if not frames:
            return None, stop_reason

        audio_data = np.concatenate(frames, axis=0)
        return audio_data, stop_reason

if __name__ == '__main__':
    print("=" * 60)
    print("⚡ 粤语语音输入 - MLX 超快版本 (Medium 模型)")
    print("=" * 60)
    print("✨ Apple Silicon GPU 加速")
    print("🎯 使用 Medium 模型 - 更高准确度")
    print("⏱️  錄音計時顯示在菜單欄圖標上")
    print("⌨️  全局快捷键: Ctrl+Space （簡單易按）")
    print("🔄 連續錄音模式 - 達到最大時長自動識別並繼續")
    print("💡 再次点击菜单/按键停止录音")
    print("=" * 60)
    print()
    print("⚠️  首次使用需要授权辅助功能权限：")
    print("   系统设置 -> 隐私与安全性 -> 辅助功能")
    print("=" * 60)

    app = VoiceApp()
    app.run()
