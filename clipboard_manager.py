"""
剪贴板和自动粘贴管理模块
"""

import pyperclip
import subprocess
import logging
from AppKit import NSPasteboard, NSStringPboardType
from ApplicationServices import (
    AXUIElementCreateSystemWide,
    AXUIElementCopyAttributeValue,
    kAXFocusedUIElementAttribute,
)
import Quartz

logger = logging.getLogger(__name__)


class ClipboardManager:
    """剪贴板管理器"""

    @staticmethod
    def copy_to_clipboard(text):
        """
        复制文本到剪贴板

        Args:
            text: 要复制的文本
        """
        try:
            pyperclip.copy(text)
            logger.info(f"已复制到剪贴板: {text[:50]}...")
        except Exception as e:
            logger.error(f"复制到剪贴板失败: {e}")

    @staticmethod
    def paste_to_current_app():
        """
        模拟 Cmd+V 粘贴到当前应用

        这个方法会：
        1. 模拟按下 Cmd+V
        2. 触发系统级别的粘贴操作
        """
        try:
            # 使用 AppleScript 模拟按键
            script = '''
            tell application "System Events"
                keystroke "v" using {command down}
            end tell
            '''
            result = subprocess.run(
                ["osascript", "-e", script],
                check=True,
                capture_output=True,
                text=True,
            )
            logger.info("已自动粘贴")
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.strip() if e.stderr else str(e)
            if "not allowed assistive access" in error_msg.lower():
                logger.error(
                    "自动粘贴失败: 缺少辅助功能权限。"
                    "请前往 系统设置 -> 隐私与安全性 -> 辅助功能，添加 Terminal"
                )
            else:
                logger.error(f"自动粘贴失败: {error_msg}")
        except Exception as e:
            logger.error(f"自动粘贴失败: {e}")

    @staticmethod
    def copy_and_paste(text):
        """
        复制文本并自动粘贴到当前光标位置

        Args:
            text: 要粘贴的文本
        """
        ClipboardManager.copy_to_clipboard(text)
        ClipboardManager.paste_to_current_app()

    @staticmethod
    def get_clipboard_text():
        """
        获取剪贴板中的文本

        Returns:
            str: 剪贴板文本
        """
        try:
            return pyperclip.paste()
        except Exception as e:
            logger.error(f"读取剪贴板失败: {e}")
            return ""

    @staticmethod
    def insert_text_via_accessibility(text):
        """
        通过辅助功能 API 插入文本（更可靠的方法）

        需要授予辅助功能权限
        """
        try:
            # 这个方法需要 macOS 辅助功能权限
            # 系统偏好设置 -> 安全性与隐私 -> 辅助功能
            logger.info(f"通过 Accessibility API 插入文本: {text[:50]}...")

            # 使用 AppleScript 插入文本
            # 这种方法不会改变剪贴板
            escaped_text = text.replace('"', '\\"').replace("\\", "\\\\")
            script = f'''
            tell application "System Events"
                keystroke "{escaped_text}"
            end tell
            '''
            subprocess.run(
                ["osascript", "-e", script],
                check=True,
                capture_output=True,
            )
            logger.info("文本插入成功")
        except Exception as e:
            logger.error(f"通过 Accessibility API 插入文本失败: {e}")
            # 回退到剪贴板方法
            ClipboardManager.copy_and_paste(text)


class HistoryManager:
    """识别历史记录管理"""

    def __init__(self, history_file=None):
        """
        初始化历史管理器

        Args:
            history_file: 历史记录文件路径
        """
        # 展开用户路径（~）并转换为绝对路径
        if history_file:
            from pathlib import Path
            self.history_file = str(Path(history_file).expanduser())
        else:
            self.history_file = None
        self.history = []

    def add_entry(self, text):
        """添加识别记录"""
        from datetime import datetime

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"[{timestamp}] {text}"

        self.history.append(entry)
        logger.info(f"添加历史记录: {text[:50]}...")

        if self.history_file:
            self._save_to_file(entry)

    def _save_to_file(self, entry):
        """保存到文件"""
        try:
            from pathlib import Path

            # 确保父目录存在
            history_path = Path(self.history_file)
            history_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.history_file, "a", encoding="utf-8") as f:
                f.write(entry + "\n")
        except Exception as e:
            logger.error(f"保存历史记录失败: {e}")

    def get_recent(self, n=10):
        """获取最近的 n 条记录"""
        return self.history[-n:]
