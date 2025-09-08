#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
会话管理器
处理用户会话、文件清理和并发访问
"""

import os
import time
import threading
import logging
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class SessionManager:
    """会话管理器"""
    
    def __init__(self, upload_folder: Path, session_timeout: int = 3600):
        self.upload_folder = Path(upload_folder)
        self.session_timeout = session_timeout
        self.sessions: Dict[str, Dict] = {}
        self.lock = threading.RLock()
        
        # 确保上传目录存在
        self.upload_folder.mkdir(parents=True, exist_ok=True)
        
        # 启动清理线程
        self.cleanup_thread = threading.Thread(target=self._cleanup_worker, daemon=True)
        self.cleanup_thread.start()
        
        logger.info(f"会话管理器初始化完成，上传目录: {upload_folder}")
    
    def create_session(self, session_id: str, filename: str) -> bool:
        """创建新会话"""
        with self.lock:
            try:
                session_data = {
                    'session_id': session_id,
                    'original_filename': filename,
                    'created_at': datetime.now(),
                    'last_accessed': datetime.now(),
                    'file_path': None,
                    'is_active': True
                }
                
                self.sessions[session_id] = session_data
                logger.info(f"创建会话: {session_id} ({filename})")
                return True
                
            except Exception as e:
                logger.error(f"创建会话失败 {session_id}: {e}")
                return False
    
    def update_session(self, session_id: str, **kwargs) -> bool:
        """更新会话信息"""
        with self.lock:
            if session_id not in self.sessions:
                return False
            
            try:
                session = self.sessions[session_id]
                session['last_accessed'] = datetime.now()
                
                for key, value in kwargs.items():
                    session[key] = value
                
                logger.debug(f"更新会话: {session_id}")
                return True
                
            except Exception as e:
                logger.error(f"更新会话失败 {session_id}: {e}")
                return False
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """获取会话信息"""
        with self.lock:
            if session_id not in self.sessions:
                return None
            
            session = self.sessions[session_id]
            
            # 检查会话是否过期
            if self._is_session_expired(session):
                self._cleanup_session(session_id)
                return None
            
            # 更新访问时间
            session['last_accessed'] = datetime.now()
            return session.copy()
    
    def get_session_file_path(self, session_id: str) -> Optional[Path]:
        """获取会话文件路径"""
        session = self.get_session(session_id)
        if not session:
            return None
        
        # 查找文件
        for ext in ['docx', 'doc']:
            file_path = self.upload_folder / f"{session_id}.{ext}"
            if file_path.exists():
                return file_path
        
        return None
    
    def cleanup_session(self, session_id: str) -> bool:
        """清理指定会话"""
        with self.lock:
            return self._cleanup_session(session_id)
    
    def _cleanup_session(self, session_id: str) -> bool:
        """内部清理会话方法"""
        try:
            # 删除会话记录
            if session_id in self.sessions:
                del self.sessions[session_id]
            
            # 删除关联文件
            for ext in ['docx', 'doc']:
                file_path = self.upload_folder / f"{session_id}.{ext}"
                if file_path.exists():
                    file_path.unlink()
                    logger.info(f"删除会话文件: {file_path}")
            
            logger.info(f"清理会话完成: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"清理会话失败 {session_id}: {e}")
            return False
    
    def _is_session_expired(self, session: Dict) -> bool:
        """检查会话是否过期"""
        last_accessed = session['last_accessed']
        expiry_time = last_accessed + timedelta(seconds=self.session_timeout)
        return datetime.now() > expiry_time
    
    def _cleanup_worker(self):
        """后台清理工作线程"""
        while True:
            try:
                time.sleep(300)  # 每5分钟清理一次
                self._cleanup_expired_sessions()
            except Exception as e:
                logger.error(f"清理工作线程出错: {e}")
    
    def _cleanup_expired_sessions(self):
        """清理过期会话"""
        with self.lock:
            expired_sessions = []
            
            # 找到过期会话
            for session_id, session in self.sessions.items():
                if self._is_session_expired(session):
                    expired_sessions.append(session_id)
            
            # 清理过期会话
            for session_id in expired_sessions:
                self._cleanup_session(session_id)
            
            if expired_sessions:
                logger.info(f"清理了 {len(expired_sessions)} 个过期会话")
    
    def get_active_sessions_count(self) -> int:
        """获取活跃会话数量"""
        with self.lock:
            return len(self.sessions)
    
    def get_sessions_info(self) -> Dict:
        """获取会话统计信息"""
        with self.lock:
            active_count = len(self.sessions)
            
            # 统计文件大小
            total_size = 0
            for session_id in self.sessions:
                file_path = self.get_session_file_path(session_id)
                if file_path and file_path.exists():
                    total_size += file_path.stat().st_size
            
            return {
                'active_sessions': active_count,
                'total_file_size_mb': round(total_size / (1024 * 1024), 2),
                'upload_folder': str(self.upload_folder)
            }

class FileManager:
    """文件管理器，处理文件操作的线程安全"""
    
    def __init__(self, upload_folder: Path):
        self.upload_folder = Path(upload_folder)
        self.file_locks = {}
        self.lock = threading.RLock()
    
    def get_file_lock(self, session_id: str) -> threading.Lock:
        """获取文件锁"""
        with self.lock:
            if session_id not in self.file_locks:
                self.file_locks[session_id] = threading.Lock()
            return self.file_locks[session_id]
    
    def save_file(self, file_obj, session_id: str, extension: str) -> Path:
        """线程安全地保存文件"""
        file_lock = self.get_file_lock(session_id)
        
        with file_lock:
            file_path = self.upload_folder / f"{session_id}.{extension}"
            file_obj.save(str(file_path))
            return file_path
    
    def delete_file(self, session_id: str) -> bool:
        """线程安全地删除文件"""
        file_lock = self.get_file_lock(session_id)
        
        with file_lock:
            success = True
            for ext in ['docx', 'doc']:
                file_path = self.upload_folder / f"{session_id}.{ext}"
                if file_path.exists():
                    try:
                        file_path.unlink()
                    except Exception as e:
                        logger.error(f"删除文件失败 {file_path}: {e}")
                        success = False
            
            # 清理文件锁
            with self.lock:
                if session_id in self.file_locks:
                    del self.file_locks[session_id]
            
            return success

# 全局实例
session_manager = None
file_manager = None

def init_managers(upload_folder: Path, session_timeout: int = 3600):
    """初始化管理器"""
    global session_manager, file_manager
    
    session_manager = SessionManager(upload_folder, session_timeout)
    file_manager = FileManager(upload_folder)
    
    logger.info("会话和文件管理器初始化完成")