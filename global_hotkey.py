"""
全局快捷键管理器
支持在任何应用中触发录音
"""

from pynput import keyboard
import threading
import logging

logger = logging.getLogger(__name__)


class GlobalHotkey:
    """全局快捷键管理器"""

    def __init__(self, hotkey_combo=None, callback=None):
        """
        初始化全局快捷键

        Args:
            hotkey_combo: 快捷键组合，例如 '<cmd>+<shift>+space'
            callback: 触发时的回调函数
        """
        self.hotkey_combo = hotkey_combo or '<cmd>+<shift>+space'
        self.callback = callback
        self.listener = None
        self.is_running = False

    def start(self):
        """启动快捷键监听"""
        if self.is_running:
            logger.warning("快捷键监听已在运行")
            return

        try:
            # 创建全局快捷键监听器
            self.listener = keyboard.GlobalHotKeys({
                self.hotkey_combo: self._on_hotkey_pressed
            })

            # 在后台线程启动
            self.listener.start()
            self.is_running = True

            logger.info(f"全局快捷键已启动: {self.hotkey_combo}")
            logger.info("⚠️  需要辅助功能权限：系统设置 -> 隐私与安全性 -> 辅助功能")

        except Exception as e:
            logger.error(f"快捷键启动失败: {e}")
            raise

    def stop(self):
        """停止快捷键监听"""
        if self.listener:
            self.listener.stop()
            self.is_running = False
            logger.info("全局快捷键已停止")

    def _on_hotkey_pressed(self):
        """快捷键被按下时的处理"""
        if self.callback:
            # 在新线程中执行回调，避免阻塞监听器
            threading.Thread(target=self.callback, daemon=True).start()

    def set_callback(self, callback):
        """设置回调函数"""
        self.callback = callback
