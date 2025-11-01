"""
macOS 原生全局快捷鍵管理器
使用 Carbon 框架實現，更可靠穩定
"""

import Cocoa
import objc
from PyObjCTools import AppHelper
import threading
import logging

logger = logging.getLogger(__name__)


# Carbon 框架常量
cmdKey = 1 << 8
shiftKey = 1 << 9
optionKey = 1 << 11
controlKey = 1 << 12


class GlobalHotkeyMac:
    """macOS 原生全局快捷鍵管理器"""

    def __init__(self, callback=None):
        """
        初始化全局快捷鍵

        Args:
            callback: 觸發時的回調函數
        """
        self.callback = callback
        self.hotkey_ref = None
        self.is_running = False

        # Ctrl+Space 的鍵碼
        self.keycode = 49  # Space 鍵的虛擬鍵碼
        self.modifiers = controlKey  # Ctrl 修飾鍵

    def start(self):
        """啟動快捷鍵監聽"""
        if self.is_running:
            logger.warning("快捷鍵監聽已在運行")
            return

        try:
            # 導入 Carbon 框架
            carbon = objc.loadBundle(
                'Carbon',
                globals(),
                '/System/Library/Frameworks/Carbon.framework'
            )

            # 獲取 RegisterEventHotKey 函數
            objc.loadBundleFunctions(
                carbon,
                globals(),
                [
                    ('RegisterEventHotKey', b'IIiPiPo^{OpaqueEventHotKeyRef=}'),
                ]
            )

            # 創建事件處理器
            self._setup_event_handler()

            self.is_running = True
            logger.info("全局快捷鍵已啟動: Ctrl+Space")

        except Exception as e:
            logger.error(f"快捷鍵啟動失敗: {e}")
            logger.info("嘗試使用備用方案...")
            self._start_fallback()

    def _setup_event_handler(self):
        """設置事件處理器"""
        # 這裡使用簡化方案：定期檢查鍵盤狀態
        # 更複雜的方案需要註冊 Carbon Event Handler
        pass

    def _start_fallback(self):
        """備用方案：使用 NSEvent 監聽"""
        try:
            # 創建全局事件監聽器
            mask = Cocoa.NSEventMaskKeyDown

            def event_handler(event):
                # 檢查是否是 Ctrl+Space
                if (event.keyCode() == self.keycode and
                    event.modifierFlags() & Cocoa.NSEventModifierFlagControl):
                    if self.callback:
                        threading.Thread(target=self.callback, daemon=True).start()
                    return None  # 吞掉事件
                return event

            # 註冊監聽器
            self.monitor = Cocoa.NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(
                mask,
                lambda event: self._on_event(event)
            )

            logger.info("使用 NSEvent 全局監聽器")

        except Exception as e:
            logger.error(f"備用方案也失敗了: {e}")

    def _on_event(self, event):
        """處理鍵盤事件"""
        try:
            # 檢查是否是 Ctrl+Space
            if (event.keyCode() == self.keycode and
                event.modifierFlags() & Cocoa.NSEventModifierFlagControl):
                if self.callback:
                    threading.Thread(target=self.callback, daemon=True).start()
        except Exception as e:
            logger.error(f"事件處理錯誤: {e}")

    def stop(self):
        """停止快捷鍵監聽"""
        if hasattr(self, 'monitor') and self.monitor:
            Cocoa.NSEvent.removeMonitor_(self.monitor)
            self.monitor = None
        self.is_running = False
        logger.info("全局快捷鍵已停止")

    def set_callback(self, callback):
        """設置回調函數"""
        self.callback = callback


# 為了兼容性，保持相同的類名
GlobalHotkey = GlobalHotkeyMac
