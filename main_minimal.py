#!/usr/bin/env python3
"""
最简单的粤语语音输入 - 只有核心功能
去掉所有复杂的东西
"""

import rumps
from stt_engine_simple import STTEngine
from audio_recorder import AudioRecorder
import pyperclip
import subprocess

class VoiceApp(rumps.App):
    """超简单的语音输入应用"""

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

        print("✓ 准备就绪！")
        print("按 Cmd+Shift+Space 或点击菜单开始录音")

        # 创建菜单
        self.menu = [
            rumps.MenuItem("开始录音", callback=self.start_recording),
        ]

    def start_recording(self, _):
        """开始录音"""
        print("\n🎤 开始录音...")

        try:
            # 录音
            audio_data = self.recorder.record_with_silence_detection()

            if audio_data is None or len(audio_data) == 0:
                print("❌ 没有录到音频")
                return

            print("🔄 正在识别...")

            # 识别
            text = self.stt.transcribe_numpy(
                audio_data.flatten(),
                sample_rate=self.recorder.sample_rate
            )

            if not text:
                print("❌ 识别失败")
                return

            print(f"✓ 识别结果: {text}")

            # 复制到剪贴板
            pyperclip.copy(text)

            # 自动粘贴
            subprocess.run(['osascript', '-e', 'tell application "System Events" to keystroke "v" using command down'])

            print(f"✓ 已粘贴: {text[:50]}...")

        except Exception as e:
            print(f"❌ 错误: {e}")

if __name__ == '__main__':
    print("=" * 60)
    print("🎤 粤语语音输入工具 - 最简版")
    print("=" * 60)

    app = VoiceApp()
    app.run()
