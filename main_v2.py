#!/usr/bin/env python3
"""
粤语语音输入 V2 - 改进版
- 支持手动停止录音
- 改进的菜单状态
- 线程安全的录音控制
"""

import rumps
import threading
from stt_engine_simple import STTEngine
from audio_recorder import AudioRecorder
import pyperclip
import subprocess
import time

class VoiceApp(rumps.App):
    """改进的语音输入应用"""

    def __init__(self):
        super(VoiceApp, self).__init__("🎤", quit_button="退出")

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
        self.recording_thread = None
        self.should_stop = False

        print("✓ 准备就绪！")

        # 创建菜单
        self.menu = [
            rumps.MenuItem("开始录音 (Cmd+Shift+Space)", callback=self.toggle_recording),
            rumps.separator,
            rumps.MenuItem("说明: 再次点击停止录音", callback=None),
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
        print("💡 再次点击菜单或按快捷键停止")

        self.is_recording = True
        self.should_stop = False

        # 更新菜单
        self.menu["开始录音 (Cmd+Shift+Space)"].title = "⏹ 停止录音"

        # 在后台线程录音
        self.recording_thread = threading.Thread(target=self._recording_worker, daemon=True)
        self.recording_thread.start()

    def stop_recording(self):
        """停止录音"""
        if not self.is_recording:
            return

        print("⏹ 手动停止录音")
        self.should_stop = True
        self.is_recording = False

        # 更新菜单
        self.menu["⏹ 停止录音"].title = "开始录音 (Cmd+Shift+Space)"

    def _recording_worker(self):
        """录音工作线程"""
        try:
            # 使用自定义录音函数，支持手动停止
            audio_data = self._record_with_manual_stop()

            if audio_data is None or len(audio_data) == 0:
                print("❌ 没有录到音频")
                self.is_recording = False
                self.menu["⏹ 停止录音"].title = "开始录音 (Cmd+Shift+Space)"
                return

            print("🔄 正在识别...")

            # 识别
            text = self.stt.transcribe_numpy(
                audio_data.flatten(),
                sample_rate=self.recorder.sample_rate
            )

            if not text:
                print("❌ 识别失败")
                self.is_recording = False
                self.menu["⏹ 停止录音"].title = "开始录音 (Cmd+Shift+Space)"
                return

            print(f"✓ 识别结果: {text}")

            # 复制到剪贴板
            pyperclip.copy(text)

            # 自动粘贴
            subprocess.run(['osascript', '-e', 'tell application "System Events" to keystroke "v" using command down'])

            print(f"✓ 已粘贴: {text[:50]}...")

        except Exception as e:
            print(f"❌ 错误: {e}")

        finally:
            self.is_recording = False
            self.menu["⏹ 停止录音"].title = "开始录音 (Cmd+Shift+Space)"

    def _record_with_manual_stop(self):
        """支持手动停止的录音"""
        import sounddevice as sd
        import numpy as np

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
                # 录音，直到手动停止或静音检测或超时
                start_time = time.time()
                while not self.should_stop:
                    time.sleep(0.1)

                    # 超时检测
                    if time.time() - start_time > self.recorder.max_duration:
                        print("⏰ 达到最大录音时长")
                        break

                    # 静音检测（简化版）
                    if len(frames) > 10:
                        recent_audio = np.concatenate(frames[-10:])
                        if np.abs(recent_audio).max() < self.recorder.silence_threshold:
                            silence_frames += 1
                            if silence_frames > silence_threshold_frames:
                                print("🔇 检测到静音，自动停止")
                                break
                        else:
                            silence_frames = 0

        except Exception as e:
            print(f"录音错误: {e}")
            return None

        if not frames:
            return None

        # 合并所有帧
        audio_data = np.concatenate(frames, axis=0)
        return audio_data

if __name__ == '__main__':
    print("=" * 60)
    print("🎤 粤语语音输入工具 V2 - 改进版")
    print("=" * 60)
    print("✨ 新功能:")
    print("  • 再次点击菜单停止录音")
    print("  • 或等待静音自动停止")
    print("=" * 60)

    app = VoiceApp()
    app.run()
