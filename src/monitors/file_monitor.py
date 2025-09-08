#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件监控器
监控指定目录中的Word文件变化，当有新文件添加或现有文件修改时触发校验
"""

import logging
import threading
import time
from pathlib import Path
from typing import Callable, List, Optional

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler, FileSystemEvent
except ImportError:
    raise ImportError("请安装watchdog库: pip install watchdog")

logger = logging.getLogger(__name__)

class WordFileHandler(FileSystemEventHandler):
    """Word文件事件处理器"""
    
    def __init__(self, callback: Callable[[Path], None]):
        super().__init__()
        self.callback = callback
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 支持的文件扩展名
        self.supported_extensions = {'.docx', '.doc'}
        
        # 要忽略的临时文件模式
        self.ignore_patterns = [
            '~$',  # Word临时文件前缀
            '.tmp', '.temp',  # 临时文件扩展名
            '~lock.',  # 锁定文件
        ]
        
        # 用于避免重复处理的文件记录
        self._processing_files = set()
        self._lock = threading.Lock()
    
    def on_created(self, event: FileSystemEvent):
        """文件创建事件"""
        if not event.is_directory:
            self._handle_file_event(Path(event.src_path), "created")
    
    def on_modified(self, event: FileSystemEvent):
        """文件修改事件"""
        if not event.is_directory:
            self._handle_file_event(Path(event.src_path), "modified")
    
    def on_moved(self, event: FileSystemEvent):
        """文件移动事件"""
        if not event.is_directory:
            self._handle_file_event(Path(event.dest_path), "moved")
    
    def _handle_file_event(self, file_path: Path, event_type: str):
        """处理文件事件"""
        try:
            # 检查是否为支持的Word文件
            if not self._is_supported_file(file_path):
                return
            
            # 检查是否为要忽略的文件
            if self._should_ignore_file(file_path):
                return
            
            # 避免重复处理同一文件
            with self._lock:
                file_key = str(file_path)
                if file_key in self._processing_files:
                    return
                self._processing_files.add(file_key)
            
            try:
                # 等待文件写入完成（对于大文件很重要）
                self._wait_for_file_stable(file_path)
                
                self.logger.info(f"检测到Word文件{event_type}: {file_path}")
                
                # 调用回调函数
                self.callback(file_path)
                
            finally:
                # 清理处理记录
                with self._lock:
                    self._processing_files.discard(file_key)
                    
        except Exception as e:
            self.logger.error(f"处理文件事件时出错 {file_path}: {e}")
    
    def _is_supported_file(self, file_path: Path) -> bool:
        """检查是否为支持的文件类型"""
        return file_path.suffix.lower() in self.supported_extensions
    
    def _should_ignore_file(self, file_path: Path) -> bool:
        """检查是否应该忽略该文件"""
        filename = file_path.name.lower()
        
        # 检查忽略模式
        for pattern in self.ignore_patterns:
            if pattern in filename:
                return True
        
        # 检查隐藏文件
        if filename.startswith('.'):
            return True
        
        return False
    
    def _wait_for_file_stable(self, file_path: Path, timeout: float = 2.0):
        """等待文件稳定（写入完成）"""
        if not file_path.exists():
            return
        
        last_size = 0
        stable_count = 0
        max_stable_count = 3
        check_interval = 0.5
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                current_size = file_path.stat().st_size
                
                if current_size == last_size:
                    stable_count += 1
                    if stable_count >= max_stable_count:
                        break
                else:
                    stable_count = 0
                    last_size = current_size
                
                time.sleep(check_interval)
                
            except (OSError, IOError):
                # 文件可能正在被写入，继续等待
                time.sleep(check_interval)
                continue
        
        # 额外等待一小段时间确保文件完全释放
        time.sleep(0.2)

class FileMonitor:
    """文件监控器主类"""
    
    def __init__(self, watch_dir: Path, callback: Callable[[Path], None]):
        self.watch_dir = Path(watch_dir)
        self.callback = callback
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 创建监控目录（如果不存在）
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化监控器
        self.observer = Observer()
        self.event_handler = WordFileHandler(callback)
        self._is_running = False
        
        self.logger.info(f"文件监控器初始化完成，监控目录: {self.watch_dir}")
    
    def start(self, recursive: bool = True, check_existing: bool = True):
        """
        启动文件监控
        
        Args:
            recursive: 是否递归监控子目录
            check_existing: 是否检查已存在的文件
        """
        if self._is_running:
            self.logger.warning("文件监控器已在运行中")
            return
        
        try:
            # 设置监控
            self.observer.schedule(
                self.event_handler,
                str(self.watch_dir),
                recursive=recursive
            )
            
            # 启动监控
            self.observer.start()
            self._is_running = True
            
            self.logger.info(f"文件监控已启动，监控目录: {self.watch_dir}")
            
            # 检查已存在的文件
            if check_existing:
                self._check_existing_files()
                
        except Exception as e:
            self.logger.error(f"启动文件监控时出错: {e}")
            raise
    
    def stop(self):
        """停止文件监控"""
        if not self._is_running:
            return
        
        try:
            self.observer.stop()
            self.observer.join(timeout=5.0)  # 最多等待5秒
            self._is_running = False
            self.logger.info("文件监控已停止")
            
        except Exception as e:
            self.logger.error(f"停止文件监控时出错: {e}")
    
    def is_running(self) -> bool:
        """检查监控是否在运行"""
        return self._is_running and self.observer.is_alive()
    
    def _check_existing_files(self):
        """检查已存在的Word文件"""
        self.logger.info("检查已存在的Word文件...")
        
        try:
            word_files = []
            
            # 查找所有Word文件
            for ext in ['*.docx', '*.doc']:
                word_files.extend(self.watch_dir.glob(ext))
                # 如果需要递归搜索
                word_files.extend(self.watch_dir.glob(f'**/{ext}'))
            
            # 过滤重复和临时文件
            unique_files = set()
            for file_path in word_files:
                if (not self.event_handler._should_ignore_file(file_path) and 
                    str(file_path) not in unique_files):
                    unique_files.add(str(file_path))
            
            if unique_files:
                self.logger.info(f"发现 {len(unique_files)} 个已存在的Word文件")
                
                # 处理每个文件
                for file_path_str in sorted(unique_files):
                    file_path = Path(file_path_str)
                    try:
                        self.logger.info(f"处理已存在的文件: {file_path}")
                        self.callback(file_path)
                    except Exception as e:
                        self.logger.error(f"处理已存在文件时出错 {file_path}: {e}")
            else:
                self.logger.info("未发现已存在的Word文件")
                
        except Exception as e:
            self.logger.error(f"检查已存在文件时出错: {e}")
    
    def get_monitored_directory(self) -> Path:
        """获取被监控的目录"""
        return self.watch_dir
    
    def list_supported_extensions(self) -> List[str]:
        """获取支持的文件扩展名列表"""
        return list(self.event_handler.supported_extensions)
    
    def __enter__(self):
        """上下文管理器入口"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.stop()