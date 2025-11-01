#!/usr/bin/env python3
"""
粤语语音输入 - MLX 粵語優化版本
嘗試輸出更接近粵語原文的文字
"""

import rumps
import threading
from stt_engine_mlx import STTEngine
from audio_recorder import AudioRecorder
from global_hotkey_simple import GlobalHotkey
import pyperclip
import subprocess
import time
import numpy as np
import sounddevice as sd

class VoiceApp(rumps.App):
    """MLX 粵語優化語音輸入應用"""

    def __init__(self):
        super(VoiceApp, self).__init__("⚡🇭🇰", quit_button="退出")

        print("⚡🇭🇰 Apple Silicon GPU 加速版本（粵語優化）")
        print("正在加载模型...")

        # 使用 yue (粵語) 語言代碼
        self.stt = STTEngine(model_size="medium", language="yue")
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
        self.recording_start_time = 0
        self.continuous_mode = True

        # 全局快捷键
        self.hotkey = GlobalHotkey(callback=self.toggle_recording)

        print("✓ 准备就绪！（GPU 加速 + 粵語優化）")
        print("⌨️  全局快捷键: Ctrl+Space")
        print("🇭🇰 language=yue - 嘗試輸出粵語原文")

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
            rumps.MenuItem("🇭🇰 粵語模式", callback=None),
            rumps.MenuItem("⌨️  Ctrl+Space", callback=None),
            rumps.MenuItem("💡 再次点击/按键停止", callback=None),
        ]

        # 启动全局快捷键
        try:
            self.hotkey.start()
        except Exception as e:
            print(f"⚠️  快捷键启动失败: {e}")

    @rumps.timer(0.5)
    def update_recording_timer(self, _):
        """更新錄音計時顯示"""
        if self.is_recording and self.recording_start_time > 0:
            elapsed = int(time.time() - self.recording_start_time)
            self.title = f"⏱️ {elapsed}秒"
            self.record_button.title = f"⏹ 停止錄音"
        else:
            self.title = "⚡🇭🇰"

    def toggle_continuous_mode(self, sender):
        """切換連續錄音模式"""
        self.continuous_mode = not self.continuous_mode
        if self.continuous_mode:
            sender.title = "✅ 連續錄音模式"
            print("✅ 連續錄音模式已開啟")
        else:
            sender.title = "⬜ 連續錄音模式"
            print("⬜ 連續錄音模式已關閉")

    def toggle_recording(self, _=None):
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
        self.recording_start_time = time.time()

        self.record_button.title = "⏹ 停止录音"
        threading.Thread(target=self._recording_worker, daemon=True).start()

    def stop_recording(self):
        """停止录音"""
        if not self.is_recording:
            return

        print("⏹ 手动停止")
        self.should_stop = True
        self.is_recording = False
        self.recording_start_time = 0
        self.record_button.title = "开始录音"

    def _recording_worker(self):
        """录音工作线程"""
        try:
            audio_data, reason = self._record_with_manual_stop()

            if audio_data is None or len(audio_data) == 0:
                print("❌ 没有录到音频")
                self.is_recording = False
                self.recording_start_time = 0
                self.record_button.title = "开始录音"
                return

            print("⚡ 正在识别（GPU 加速 + 粵語模式）...")

            text = self.stt.transcribe_numpy(
                audio_data.flatten(),
                sample_rate=self.recorder.sample_rate
            )

            if not text:
                print("❌ 识别失败")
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

            pyperclip.copy(text)
            subprocess.run(['osascript', '-e', 'tell application "System Events" to keystroke "v" using command down'])

            print(f"✓ 已粘贴")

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
        """支持手动停止的录音"""
        print("🎙️  录音中... (说话或再次点击停止)")

        frames = []
        silence_frames = 0
        silence_threshold_frames = int(self.recorder.silence_duration * self.recorder.sample_rate / 1024)
        stop_reason = "manual"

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

                    if elapsed > self.recorder.max_duration:
                        print("⏰ 达到最大录音时长")
                        stop_reason = "max_duration"
                        break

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
    print("⚡🇭🇰 粤语语音输入 - 粵語優化版本")
    print("=" * 60)
    print("✨ Apple Silicon GPU 加速")
    print("🇭🇰 語言模式: yue (粵語) - 嘗試輸出粵語原文")
    print("⏱️  錄音計時顯示在菜單欄圖標上")
    print("⌨️  全局快捷键: Ctrl+Space")
    print("🔄 連續錄音模式 - 達到最大時長自動識別並繼續")
    print("=" * 60)
    print()
    print("💡 這個版本使用 language='yue' 設置")
    print("   可能會輸出更接近粵語原文的文字")
    print("   對比測試看看效果！")
    print("=" * 60)

    app = VoiceApp()
    app.run()
