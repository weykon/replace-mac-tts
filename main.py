#!/usr/bin/env python3
"""
Replace macOS TTS - 粤语语音输入工具
macOS 菜单栏应用主程序
"""

import sys

# 添加顶层异常捕获
try:
    import rumps
    import yaml
    import logging
    import threading
    import tempfile
    import os
    from pathlib import Path

    # 根据环境变量选择 STT 引擎
    # 如果设置了 USE_SIMPLE=1，使用 faster-whisper 版本
    if os.environ.get("USE_SIMPLE") == "1":
        from stt_engine_simple import STTEngine
    else:
        from stt_engine import STTEngine

    from audio_recorder import AudioRecorder
    from clipboard_manager import ClipboardManager, HistoryManager
    from hotkey_manager import get_hotkey_manager
    from floating_window import get_floating_window
    from model_manager import get_model_manager
except Exception as e:
    with open("import_error.log", "w") as f:
        import traceback
        f.write(f"Import error: {e}\n")
        f.write(traceback.format_exc())
    print(f"Import error: {e}")
    sys.exit(1)

# 配置日志 - 只使用StreamHandler避免文件权限问题
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class VoiceInputApp(rumps.App):
    """语音输入菜单栏应用"""

    def __init__(self):
        super(VoiceInputApp, self).__init__(
            "🎤",  # 使用麦克风 emoji 作为菜单栏图标
            icon=None,  # 可以添加自定义图标文件路径
            quit_button="退出",
        )

        # 加载配置
        self.config = self.load_config()

        # 初始化组件
        self.stt_engine = None
        self.audio_recorder = None
        self.clipboard_manager = ClipboardManager()
        self.history_manager = HistoryManager(
            self.config["output"].get("history_file")
        )

        # 录音状态
        self.is_recording = False
        self.recording_thread = None

        # 初始化快捷键管理器
        self.hotkey_manager = get_hotkey_manager()
        self.hotkey_registered = False

        # 初始化悬浮窗
        self.floating_window = get_floating_window()

        # 初始化模型管理器
        self.model_manager = get_model_manager()

        # 当前语言
        self.current_language = self.config["model"].get("language", "zh")

        # 初始化菜单
        self.menu = [
            rumps.MenuItem("开始录音", callback=self.toggle_recording),
            rumps.MenuItem("快捷键: Cmd+Shift+Space", callback=None),
            rumps.separator,
            self._create_language_menu(),
            rumps.MenuItem("模型管理", callback=self.show_model_manager),
            rumps.separator,
            rumps.MenuItem("查看历史", callback=self.show_history),
            rumps.MenuItem("设置", callback=self.show_settings),
            rumps.separator,
        ]

        logger.info("应用初始化完成")

        # 延迟加载模型（避免启动时间过长）
        self.lazy_init()

    def _create_language_menu(self):
        """创建语言切换菜单"""
        language_menu = rumps.MenuItem("语言")

        # 语言映射
        self.language_map = {
            "zh": "中文（粤语/普通话）",
            "en": "English",
            "ja": "日本語",
            "ko": "한국어",
            "es": "Español",
            "fr": "Français",
        }

        # 创建子菜单项
        for lang_code, lang_name in self.language_map.items():
            is_current = lang_code == self.current_language
            menu_item = rumps.MenuItem(
                f"{'✓ ' if is_current else ''}{lang_name}",
                callback=lambda sender, code=lang_code: self.switch_language(code),
            )
            language_menu.add(menu_item)

        return language_menu

    def _show_first_time_setup(self, default_model_size):
        """
        显示首次设置向导

        Args:
            default_model_size: 默认模型大小
        """
        # 获取所有模型信息
        models_status = self.model_manager.get_all_models_status()

        # 构建模型选择信息
        model_choices = []
        for size, info in models_status.items():
            status = "✓ 已下载" if info["downloaded"] else "需要下载"
            model_choices.append(
                f"{size.upper()}: {info['size_mb']}MB - {info['description']} ({status})"
            )

        # 显示欢迎对话框
        welcome_message = f"""
欢迎使用语音输入工具！

首次使用需要下载 Whisper 语音识别模型。

当前配置的模型: {default_model_size.upper()}
大小: {models_status[default_model_size]['size_mb']}MB

可选模型:
{''.join([f'• {choice}' for choice in model_choices])}

点击"确定"开始下载，或点击"取消"选择其他模型。
        """

        response = rumps.alert(
            "首次设置",
            welcome_message,
            ok="开始下载",
            cancel="选择模型",
        )

        if response == 1:  # 点击了"开始下载"
            self._download_model_with_progress(default_model_size)
        else:  # 点击了"选择模型"
            self._show_model_selector()

    def _show_model_selector(self):
        """显示模型选择器"""
        models_status = self.model_manager.get_all_models_status()

        # 构建选项列表
        options = []
        for size in ["tiny", "base", "small", "medium", "large"]:
            info = models_status[size]
            status = "✓" if info["downloaded"] else "○"
            options.append(f"{status} {size.upper()} ({info['size_mb']}MB) - {info['description']}")

        # 显示选择对话框（使用 rumps.Window 来获取用户输入）
        message = "请选择要使用的模型:\n\n" + "\n".join([f"{i+1}. {opt}" for i, opt in enumerate(options)])

        window = rumps.Window(
            message=message,
            title="选择模型",
            default_text="3",  # 默认选择 small (索引3)
            ok="确定",
            cancel="取消",
            dimensions=(400, 200),
        )

        response = window.run()

        if response.clicked:
            try:
                choice = int(response.text) - 1
                model_sizes = ["tiny", "base", "small", "medium", "large"]
                if 0 <= choice < len(model_sizes):
                    selected_model = model_sizes[choice]
                    self.config["model"]["size"] = selected_model
                    self._download_model_with_progress(selected_model)
                else:
                    rumps.alert("错误", "无效的选择")
            except ValueError:
                rumps.alert("错误", "请输入数字 1-5")

    def _download_model_with_progress(self, model_size):
        """
        下载模型并显示进度

        Args:
            model_size: 模型大小
        """
        if self.model_manager.is_model_downloaded(model_size):
            logger.info(f"模型 {model_size} 已存在")
            # 直接加载模型
            self._load_model_after_download(model_size)
            return

        logger.info(f"开始下载模型: {model_size}")

        # 显示开始下载通知
        rumps.notification(
            "开始下载",
            f"正在下载 {model_size.upper()} 模型",
            f"大小: {self.model_manager.MODELS[model_size]['size_mb']}MB",
            sound=False,
        )

        # 定义回调函数
        def progress_callback(downloaded, total, percentage):
            """进度回调"""
            logger.info(
                f"下载进度: {self.model_manager.format_size(downloaded)} / "
                f"{self.model_manager.format_size(total)} ({percentage:.1f}%)"
            )

        def complete_callback(model_path):
            """完成回调"""
            logger.info(f"✓ 模型下载完成: {model_path}")
            rumps.notification(
                "下载完成",
                f"{model_size.upper()} 模型下载成功",
                "正在加载模型...",
                sound=False,
            )

            # 加载模型
            self._load_model_after_download(model_size)

        def error_callback(error_msg):
            """错误回调"""
            logger.error(f"✗ 下载失败: {error_msg}")
            rumps.alert(
                "下载失败",
                f"无法下载模型: {error_msg}\n\n"
                f"请检查网络连接后重试，或选择其他模型。",
            )

        # 开始下载
        self.model_manager.download_model(
            model_size,
            progress_callback=progress_callback,
            complete_callback=complete_callback,
            error_callback=error_callback,
        )

    def _load_model_after_download(self, model_size):
        """
        下载完成后加载模型

        Args:
            model_size: 模型大小
        """
        try:
            rumps.notification(
                "正在加载",
                f"加载 {model_size.upper()} 模型",
                "请稍候...",
                sound=False,
            )

            # 初始化 STT 引擎
            model_config = self.config["model"]
            self.stt_engine = STTEngine(
                model_size=model_size,
                language=model_config["language"],
                fp16=model_config["fp16"],
            )
            self.stt_engine.load_model()

            # 初始化音频录制器
            audio_config = self.config["audio"]
            self.audio_recorder = AudioRecorder(
                sample_rate=audio_config["sample_rate"],
                channels=audio_config["channels"],
                max_duration=audio_config["max_duration"],
                silence_threshold=audio_config["silence_threshold"],
                silence_duration=audio_config["silence_duration"],
            )

            # 注册全局快捷键
            self._setup_hotkeys()

            rumps.notification(
                "语音输入",
                "准备就绪",
                "可以开始使用语音输入功能\n按 Cmd+Shift+Space 快速开始",
                sound=False,
            )
            logger.info("所有组件初始化完成")

        except Exception as e:
            logger.error(f"组件初始化失败: {e}")
            rumps.notification(
                "语音输入", "初始化失败", f"错误: {e}", sound=True
            )

    def load_config(self):
        """加载配置文件"""
        # 优先使用环境变量指定的配置文件
        import os
        config_file = os.environ.get("CONFIG_FILE", "config.yaml")
        config_path = Path(__file__).parent / config_file

        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            logger.info(f"配置文件加载成功: {config_file}")
            return config
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            # 返回默认配置
            return self.get_default_config()

    def get_default_config(self):
        """获取默认配置"""
        return {
            "model": {"size": "medium", "language": "zh", "fp16": True},
            "audio": {
                "sample_rate": 16000,
                "channels": 1,
                "max_duration": 30,
                "silence_threshold": 0.01,
                "silence_duration": 2.0,
            },
            "output": {
                "auto_paste": True,
                "copy_to_clipboard": True,
                "save_history": True,
                "history_file": None,
            },
            "ui": {
                "show_notifications": True,
                "show_recording_window": True,
            },
        }

    def lazy_init(self):
        """延迟初始化（使用 rumps.Timer 在主线程调度）"""

        @rumps.timer(1)  # 1秒后执行一次
        def init_once(sender):
            sender.stop()  # 只执行一次，立即停止定时器
            self._init_components()

        # 启动定时器，将在主线程的事件循环中执行
        init_once.start()

    def _init_components(self):
        """在主线程中初始化组件"""
        def load_model_in_thread():
            """在后台线程加载模型（非UI操作）"""
            try:
                model_config = self.config["model"]
                model_size = model_config["size"]

                # 检查模型是否已下载
                if not self.model_manager.is_model_downloaded(model_size):
                    logger.info(f"模型 {model_size} 未下载，需要首次设置")
                    # 使用 Timer 在主线程显示对话框
                    self._schedule_first_setup(model_size)
                    return

                logger.info(f"开始加载模型: {model_size}")

                # 初始化 STT 引擎（CPU 密集操作，适合后台线程）
                self.stt_engine = STTEngine(
                    model_size=model_config["size"],
                    language=model_config["language"],
                    fp16=model_config["fp16"],
                )
                self.stt_engine.load_model()

                # 初始化音频录制器
                audio_config = self.config["audio"]
                self.audio_recorder = AudioRecorder(
                    sample_rate=audio_config["sample_rate"],
                    channels=audio_config["channels"],
                    max_duration=audio_config["max_duration"],
                    silence_threshold=audio_config["silence_threshold"],
                    silence_duration=audio_config["silence_duration"],
                )

                # 注册全局快捷键
                self._setup_hotkeys()

                logger.info("所有组件初始化完成")

                # 使用 Timer 在主线程显示通知
                @rumps.timer(0.1)
                def show_ready(s):
                    s.stop()
                    rumps.notification(
                        "语音输入",
                        "准备就绪",
                        "可以开始使用语音输入功能\n按 Cmd+Shift+Space 快速开始",
                        sound=False,
                    )
                show_ready.start()

            except Exception as e:
                logger.error(f"组件初始化失败: {e}", exc_info=True)
                # 使用 Timer 在主线程显示错误通知
                @rumps.timer(0.1)
                def show_error(s):
                    s.stop()
                    rumps.notification(
                        "语音输入", "初始化失败", f"错误: {e}", sound=True
                    )
                show_error.start()

        # 显示加载通知（在主线程）
        rumps.notification(
            "语音输入",
            "正在加载",
            "正在加载语音识别模型，请稍候...",
            sound=False,
        )

        # 在后台线程加载模型
        thread = threading.Thread(target=load_model_in_thread, daemon=True)
        thread.start()

    def _schedule_first_setup(self, model_size):
        """在主线程调度首次设置向导"""
        @rumps.timer(0.1)
        def show_setup(sender):
            sender.stop()
            self._show_first_time_setup(model_size)
        show_setup.start()

    def _setup_hotkeys(self):
        """设置全局快捷键"""
        try:
            logger.info("注册全局快捷键...")

            # 读取配置中的快捷键设置
            hotkey_config = self.config.get("hotkey", {})
            modifiers = hotkey_config.get("modifiers", ["cmd", "shift"])
            key = hotkey_config.get("key", "space")

            # 注册快捷键
            hotkey_id = self.hotkey_manager.register(
                modifiers=modifiers,
                key=key,
                callback=self.on_hotkey_pressed,
                on_release=False,
            )

            # 启动监听
            success = self.hotkey_manager.start_monitoring()

            if success:
                self.hotkey_registered = True
                logger.info(f"✓ 快捷键已注册: {'+'.join(modifiers)}+{key}")
            else:
                logger.warning(
                    "快捷键注册失败，可能缺少辅助功能权限。"
                    "请前往 系统设置 -> 隐私与安全性 -> 辅助功能 添加权限"
                )
                rumps.notification(
                    "权限不足",
                    "无法启用全局快捷键",
                    "需要授予辅助功能权限",
                    sound=False,
                )

        except Exception as e:
            logger.error(f"设置快捷键失败: {e}", exc_info=True)

    def on_hotkey_pressed(self):
        """快捷键被按下时的回调"""
        logger.info("全局快捷键被触发")

        # 切换录音状态
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def switch_language(self, lang_code):
        """
        切换识别语言

        Args:
            lang_code: 语言代码（如 zh, en, ja 等）
        """
        if self.stt_engine is None:
            rumps.alert("请等待", "模型正在加载中，请稍候...")
            return

        if lang_code == self.current_language:
            logger.info(f"已经是 {lang_code} 语言")
            return

        logger.info(f"切换语言: {self.current_language} -> {lang_code}")
        self.current_language = lang_code

        # 更新 STT 引擎语言设置
        self.stt_engine.language = lang_code

        # 更新配置
        self.config["model"]["language"] = lang_code

        # 更新菜单项
        self._update_language_menu()

        # 显示通知
        lang_name = self.language_map.get(lang_code, lang_code)
        rumps.notification(
            "语言已切换", f"当前语言: {lang_name}", "下次录音将使用新语言", sound=False
        )

    def _update_language_menu(self):
        """更新语言菜单的选中状态"""
        language_menu = self.menu["语言"]

        # 清空并重建子菜单
        # 注意：这里需要重新获取菜单项
        for lang_code, lang_name in self.language_map.items():
            is_current = lang_code == self.current_language
            menu_title = f"{'✓ ' if is_current else ''}{lang_name}"

            # 查找并更新菜单项
            for item in language_menu.values():
                if lang_name in item.title:
                    item.title = menu_title
                    break

    def toggle_recording(self, sender):
        """切换录音状态"""
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self):
        """开始录音"""
        if self.stt_engine is None or self.audio_recorder is None:
            rumps.alert("请等待", "模型正在加载中，请稍候...")
            return

        if self.is_recording:
            logger.warning("已在录音中")
            return

        logger.info("开始录音")
        self.is_recording = True

        # 更新菜单项
        self.menu["开始录音"].title = "停止录音 (录音中...)"

        # 显示悬浮窗
        if self.config["ui"]["show_recording_window"]:
            max_duration = self.config["audio"]["max_duration"]
            self.floating_window.show(max_duration=max_duration)

        # 显示通知（可选，有悬浮窗时可以不显示）
        elif self.config["ui"]["show_notifications"]:
            rumps.notification(
                "语音输入", "正在录音", "开始说话...", sound=False
            )

        # 在后台线程录音
        self.recording_thread = threading.Thread(
            target=self._recording_worker, daemon=True
        )
        self.recording_thread.start()

    def stop_recording(self):
        """停止录音"""
        if not self.is_recording:
            return

        logger.info("停止录音")
        self.is_recording = False

        # 隐藏悬浮窗
        if self.config["ui"]["show_recording_window"]:
            self.floating_window.hide()

        # 更新菜单项
        self.menu["开始录音"].title = "开始录音"

    def _recording_worker(self):
        """录音工作线程"""
        try:
            # 录音（带静音检测）
            audio_data = self.audio_recorder.record_with_silence_detection()

            if audio_data is None or len(audio_data) == 0:
                # 更新悬浮窗状态
                if self.config["ui"]["show_recording_window"]:
                    self.floating_window.set_status("❌ 录音失败", "red")
                    import time

                    time.sleep(1)
                    self.floating_window.hide()
                else:
                    rumps.alert("录音失败", "没有录制到音频数据")

                self.is_recording = False
                return

            # 更新悬浮窗状态：正在识别
            if self.config["ui"]["show_recording_window"]:
                self.floating_window.set_status("🔄 正在识别...", "yellow")

            # 显示处理通知（如果没有悬浮窗）
            elif self.config["ui"]["show_notifications"]:
                rumps.notification(
                    "语音输入", "正在识别", "正在转换语音为文字...", sound=False
                )

            # 语音识别
            text = self.stt_engine.transcribe_numpy(
                audio_data.flatten(),
                sample_rate=self.audio_recorder.sample_rate,
            )

            if not text:
                # 更新悬浮窗状态
                if self.config["ui"]["show_recording_window"]:
                    self.floating_window.set_status("❌ 识别失败", "red")
                    import time

                    time.sleep(1)
                    self.floating_window.hide()
                else:
                    rumps.alert("识别失败", "未能识别到文字内容")

                self.is_recording = False
                return

            logger.info(f"识别结果: {text}")

            # 更新悬浮窗状态：识别成功
            if self.config["ui"]["show_recording_window"]:
                self.floating_window.set_status("✅ 识别成功", "green")

            # 保存历史
            if self.config["output"]["save_history"]:
                self.history_manager.add_entry(text)

            # 复制到剪贴板
            if self.config["output"]["copy_to_clipboard"]:
                self.clipboard_manager.copy_to_clipboard(text)

            # 自动粘贴
            if self.config["output"]["auto_paste"]:
                self.clipboard_manager.paste_to_current_app()

            # 显示完成通知（如果没有悬浮窗）
            if not self.config["ui"]["show_recording_window"] and self.config["ui"][
                "show_notifications"
            ]:
                rumps.notification(
                    "识别完成", text[:50], "已插入到光标位置", sound=False
                )

            # 悬浮窗延迟隐藏（显示成功状态 1 秒）
            if self.config["ui"]["show_recording_window"]:
                import time

                time.sleep(1)
                self.floating_window.hide()

        except Exception as e:
            logger.error(f"录音处理失败: {e}", exc_info=True)

            # 更新悬浮窗状态
            if self.config["ui"]["show_recording_window"]:
                self.floating_window.set_status(f"❌ 错误: {str(e)[:20]}", "red")
                import time

                time.sleep(2)
                self.floating_window.hide()
            else:
                rumps.alert("处理失败", f"错误: {e}")

        finally:
            self.is_recording = False
            self.menu["开始录音"].title = "开始录音"
            # 确保悬浮窗被隐藏
            if self.config["ui"]["show_recording_window"]:
                self.floating_window.hide()

    def show_history(self, sender):
        """显示识别历史"""
        recent = self.history_manager.get_recent(10)
        if not recent:
            rumps.alert("历史记录", "暂无识别历史")
            return

        history_text = "\n\n".join(recent)
        window = rumps.Window(
            message=history_text,
            title="最近识别历史（最多 10 条）",
            ok="关闭",
            cancel=None,
            dimensions=(400, 300),
        )
        window.run()

    def show_settings(self, sender):
        """显示设置对话框"""
        hotkey_config = self.config.get("hotkey", {})
        modifiers = hotkey_config.get("modifiers", ["cmd", "shift"])
        key = hotkey_config.get("key", "space")
        hotkey_str = "+".join([m.capitalize() for m in modifiers]) + "+" + key.capitalize()

        settings_info = f"""
当前配置：

模型大小: {self.config['model']['size']}
语言: {self.config['model']['language']}
全局快捷键: {hotkey_str}
快捷键状态: {'✓ 已启用' if self.hotkey_registered else '✗ 未启用（需要权限）'}
自动粘贴: {'开启' if self.config['output']['auto_paste'] else '关闭'}
保存历史: {'开启' if self.config['output']['save_history'] else '关闭'}

要修改设置，请编辑 config.yaml 文件，然后重启应用。
        """
        rumps.alert("设置", settings_info)

    def show_model_manager(self, sender):
        """显示模型管理界面"""
        models_status = self.model_manager.get_all_models_status()

        # 构建模型状态信息
        model_info_lines = []
        for size, info in models_status.items():
            status_icon = "✓" if info["downloaded"] else "○"
            current_marker = " (当前)" if size == self.config["model"]["size"] else ""
            model_info_lines.append(
                f"{status_icon} {size.upper()}{current_marker}: {info['size_mb']}MB - {info['description']}"
            )

        cache_size = self.model_manager.get_cache_size()
        cache_size_str = self.model_manager.format_size(cache_size)

        model_manager_info = f"""
模型管理

已下载的模型:
{chr(10).join(model_info_lines)}

缓存大小: {cache_size_str}

提示:
• 点击"下载模型"可以预下载其他模型
• 点击"清理缓存"删除未使用的模型
• 切换模型后重启应用生效
        """

        # 显示对话框
        response = rumps.alert(
            "模型管理",
            model_manager_info,
            ok="关闭",
            cancel="下载模型",
        )

        if response == 0:  # 点击了"下载模型"
            self._show_model_selector()

    @rumps.quit_application
    def quit_application(self, _):
        """退出应用时的清理工作"""
        logger.info("退出应用，清理资源...")

        # 停止快捷键监听
        if self.hotkey_registered:
            self.hotkey_manager.stop_monitoring()

        # 停止录音（如果正在录音）
        if self.is_recording:
            self.stop_recording()

        logger.info("应用已退出")
        rumps.quit_application()


def main():
    """主函数"""
    try:
        logger.info("启动语音输入应用")

        # 创建并运行应用
        app = VoiceInputApp()

        logger.info("应用实例创建成功，启动事件循环...")
        app.run()

    except KeyboardInterrupt:
        logger.info("用户中断应用")
    except Exception as e:
        logger.error(f"应用启动失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
