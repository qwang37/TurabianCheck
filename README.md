# TurabianCheck - Turabian格式校验系统

🎓 专业的学术文档Turabian格式校验工具，支持Word文档上传和实时格式检查。

## ✨ 功能特点

- 📄 **Word文档支持** - 支持.docx格式文档上传
- 🔍 **智能格式校验** - 自动检测Turabian格式规范问题
- 📝 **实时预览** - 在线文档预览和错误高亮显示
- 🎯 **精确定位** - 点击段落快速定位格式问题
- 📊 **详细报告** - 生成完整的格式校验报告
- 🌐 **Web界面** - 现代化的响应式Web界面
- ☁️ **云端部署** - 支持Azure Container Apps部署

## 🚀 快速开始

### 本地开发

1. **克隆项目**
   ```bash
   git clone https://github.com/yourusername/TurabianCheck.git
   cd TurabianCheck
   ```

2. **创建虚拟环境**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # 或
   venv\Scripts\activate     # Windows
   ```

3. **安装依赖**
   ```bash
   pip install -r web_app/requirements_web.txt
   ```

4. **运行应用**
   ```bash
   cd web_app
   python run_dev.py
   ```

5. **访问应用**
   打开浏览器访问 http://localhost:5000

### Docker部署

```bash
docker build -f web_app/Dockerfile -t turabian-checker .
docker run -p 8000:8000 turabian-checker
```

## 🏗️ 项目结构

```
TurabianCheck/
├── README.md                 # 项目说明
├── web_app/                  # Web应用主目录
│   ├── app.py               # Flask主应用
│   ├── config.py            # 配置文件
│   ├── requirements_web.txt # Python依赖
│   ├── Dockerfile           # Docker配置
│   ├── gunicorn.conf.py     # Gunicorn配置
│   ├── utils/               # 工具模块
│   │   ├── doc_converter.py # 文档转换
│   │   └── session_manager.py # 会话管理
│   ├── static/              # 静态资源
│   │   ├── css/            # 样式文件
│   │   └── js/             # JavaScript文件
│   └── templates/           # HTML模板
│       ├── index.html      # 主页
│       └── document.html   # 文档预览页
├── src/                     # 核心校验模块
│   ├── turabian_checker.py # 主校验逻辑
│   ├── rules/              # 格式规则
│   └── utils/              # 工具函数
├── config/                  # 配置文件
└── azure/                   # Azure部署脚本
    ├── bicep/              # Infrastructure as Code
    └── deploy-cloud-build.sh # 部署脚本
```

## 🔧 核心技术

- **后端**: Python Flask
- **前端**: HTML5, CSS3, JavaScript
- **文档处理**: python-docx, mammoth
- **容器化**: Docker
- **云平台**: Azure Container Apps
- **Web服务器**: Gunicorn

## 📋 Turabian格式校验规则

系统检查以下格式要求：

### 文档结构
- ✅ 标题页格式
- ✅ 页码设置
- ✅ 章节标题层级

### 引用格式
- ✅ 脚注格式规范
- ✅ 参考文献格式
- ✅ 引用标点符号

### 文本格式
- ✅ 字体和字号
- ✅ 行距和段落间距
- ✅ 页边距设置

## 🌐 在线部署

### Azure Container Apps

使用提供的部署脚本一键部署到Azure：

```bash
chmod +x azure/deploy-cloud-build.sh
./azure/deploy-cloud-build.sh
```

### 环境变量配置

```bash
FLASK_ENV=production
PORT=8000
PYTHONPATH=/app:/app/src
```

## 📖 API文档

### 上传文档
```
POST /upload
Content-Type: multipart/form-data
```

### 获取校验结果
```
GET /check/<session_id>
Response: JSON格式的校验结果
```

### 文档预览
```
GET /document/<session_id>
Response: HTML格式的文档预览页面
```

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📝 更新日志

### v1.2.0 (2025-01-09)
- ✨ 新增点击式段落选择功能
- 🐛 修复文件名显示问题
- 🎨 优化用户界面交互体验
- 🔧 完善Azure部署脚本

### v1.1.0 (2024-12-15)
- 🚀 支持Azure Container Apps部署
- 📱 响应式界面设计
- ⚡ 性能优化和错误处理改进

### v1.0.0 (2024-11-01)
- 🎉 首次发布
- 📄 支持Word文档格式校验
- 🌐 Web界面实现

## 📄 许可证

本项目采用 MIT 许可证。查看 [LICENSE](LICENSE) 文件了解更多信息。

## 👨‍💻 作者

**Bill Wang** - [GitHub](https://github.com/yourusername)

## 🙏 致谢

- Turabian写作指南
- Flask框架社区
- Azure云服务平台

---

⭐ 如果这个项目对您有帮助，请给我们一个星标！