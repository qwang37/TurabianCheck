#!/bin/bash

# Turabian格式校验Web应用部署脚本

echo "=== Turabian格式校验Web应用部署脚本 ==="

# 检查Python版本
echo "检查Python版本..."
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3"
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "Python版本: $PYTHON_VERSION"

# 创建必要的目录
echo "创建必要的目录..."
mkdir -p logs
mkdir -p static/uploads
mkdir -p ../config

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

echo "激活虚拟环境并安装依赖..."
source venv/bin/activate

# 升级pip
pip install --upgrade pip

# 安装依赖
pip install -r requirements_web.txt

# 检查配置文件
if [ ! -f "../config/rules_config.json" ]; then
    echo "错误: 未找到规则配置文件 ../config/rules_config.json"
    echo "请确保已正确设置项目结构"
    exit 1
fi

# 设置环境变量
export FLASK_ENV=production
export PORT=${PORT:-8000}

echo "环境准备完成！"
echo ""
echo "启动选项："
echo "1. 开发模式: python run_dev.py"
echo "2. 生产模式: gunicorn --config gunicorn.conf.py wsgi:app"
echo "3. 后台运行: nohup gunicorn --config gunicorn.conf.py wsgi:app > logs/app.log 2>&1 &"
echo ""
echo "系统状态检查: curl http://localhost:\$PORT/status"
echo "主页访问: http://localhost:\$PORT"