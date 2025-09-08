#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
开发环境启动脚本
"""

import os
import sys
from pathlib import Path

# Add parent directory to Python path
sys.path.append(str(Path(__file__).parent.parent))

# 设置开发环境变量
os.environ['FLASK_ENV'] = 'development'
os.environ['FLASK_DEBUG'] = '1'
os.environ['PORT'] = '8000'
os.environ['PYTHONPATH'] = f"{Path(__file__).parent.parent}:{Path(__file__).parent.parent / 'venv' / 'lib' / 'python3.13' / 'site-packages'}"

from app import app, init_components

if __name__ == '__main__':
    print("Starting Turabian Format Checker Web Application...")
    print("Server will be available at: http://127.0.0.1:8000")
    print("Press CTRL+C to quit")
    print()
    
    # 初始化组件
    init_components()
    
    # 启动开发服务器
    app.run(
        host='127.0.0.1',
        port=8000,
        debug=True,
        threaded=True,
        use_reloader=True
    )