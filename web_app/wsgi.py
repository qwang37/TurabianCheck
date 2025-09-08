#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生产环境WSGI入口文件
用于Gunicorn等WSGI服务器部署
"""

import os
import sys
from pathlib import Path

# 设置环境变量
os.environ.setdefault('FLASK_ENV', 'production')

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

from app import app, init_components

# 初始化组件
init_components()

if __name__ == "__main__":
    import os
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)