"""
录音悬浮窗模块
使用 PyObjC 创建悬浮在所有窗口之上的录音状态窗口
"""

import logging
from AppKit import (
    NSWindow,
    NSView,
    NSColor,
    NSMakeRect,
    NSBorderlessWindowMask,
    NSFloatingWindowLevel,
    NSBackingStoreBuffered,
    NSApp,
    NSTextField,
    NSProgressIndicator,
    NSProgressIndicatorStyleBar,
    NSFont,
    NSTextAlignmentCenter,
)
from Foundation import NSTimer, NSRunLoop, NSDefaultRunLoopMode
import objc

logger = logging.getLogger(__name__)


class FloatingRecordingWindow:
    """录音悬浮窗"""

    def __init__(self, width=300, height=80):
        """
        初始化悬浮窗

        Args:
            width: 窗口宽度
            height: 窗口高度
        """
        self.width = width
        self.height = height
        self.window = None
        self.status_label = None
        self.timer_label = None
        self.progress_bar = None
        self.update_timer = None
        self.start_time = None
        self.max_duration = 30  # 最大录音时长（秒）

        logger.info("悬浮窗初始化")

    def create_window(self):
        """创建窗口"""
        if self.window:
            logger.warning("窗口已存在")
            return

        # 获取屏幕尺寸
        from AppKit import NSScreen

        screen = NSScreen.mainScreen()
        screen_frame = screen.frame()

        # 计算窗口位置（屏幕中央偏下）
        x = (screen_frame.size.width - self.width) / 2
        y = screen_frame.size.height * 0.3  # 距离底部 30%

        window_rect = NSMakeRect(x, y, self.width, self.height)

        # 创建无边框窗口
        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            window_rect,
            NSBorderlessWindowMask,  # 无边框
            NSBackingStoreBuffered,
            False,
        )

        # 设置窗口属性
        self.window.setLevel_(NSFloatingWindowLevel)  # 悬浮在所有窗口之上
        self.window.setOpaque_(False)  # 透明背景
        self.window.setBackgroundColor_(
            NSColor.colorWithCalibratedRed_green_blue_alpha_(
                0.1, 0.1, 0.1, 0.9  # 深灰色半透明背景
            )
        )
        self.window.setHasShadow_(True)  # 显示阴影
        self.window.setMovableByWindowBackground_(True)  # 可拖动

        # 创建内容视图
        content_view = self.window.contentView()

        # 状态标签（顶部）
        self.status_label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(10, self.height - 35, self.width - 20, 25)
        )
        self.status_label.setStringValue_("🎤 正在录音...")
        self.status_label.setBezeled_(False)
        self.status_label.setDrawsBackground_(False)
        self.status_label.setEditable_(False)
        self.status_label.setSelectable_(False)
        self.status_label.setAlignment_(NSTextAlignmentCenter)
        self.status_label.setFont_(NSFont.systemFontOfSize_(16))
        self.status_label.setTextColor_(NSColor.whiteColor())
        content_view.addSubview_(self.status_label)

        # 计时器标签（中部）
        self.timer_label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(10, self.height - 55, self.width - 20, 20)
        )
        self.timer_label.setStringValue_("00:00")
        self.timer_label.setBezeled_(False)
        self.timer_label.setDrawsBackground_(False)
        self.timer_label.setEditable_(False)
        self.timer_label.setSelectable_(False)
        self.timer_label.setAlignment_(NSTextAlignmentCenter)
        self.timer_label.setFont_(NSFont.monospacedDigitSystemFontOfSize_weight_(14, 0))
        self.timer_label.setTextColor_(
            NSColor.colorWithCalibratedRed_green_blue_alpha_(
                0.8, 0.8, 0.8, 1.0  # 浅灰色
            )
        )
        content_view.addSubview_(self.timer_label)

        # 进度条（底部）
        self.progress_bar = NSProgressIndicator.alloc().initWithFrame_(
            NSMakeRect(20, 15, self.width - 40, 10)
        )
        self.progress_bar.setStyle_(NSProgressIndicatorStyleBar)
        self.progress_bar.setIndeterminate_(False)
        self.progress_bar.setMinValue_(0)
        self.progress_bar.setMaxValue_(100)
        self.progress_bar.setDoubleValue_(0)
        content_view.addSubview_(self.progress_bar)

        logger.info("悬浮窗创建完成")

    def show(self, max_duration=30):
        """
        显示窗口并开始计时

        Args:
            max_duration: 最大录音时长（秒）
        """
        if not self.window:
            self.create_window()

        self.max_duration = max_duration
        self.window.makeKeyAndOrderFront_(None)

        # 开始计时
        import time

        self.start_time = time.time()

        # 启动定时器（每 0.1 秒更新一次）
        self.update_timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.1, self, objc.selector(self.update_display, signature=b"v@:"), None, True
        )

        NSRunLoop.currentRunLoop().addTimer_forMode_(
            self.update_timer, NSDefaultRunLoopMode
        )

        logger.info("悬浮窗已显示")

    def hide(self):
        """隐藏窗口"""
        if self.update_timer:
            self.update_timer.invalidate()
            self.update_timer = None

        if self.window:
            self.window.orderOut_(None)

        logger.info("悬浮窗已隐藏")

    def update_display(self):
        """更新显示内容"""
        import time

        if not self.start_time:
            return

        # 计算已录音时长
        elapsed = time.time() - self.start_time

        # 更新计时器
        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)
        self.timer_label.setStringValue_(f"{minutes:02d}:{seconds:02d}")

        # 更新进度条
        progress = min(100, (elapsed / self.max_duration) * 100)
        self.progress_bar.setDoubleValue_(progress)

        # 如果接近最大时长，改变颜色提示
        if elapsed >= self.max_duration * 0.9:
            # 红色警告
            self.status_label.setTextColor_(
                NSColor.colorWithCalibratedRed_green_blue_alpha_(
                    1.0, 0.3, 0.3, 1.0
                )
            )
            self.status_label.setStringValue_("⚠️ 即将达到最大时长")

    def set_status(self, status_text, color="white"):
        """
        设置状态文本

        Args:
            status_text: 状态文本
            color: 颜色（white, red, green, yellow）
        """
        if not self.status_label:
            return

        self.status_label.setStringValue_(status_text)

        # 设置颜色
        color_map = {
            "white": NSColor.whiteColor(),
            "red": NSColor.colorWithCalibratedRed_green_blue_alpha_(
                1.0, 0.3, 0.3, 1.0
            ),
            "green": NSColor.colorWithCalibratedRed_green_blue_alpha_(
                0.3, 1.0, 0.3, 1.0
            ),
            "yellow": NSColor.colorWithCalibratedRed_green_blue_alpha_(
                1.0, 1.0, 0.3, 1.0
            ),
        }

        if color in color_map:
            self.status_label.setTextColor_(color_map[color])

    def destroy(self):
        """销毁窗口"""
        self.hide()

        if self.window:
            self.window.close()
            self.window = None

        logger.info("悬浮窗已销毁")


# 全局单例
_floating_window = None


def get_floating_window():
    """获取悬浮窗单例"""
    global _floating_window
    if _floating_window is None:
        _floating_window = FloatingRecordingWindow()
    return _floating_window
