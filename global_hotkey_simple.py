"""
全局快捷鍵管理器 - 簡化版本
使用 pynput Listener 實現，更穩定
"""

from pynput import keyboard
import threading
import logging
import time

logger = logging.getLogger(__name__)


class GlobalHotkey:
    """全局快捷鍵管理器"""

    def __init__(self, callback=None):
        """
        初始化全局快捷鍵

        Args:
            callback: 觸發時的回調函數
        """
        self.callback = callback
        self.listener = None
        self.is_running = False

        # 記錄按鍵狀態
        self.ctrl_pressed = False
        self.space_pressed = False
        self.last_trigger_time = 0  # 防止重複觸發

    def start(self):
        """啟動快捷鍵監聽"""
        if self.is_running:
            logger.warning("快捷鍵監聽已在運行")
            return

        try:
            # 創建鍵盤監聽器
            self.listener = keyboard.Listener(
                on_press=self._on_press,
                on_release=self._on_release
            )

            # 啟動監聽器
            self.listener.start()
            self.is_running = True

            logger.info("全局快捷鍵已啟動: Ctrl+Space")
            logger.info("⚠️  需要輔助功能權限：系統設置 -> 隱私與安全性 -> 輔助功能")

        except Exception as e:
            logger.error(f"快捷鍵啟動失敗: {e}")
            raise

    def stop(self):
        """停止快捷鍵監聽"""
        if self.listener:
            self.listener.stop()
            self.is_running = False
            logger.info("全局快捷鍵已停止")

    def _on_press(self, key):
        """按鍵按下處理"""
        try:
            # 檢查是否是 Ctrl 鍵
            if key == keyboard.Key.ctrl or key == keyboard.Key.ctrl_l or key == keyboard.Key.ctrl_r:
                self.ctrl_pressed = True

            # 檢查是否是 Space 鍵
            if key == keyboard.Key.space:
                self.space_pressed = True

            # 如果 Ctrl 和 Space 都被按下，觸發回調
            if self.ctrl_pressed and self.space_pressed:
                # 防止重複觸發（100ms 內只觸發一次）
                current_time = time.time()
                if current_time - self.last_trigger_time > 0.1:
                    self.last_trigger_time = current_time
                    self._trigger_callback()

        except AttributeError:
            # 特殊鍵可能沒有 char 屬性
            pass
        except Exception as e:
            logger.error(f"按鍵處理錯誤: {e}")

    def _on_release(self, key):
        """按鍵釋放處理"""
        try:
            # 檢查是否是 Ctrl 鍵
            if key == keyboard.Key.ctrl or key == keyboard.Key.ctrl_l or key == keyboard.Key.ctrl_r:
                self.ctrl_pressed = False

            # 檢查是否是 Space 鍵
            if key == keyboard.Key.space:
                self.space_pressed = False

        except AttributeError:
            pass
        except Exception as e:
            logger.error(f"按鍵釋放處理錯誤: {e}")

    def _trigger_callback(self):
        """觸發回調"""
        if self.callback:
            # 在新線程中執行回調，避免阻塞監聽器
            threading.Thread(target=self.callback, daemon=True).start()
            logger.info("快捷鍵被觸發: Ctrl+Space")

    def set_callback(self, callback):
        """設置回調函數"""
        self.callback = callback
