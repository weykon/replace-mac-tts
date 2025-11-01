"""
全局快捷键管理模块
使用 Quartz 事件监听实现全局快捷键
"""

import logging
from Quartz import (
    CGEventMaskBit,
    CGEventTapCreate,
    CFMachPortCreateRunLoopSource,
    CFRunLoopAddSource,
    CFRunLoopGetCurrent,
    kCGSessionEventTap,
    kCGHeadInsertEventTap,
    kCGEventTapOptionDefault,
    kCGEventKeyDown,
    kCGEventKeyUp,
    kCGEventFlagsChanged,
    CGEventGetFlags,
    CGEventGetIntegerValueField,
    kCGKeyboardEventKeycode,
    kCFRunLoopCommonModes,
)
from AppKit import NSEvent
import threading

logger = logging.getLogger(__name__)


class HotkeyManager:
    """全局快捷键管理器"""

    # macOS 按键代码映射
    KEY_CODES = {
        "space": 49,
        "return": 36,
        "tab": 48,
        "delete": 51,
        "escape": 53,
        "f1": 122,
        "f2": 120,
        "f3": 99,
        "f4": 118,
        "f5": 96,
        "f6": 97,
        "f7": 98,
        "f8": 100,
        "f9": 101,
        "f10": 109,
        "f11": 103,
        "f12": 111,
    }

    # 修饰键掩码
    CMD_MASK = 1 << 20  # Command
    SHIFT_MASK = 1 << 17  # Shift
    OPTION_MASK = 1 << 19  # Option/Alt
    CTRL_MASK = 1 << 18  # Control

    def __init__(self):
        """初始化快捷键管理器"""
        self.hotkeys = {}
        self.event_tap = None
        self.run_loop_source = None
        self.is_monitoring = False
        self.key_states = {}  # 跟踪按键状态

        logger.info("快捷键管理器初始化")

    def register(self, modifiers, key, callback, on_release=False):
        """
        注册全局快捷键

        Args:
            modifiers: 修饰键列表，如 ["cmd", "shift"]
            key: 主按键，如 "space"
            callback: 回调函数
            on_release: 是否在按键释放时触发（默认按下触发）

        Returns:
            str: 快捷键 ID
        """
        # 构建快捷键 ID
        hotkey_id = self._build_hotkey_id(modifiers, key)

        # 转换为掩码和按键代码
        modifier_mask = self._get_modifier_mask(modifiers)
        key_code = self._get_key_code(key)

        self.hotkeys[hotkey_id] = {
            "modifiers": modifiers,
            "key": key,
            "modifier_mask": modifier_mask,
            "key_code": key_code,
            "callback": callback,
            "on_release": on_release,
        }

        logger.info(
            f"注册快捷键: {'+'.join(modifiers)}+{key} (code={key_code})"
        )

        return hotkey_id

    def unregister(self, hotkey_id):
        """注销快捷键"""
        if hotkey_id in self.hotkeys:
            del self.hotkeys[hotkey_id]
            logger.info(f"注销快捷键: {hotkey_id}")

    def start_monitoring(self):
        """开始监听全局快捷键"""
        if self.is_monitoring:
            logger.warning("快捷键监听已启动")
            return

        logger.info("启动全局快捷键监听...")

        try:
            # 创建事件监听
            # 监听按键按下、释放和修饰键变化
            event_mask = (
                CGEventMaskBit(kCGEventKeyDown)
                | CGEventMaskBit(kCGEventKeyUp)
                | CGEventMaskBit(kCGEventFlagsChanged)
            )

            # 创建事件 tap
            self.event_tap = CGEventTapCreate(
                kCGSessionEventTap,  # Session 级别
                kCGHeadInsertEventTap,  # 插入到事件流头部
                kCGEventTapOptionDefault,  # 默认选项
                event_mask,  # 监听的事件类型
                self._event_callback,  # 回调函数
                None,  # 用户数据
            )

            if not self.event_tap:
                logger.error("创建事件 tap 失败，可能缺少辅助功能权限")
                return False

            # 创建 run loop source
            self.run_loop_source = CFMachPortCreateRunLoopSource(
                None, self.event_tap, 0
            )

            # 添加到当前 run loop
            CFRunLoopAddSource(
                CFRunLoopGetCurrent(),
                self.run_loop_source,
                kCFRunLoopCommonModes,
            )

            # 启用事件 tap
            from Quartz import CGEventTapEnable

            CGEventTapEnable(self.event_tap, True)

            self.is_monitoring = True
            logger.info("✓ 全局快捷键监听已启动")
            return True

        except Exception as e:
            logger.error(f"启动快捷键监听失败: {e}", exc_info=True)
            return False

    def stop_monitoring(self):
        """停止监听全局快捷键"""
        if not self.is_monitoring:
            return

        logger.info("停止全局快捷键监听")

        if self.event_tap:
            from Quartz import CGEventTapEnable

            CGEventTapEnable(self.event_tap, False)

        if self.run_loop_source:
            from Quartz import CFRunLoopRemoveSource

            CFRunLoopRemoveSource(
                CFRunLoopGetCurrent(),
                self.run_loop_source,
                kCFRunLoopCommonModes,
            )

        self.is_monitoring = False
        logger.info("✓ 快捷键监听已停止")

    def _event_callback(self, proxy, event_type, event, refcon):
        """
        事件回调函数

        Args:
            proxy: 代理
            event_type: 事件类型
            event: 事件对象
            refcon: 引用数据

        Returns:
            event: 返回事件（允许继续传播）
        """
        try:
            # 获取按键代码
            key_code = CGEventGetIntegerValueField(
                event, kCGKeyboardEventKeycode
            )

            # 获取修饰键状态
            flags = CGEventGetFlags(event)

            # 检查是否匹配注册的快捷键
            for hotkey_id, hotkey_info in self.hotkeys.items():
                if self._is_hotkey_match(
                    key_code, flags, hotkey_info, event_type
                ):
                    # 执行回调
                    callback = hotkey_info["callback"]
                    threading.Thread(target=callback, daemon=True).start()

                    logger.debug(f"触发快捷键: {hotkey_id}")

        except Exception as e:
            logger.error(f"处理快捷键事件时出错: {e}")

        # 返回事件，允许其他应用接收
        return event

    def _is_hotkey_match(self, key_code, flags, hotkey_info, event_type):
        """
        检查按键是否匹配快捷键

        Args:
            key_code: 按键代码
            flags: 修饰键标志
            hotkey_info: 快捷键信息
            event_type: 事件类型

        Returns:
            bool: 是否匹配
        """
        # 检查事件类型
        if hotkey_info["on_release"]:
            if event_type != kCGEventKeyUp:
                return False
        else:
            if event_type != kCGEventKeyDown:
                return False

        # 检查按键代码
        if key_code != hotkey_info["key_code"]:
            return False

        # 检查修饰键
        expected_mask = hotkey_info["modifier_mask"]

        # 提取当前的修饰键
        current_mask = 0
        if flags & self.CMD_MASK:
            current_mask |= self.CMD_MASK
        if flags & self.SHIFT_MASK:
            current_mask |= self.SHIFT_MASK
        if flags & self.OPTION_MASK:
            current_mask |= self.OPTION_MASK
        if flags & self.CTRL_MASK:
            current_mask |= self.CTRL_MASK

        # 修饰键必须完全匹配
        return current_mask == expected_mask

    def _build_hotkey_id(self, modifiers, key):
        """构建快捷键 ID"""
        return "+".join(sorted(modifiers)) + "+" + key

    def _get_modifier_mask(self, modifiers):
        """获取修饰键掩码"""
        mask = 0
        for mod in modifiers:
            mod = mod.lower()
            if mod in ["cmd", "command"]:
                mask |= self.CMD_MASK
            elif mod in ["shift"]:
                mask |= self.SHIFT_MASK
            elif mod in ["option", "alt"]:
                mask |= self.OPTION_MASK
            elif mod in ["ctrl", "control"]:
                mask |= self.CTRL_MASK
        return mask

    def _get_key_code(self, key):
        """获取按键代码"""
        key = key.lower()
        if key in self.KEY_CODES:
            return self.KEY_CODES[key]
        else:
            # 如果不在映射表中，尝试解析为数字
            try:
                return int(key)
            except ValueError:
                logger.warning(f"未知的按键: {key}，使用默认值 49 (space)")
                return 49  # 默认为空格键


# 全局单例
_hotkey_manager = None


def get_hotkey_manager():
    """获取全局快捷键管理器单例"""
    global _hotkey_manager
    if _hotkey_manager is None:
        _hotkey_manager = HotkeyManager()
    return _hotkey_manager
