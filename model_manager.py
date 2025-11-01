"""
模型管理和下载模块
优化 Whisper 模型的下载体验，支持进度显示和断点续传
"""

import os
import logging
import hashlib
from pathlib import Path
import urllib.request
import urllib.error
import threading

logger = logging.getLogger(__name__)


class ModelManager:
    """Whisper 模型管理器"""

    # Whisper 模型信息
    MODELS = {
        "tiny": {
            "size_mb": 39,
            "url": "https://openaipublic.azureedge.net/main/whisper/models/65147644a518d12f04e32d6f3b26facc3f8dd46e5390956a9424a650c0ce22b9/tiny.pt",
            "checksum": "65147644a518d12f04e32d6f3b26facc3f8dd46e5390956a9424a650c0ce22b9",
            "description": "最小最快，适合实时场景",
        },
        "base": {
            "size_mb": 74,
            "url": "https://openaipublic.azureedge.net/main/whisper/models/ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205f891f668f8b0e6c6326e34e/base.pt",
            "checksum": "ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205f891f668f8b0e6c6326e34e",
            "description": "快速，准确度一般",
        },
        "small": {
            "size_mb": 244,
            "url": "https://openaipublic.azureedge.net/main/whisper/models/9ecf779972d90ba49c06d968637d720dd632c55bbf19d441fb42bf17a411e794/small.pt",
            "checksum": "9ecf779972d90ba49c06d968637d720dd632c55bbf19d441fb42bf17a411e794",
            "description": "平衡速度和准确度",
        },
        "medium": {
            "size_mb": 769,
            "url": "https://openaipublic.azureedge.net/main/whisper/models/345ae4da62f9b3d59415adc60127b97c714f32e89e936602e85993674d08dcb1/medium.pt",
            "checksum": "345ae4da62f9b3d59415adc60127b97c714f32e89e936602e85993674d08dcb1",
            "description": "推荐，准确度高",
        },
        "large": {
            "size_mb": 1550,
            "url": "https://openaipublic.azureedge.net/main/whisper/models/e4b87e7e0bf463eb8e6956e646f1e277e901512310def2c24bf0e11bd3c28e9a/large-v3.pt",
            "checksum": "e4b87e7e0bf463eb8e6956e646f1e277e901512310def2c24bf0e11bd3c28e9a",
            "description": "最准确，速度较慢",
        },
    }

    def __init__(self):
        """初始化模型管理器"""
        # Whisper 模型默认缓存目录
        self.cache_dir = Path.home() / ".cache" / "whisper"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.download_progress_callback = None
        self.download_complete_callback = None
        self.download_error_callback = None

        logger.info(f"模型缓存目录: {self.cache_dir}")

    def is_model_downloaded(self, model_size):
        """
        检查模型是否已下载

        Args:
            model_size: 模型大小

        Returns:
            bool: 是否已下载
        """
        if model_size not in self.MODELS:
            return False

        model_path = self._get_model_path(model_size)
        return model_path.exists()

    def get_model_path(self, model_size):
        """
        获取模型文件路径

        Args:
            model_size: 模型大小

        Returns:
            Path: 模型文件路径
        """
        return self._get_model_path(model_size)

    def _get_model_path(self, model_size):
        """内部方法：获取模型路径"""
        return self.cache_dir / f"{model_size}.pt"

    def get_model_info(self, model_size):
        """
        获取模型信息

        Args:
            model_size: 模型大小

        Returns:
            dict: 模型信息
        """
        if model_size not in self.MODELS:
            return None

        info = self.MODELS[model_size].copy()
        info["downloaded"] = self.is_model_downloaded(model_size)
        info["path"] = self._get_model_path(model_size)

        return info

    def download_model(
        self,
        model_size,
        progress_callback=None,
        complete_callback=None,
        error_callback=None,
    ):
        """
        下载模型（在后台线程）

        Args:
            model_size: 模型大小
            progress_callback: 进度回调 (bytes_downloaded, total_bytes, percentage)
            complete_callback: 完成回调 (model_path)
            error_callback: 错误回调 (error_message)
        """
        if model_size not in self.MODELS:
            if error_callback:
                error_callback(f"未知的模型大小: {model_size}")
            return

        # 检查是否已下载
        if self.is_model_downloaded(model_size):
            logger.info(f"模型 {model_size} 已存在，跳过下载")
            if complete_callback:
                complete_callback(self._get_model_path(model_size))
            return

        # 保存回调
        self.download_progress_callback = progress_callback
        self.download_complete_callback = complete_callback
        self.download_error_callback = error_callback

        # 在后台线程下载
        thread = threading.Thread(
            target=self._download_worker, args=(model_size,), daemon=True
        )
        thread.start()

    def _download_worker(self, model_size):
        """下载工作线程"""
        try:
            model_info = self.MODELS[model_size]
            url = model_info["url"]
            model_path = self._get_model_path(model_size)
            temp_path = model_path.with_suffix(".tmp")

            logger.info(f"开始下载模型: {model_size} from {url}")

            # 检查是否有未完成的下载（断点续传）
            start_byte = 0
            if temp_path.exists():
                start_byte = temp_path.stat().st_size
                logger.info(f"检测到未完成的下载，从 {start_byte} 字节继续")

            # 创建请求
            req = urllib.request.Request(url)
            if start_byte > 0:
                req.add_header("Range", f"bytes={start_byte}-")

            # 发起请求
            with urllib.request.urlopen(req, timeout=30) as response:
                # 获取文件总大小
                if start_byte > 0:
                    total_size = int(response.headers.get("Content-Range", "0").split("/")[-1])
                else:
                    total_size = int(response.headers.get("Content-Length", 0))

                # 打开文件准备写入
                mode = "ab" if start_byte > 0 else "wb"
                with open(temp_path, mode) as f:
                    downloaded = start_byte
                    chunk_size = 8192  # 8KB

                    while True:
                        chunk = response.read(chunk_size)
                        if not chunk:
                            break

                        f.write(chunk)
                        downloaded += len(chunk)

                        # 回调进度
                        if self.download_progress_callback:
                            percentage = (
                                (downloaded / total_size * 100) if total_size > 0 else 0
                            )
                            self.download_progress_callback(
                                downloaded, total_size, percentage
                            )

            # 下载完成，重命名文件
            temp_path.rename(model_path)
            logger.info(f"✓ 模型下载完成: {model_path}")

            # 回调完成
            if self.download_complete_callback:
                self.download_complete_callback(model_path)

        except urllib.error.HTTPError as e:
            error_msg = f"HTTP 错误: {e.code} - {e.reason}"
            logger.error(error_msg)
            if self.download_error_callback:
                self.download_error_callback(error_msg)

        except urllib.error.URLError as e:
            error_msg = f"网络错误: {e.reason}"
            logger.error(error_msg)
            if self.download_error_callback:
                self.download_error_callback(error_msg)

        except Exception as e:
            error_msg = f"下载失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            if self.download_error_callback:
                self.download_error_callback(error_msg)

    def get_all_models_status(self):
        """
        获取所有模型的状态

        Returns:
            dict: 模型状态字典
        """
        status = {}
        for model_size in self.MODELS.keys():
            status[model_size] = self.get_model_info(model_size)

        return status

    def delete_model(self, model_size):
        """
        删除模型文件

        Args:
            model_size: 模型大小

        Returns:
            bool: 是否删除成功
        """
        try:
            model_path = self._get_model_path(model_size)
            if model_path.exists():
                model_path.unlink()
                logger.info(f"✓ 模型已删除: {model_size}")
                return True
            else:
                logger.warning(f"模型不存在: {model_size}")
                return False

        except Exception as e:
            logger.error(f"删除模型失败: {e}")
            return False

    def get_cache_size(self):
        """
        获取缓存目录大小

        Returns:
            int: 字节数
        """
        total_size = 0
        for model_path in self.cache_dir.glob("*.pt"):
            total_size += model_path.stat().st_size

        return total_size

    def format_size(self, size_bytes):
        """
        格式化文件大小

        Args:
            size_bytes: 字节数

        Returns:
            str: 格式化后的大小
        """
        for unit in ["B", "KB", "MB", "GB"]:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0

        return f"{size_bytes:.1f} TB"


# 全局单例
_model_manager = None


def get_model_manager():
    """获取模型管理器单例"""
    global _model_manager
    if _model_manager is None:
        _model_manager = ModelManager()
    return _model_manager
