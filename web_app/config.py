#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web应用配置文件
"""

import os
from pathlib import Path

class Config:
    """基础配置"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'turabian-checker-2025-secret-key'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    
    # 文件上传配置
    UPLOAD_FOLDER = Path(__file__).parent / 'static' / 'uploads'
    ALLOWED_EXTENSIONS = {'docx', 'doc'}
    
    # 会话配置
    SESSION_TIMEOUT = 3600  # 1小时
    CLEANUP_INTERVAL = 300  # 5分钟清理一次过期文件
    
    # 日志配置
    LOG_LEVEL = os.environ.get('LOG_LEVEL') or 'INFO'
    LOG_FILE = os.environ.get('LOG_FILE') or 'logs/app.log'
    
    # 系统配置
    RULES_CONFIG_PATH = Path(__file__).parent.parent / 'config'

class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    HOST = '127.0.0.1'
    PORT = int(os.environ.get('PORT', 8000))
    THREADED = True

class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    HOST = '0.0.0.0'
    PORT = int(os.environ.get('PORT', 8000))
    
    # 生产环境使用更强的密钥
    SECRET_KEY = os.environ.get('SECRET_KEY') or os.urandom(24).hex()
    
    # 更严格的安全设置
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

class TestingConfig(Config):
    """测试环境配置"""
    TESTING = True
    DEBUG = True
    
# 根据环境变量选择配置
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

def get_config():
    """获取当前配置"""
    env = os.environ.get('FLASK_ENV', 'development')
    return config.get(env, config['default'])