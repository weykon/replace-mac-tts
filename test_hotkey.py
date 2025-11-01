#!/usr/bin/env python3
"""
測試全局快捷鍵
按 Ctrl+Space 應該會打印消息
按 Ctrl+C 退出
"""

from global_hotkey_simple import GlobalHotkey
import time

def on_hotkey():
    print("✅ 快捷鍵被觸發！Ctrl+Space 工作正常！")

if __name__ == '__main__':
    print("=" * 60)
    print("測試全局快捷鍵: Ctrl+Space")
    print("=" * 60)
    print("請按 Ctrl+Space 測試...")
    print("按 Ctrl+C 退出")
    print("=" * 60)

    hotkey = GlobalHotkey(callback=on_hotkey)
    hotkey.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n退出測試")
        hotkey.stop()
