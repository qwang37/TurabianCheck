# Turabian格式校验Web应用

基于《正道福音神学院中文格式 (Turabian 第九版) 指南》的Word文档格式校验Web应用。

## 🎯 功能特性

### 核心功能
- **文档上传**：支持拖拽或点击上传.docx/.doc文件
- **实时校验**：基于Turabian第九版规范进行格式校验
- **可视化显示**：左侧3/4显示Word文档内容，右侧1/4显示错误信息
- **互动提示**：鼠标悬停显示相关错误提示
- **报告下载**：生成详细的txt格式校验报告

### 校验内容
✅ 页面布局 (纸张尺寸、边距设置)  
✅ 字体规范 (中英文字体要求)  
✅ 行距设置 (行距标准)  
✅ 段落格式 (缩进、对齐)  
✅ 标题格式 (各级标题样式)  
✅ 文档结构 (必需章节检查)  
✅ 引用格式 (引文格式)  
✅ 脚注格式 (脚注样式)

### 技术架构
- **后端**：Flask + Python-docx + Mammoth + Watchdog
- **前端**：Bootstrap 5 + Vanilla JavaScript
- **文档转换**：Word → HTML显示
- **并发支持**：多用户会话管理，支持10+用户同时使用
- **生产部署**：Gunicorn WSGI服务器

## 🚀 快速开始

### 环境要求
- Python 3.8+
- 16GB内存推荐（支持多用户并发）

### 安装步骤

1. **克隆项目**
   ```bash
   git clone <repository>
   cd TurabianCheck
   ```

2. **安装依赖**
   ```bash
   cd web_app
   bash deploy.sh
   ```

3. **启动应用**
   
   **开发模式：**
   ```bash
   python run_dev.py
   ```
   
   **生产模式：**
   ```bash
   gunicorn --config gunicorn.conf.py wsgi:app
   ```
   
   **后台运行：**
   ```bash
   nohup gunicorn --config gunicorn.conf.py wsgi:app > logs/app.log 2>&1 &
   ```

4. **访问应用**
   ```
   开发模式: http://localhost:5000
   生产模式: http://localhost:8000
   ```

## 📁 项目结构

```
web_app/
├── app.py              # 主应用文件
├── wsgi.py            # 生产环境入口
├── config.py          # 配置文件
├── requirements_web.txt # 依赖包
├── gunicorn.conf.py   # Gunicorn配置
├── deploy.sh          # 部署脚本
├── templates/
│   └── index.html     # 主页模板
├── static/
│   ├── css/main.css   # 样式文件
│   ├── js/main.js     # JavaScript
│   └── uploads/       # 上传文件目录
├── utils/
│   ├── doc_converter.py      # Word转HTML
│   └── session_manager.py    # 会话管理
└── logs/              # 日志文件
```

## 🔧 API接口

### 核心接口
- `POST /upload` - 上传Word文档
- `GET /convert/<session_id>` - 转换文档为HTML
- `GET /validate/<session_id>` - 校验文档格式
- `GET /report/<session_id>` - 生成详细报告
- `DELETE /cleanup/<session_id>` - 清理会话

### 系统接口
- `GET /status` - 系统状态信息
- `GET /` - 主页

## 📊 使用说明

### 基本流程
1. 打开网页应用
2. 拖拽或选择Word文档上传
3. 系统自动转换并显示文档内容
4. 右侧显示全局问题
5. 鼠标悬停文档查看局部问题
6. 点击下载按钮获取详细报告

### 界面说明
- **左侧 (75%)**：显示转换后的Word文档内容
- **右侧 (25%)**：分为三个区域
  - **全局问题**：文档结构、页面设置等问题
  - **位置相关问题**：随鼠标显示的局部问题
  - **统计信息**：错误、警告、提示数量

### 错误类型
- 🔴 **错误**：必须修复的格式问题
- 🟡 **警告**：建议修复的格式问题  
- 🔵 **提示**：可选修复的优化建议

## 🏗 生产部署

### Docker部署（推荐）
```bash
# 构建镜像
docker build -t turabian-checker .

# 运行容器
docker run -d -p 8000:8000 --name turabian-checker turabian-checker
```

### 直接部署
```bash
# 设置环境变量
export FLASK_ENV=production
export PORT=8000

# 启动生产服务器
gunicorn --config gunicorn.conf.py wsgi:app
```

### 性能配置
- **并发用户**：默认支持10+用户
- **文件大小限制**：16MB
- **会话超时**：1小时
- **自动清理**：每5分钟清理过期会话

## 🔧 配置说明

### 环境变量
- `FLASK_ENV`: 运行环境 (development/production)
- `PORT`: 端口号 (默认5000/8000)
- `LOG_LEVEL`: 日志级别 (DEBUG/INFO/WARNING/ERROR)
- `SECRET_KEY`: 应用密钥

### 配置文件
- `config.py`: 主要配置文件
- `gunicorn.conf.py`: Gunicorn服务器配置
- `../config/rules_config.json`: 校验规则配置

## 🐛 故障排除

### 常见问题
1. **端口被占用**：修改PORT环境变量
2. **文件上传失败**：检查uploads目录权限
3. **校验结果为空**：确认规则配置文件存在
4. **内存不足**：减少并发worker数量

### 日志文件
- `logs/app.log`: 应用日志
- `logs/gunicorn_access.log`: 访问日志
- `logs/gunicorn_error.log`: 错误日志

## 🤝 开发说明

### 开发环境
```bash
python run_dev.py  # 启动开发服务器，支持热重载
```

### 代码结构
- **会话管理**：每个用户获得独立会话ID
- **文件安全**：临时文件自动清理
- **并发处理**：线程安全的文件操作
- **错误处理**：完整的异常捕获和日志记录

## 📄 许可证

本项目基于MIT许可证开源。

## 🙏 致谢

- 基于《正道福音神学院中文格式 (Turabian 第九版) 指南》
- 参考Chicago Manual of Style第17版
- A Manual for Writers of Research Papers, Theses, and Dissertations第9版