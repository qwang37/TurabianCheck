#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Turabian格式校验Web应用
"""

import os
import sys
import uuid
import logging
import tempfile
from pathlib import Path
from datetime import datetime

from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import time

# 添加父目录到Python路径以导入现有模块
sys.path.append(str(Path(__file__).parent.parent))

from src.checker.document_parser import DocumentParser
from src.checker.rule_engine import RuleEngine, ValidationIssue
from src.checker.report_generator import ReportGenerator
from utils.doc_converter import WordToHtmlConverter
from utils.session_manager import init_managers, session_manager, file_manager
from config import get_config

# 添加python-docx导入用于检查封面页
try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None

# 获取配置
config_class = get_config()

# 配置日志
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=getattr(logging, config_class.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config_class.LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Flask应用配置
app = Flask(__name__)
app.config.from_object(config_class)

# 启用CORS
CORS(app)

# 确保目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(log_dir, exist_ok=True)

# 全局对象
parser = None
rule_engine = None
converter = None

def allowed_file(filename):
    """检查文件扩展名是否被允许"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def check_cover_page(file_path: Path, doc_info) -> ValidationIssue:
    """
    检查文档是否缺少封面页
    通过分析第一页内容来判断是否像封面页
    """
    try:
        if not DocxDocument:
            logger.warning("python-docx未安装，跳过封面页检查")
            return None
            
        # 打开Word文档
        doc = DocxDocument(str(file_path))
        
        # 获取前几段内容进行分析
        first_page_text = []
        paragraph_count = 0
        
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if text:  # 只收集非空段落
                first_page_text.append(text)
                paragraph_count += 1
                
                # 只分析前10段，足够判断是否是封面页
                if paragraph_count >= 10:
                    break
        
        # 如果没有足够的文本内容，可能缺少封面页
        if paragraph_count < 2:
            return create_cover_page_issue("文档内容过少，可能缺少封面页")
        
        # 分析前几段文本，看是否符合封面页特征
        all_text = ' '.join(first_page_text[:5]).lower()  # 分析前5段
        
        # 封面页通常包含的关键词
        title_indicators = ['title', '标题', 'paper', 'thesis', 'dissertation', 'research', 'study']
        author_indicators = ['by', 'author', '作者', 'name']
        academic_indicators = ['university', 'college', 'department', 'course', 'class', 'professor', 'instructor', 
                             '大学', '学院', '专业', '课程', '教授', '老师']
        date_indicators = ['20', '19', 'date', '日期', 'month', 'year']
        
        # 检查是否存在封面页特征
        has_title_like = any(indicator in all_text for indicator in title_indicators)
        has_author_like = any(indicator in all_text for indicator in author_indicators)
        has_academic_like = any(indicator in all_text for indicator in academic_indicators)
        has_date_like = any(indicator in all_text for indicator in date_indicators)
        
        # 检查第一段是否看起来像正文开始
        first_text = first_page_text[0].lower() if first_page_text else ""
        
        # 正文开始的特征（通常不应该在封面页出现）
        body_text_indicators = [
            'introduction', 'background', 'abstract', 'summary', 'chapter', 'section',
            '引言', '背景', '摘要', '总结', '章节', '第一章', '第一节',
            'this paper', 'this research', 'this study', 'the purpose of',
            '本文', '本研究', '本论文', '研究目的'
        ]
        
        starts_with_body = any(indicator in first_text for indicator in body_text_indicators)
        
        # 判断逻辑：
        # 1. 如果第一段就像正文开始，很可能缺少封面页
        # 2. 如果前几段缺少封面页的基本要素（标题、作者、学校等），可能缺少封面页
        
        if starts_with_body:
            return create_cover_page_issue("文档直接从正文开始，缺少封面页")
            
        # 计算封面页特征得分
        cover_score = 0
        if has_title_like: cover_score += 1
        if has_author_like: cover_score += 1  
        if has_academic_like: cover_score += 1
        if has_date_like: cover_score += 1
        
        # 如果封面页特征得分过低，认为可能缺少封面页
        if cover_score < 2:
            return create_cover_page_issue("第一页缺少封面页的基本要素（标题、作者、学校、日期等）")
            
        # 通过所有检查，认为有封面页
        return None
        
    except Exception as e:
        logger.error(f"检查封面页时出错: {e}")
        return None

def create_cover_page_issue(description: str) -> ValidationIssue:
    """创建缺少封面页的校验问题"""
    issue = ValidationIssue(
        rule_id="COVER_PAGE_001",
        severity="error", 
        category="structure",
        title="缺少封面页",
        description=description,
        location="段落 1",
        expected="文档应该以封面页开始，包含标题、作者、学校、课程等信息",
        actual="文档直接从正文开始或第一页不符合封面页格式",
        suggestion="请在文档开头添加标准的封面页，包括论文标题、作者姓名、学校名称、课程信息、提交日期等必要信息"
    )
    # 手动添加paragraph_index属性（指向第一段）
    issue.paragraph_index = 1
    return issue

def get_file_version(filename):
    """获取文件版本号（基于修改时间）"""
    try:
        file_path = Path(app.static_folder) / filename
        if file_path.exists():
            return str(int(file_path.stat().st_mtime))
        else:
            # 如果文件不存在，使用当前时间戳
            return str(int(time.time()))
    except:
        return str(int(time.time()))

def versioned_url_for(endpoint, **values):
    """生成带版本号的静态文件URL"""
    if endpoint == 'static' and 'filename' in values:
        filename = values['filename']
        version = get_file_version(filename)
        return f"/static/{filename}?v={version}"
    return ""

# 在开发模式下禁用缓存
@app.after_request
def after_request(response):
    """在开发模式下添加no-cache头"""
    if app.debug or os.environ.get('FLASK_ENV') == 'development':
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response

# 注册模板函数
@app.template_global()
def versioned_static(filename):
    """模板中使用的静态文件版本控制函数"""
    return versioned_url_for('static', filename=filename)

def init_components():
    """初始化系统组件"""
    global parser, rule_engine, converter
    
    try:
        # 初始化会话管理器
        init_managers(
            app.config['UPLOAD_FOLDER'], 
            app.config.get('SESSION_TIMEOUT', 3600)
        )
        
        # 初始化文档解析器
        parser = DocumentParser()
        
        # 初始化规则引擎
        rule_engine = RuleEngine(app.config['RULES_CONFIG_PATH'])
        
        # 初始化转换器
        converter = WordToHtmlConverter()
        
        logger.info("系统组件初始化完成")
        
    except Exception as e:
        logger.error(f"初始化组件时出错: {e}")
        raise

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/document/<session_id>')
def show_document(session_id):
    """显示文档页面"""
    try:
        # 直接导入session_manager
        from utils.session_manager import session_manager
        
        # 获取会话信息
        session_info = session_manager.get_session(session_id)
        
        # 如果会话不存在，尝试通过文件检查是否可以重建会话
        if not session_info:
            # 检查上传文件夹中是否存在对应的文件
            upload_folder = Path(app.config['UPLOAD_FOLDER'])
            possible_files = list(upload_folder.glob(f"{session_id}.*"))
            
            if possible_files:
                # 找到文件，重建会话信息
                file_path = possible_files[0]
                # 使用更有意义的文件名，包含原始扩展名
                original_filename = f"上传的文档{file_path.suffix}"
                
                # 重新创建会话
                session_manager.create_session(session_id, original_filename)
                session_info = session_manager.get_session(session_id)
                
                logger.info(f"重建会话: {session_id} -> {original_filename}")
            
            if not session_info:
                return render_template('index.html'), 404
            
        # 获取文件信息
        file_path = session_manager.get_session_file_path(session_id)
        if not file_path or not os.path.exists(file_path):
            return render_template('index.html'), 404
            
        # 获取文件大小
        file_size = os.path.getsize(file_path)
        file_size_mb = round(file_size / (1024 * 1024), 2)
        file_size_str = f"{file_size_mb}MB"
        
        # 转换文档到HTML
        try:
            document_html = converter.convert_to_html(file_path)
        except Exception as e:
            logger.error(f"文档转换失败: {e}")
            document_html = "<p>文档转换失败，请重新上传。</p>"
        
        return render_template('document.html', 
                             session_id=session_id,
                             filename=session_info['original_filename'],
                             file_size=file_size_str,
                             document_html=document_html)
        
    except Exception as e:
        logger.error(f"显示文档页面错误: {e}")
        return render_template('index.html'), 500

@app.route('/status')
def system_status():
    """系统状态信息"""
    try:
        if session_manager is not None:
            sessions_info = session_manager.get_sessions_info()
            status = {
                'system': 'running',
                'active_sessions': sessions_info['active_sessions'],
                'total_file_size_mb': sessions_info['total_file_size_mb'],
                'timestamp': datetime.now().isoformat()
            }
        else:
            status = {
                'system': 'running',
                'active_sessions': 0,
                'total_file_size_mb': 0,
                'timestamp': datetime.now().isoformat(),
                'note': 'session_manager not initialized'
            }
        
        return jsonify(status)
        
    except Exception as e:
        logger.error(f"获取系统状态错误: {e}")
        return jsonify({
            'system': 'running',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 200

def ensure_components_initialized():
    """确保所有组件已初始化"""
    global parser, rule_engine, converter
    from utils.session_manager import session_manager, file_manager, init_managers
    
    if session_manager is None or file_manager is None:
        logger.warning("重新初始化会话管理器...")
        init_managers(
            app.config['UPLOAD_FOLDER'], 
            app.config.get('SESSION_TIMEOUT', 3600)
        )
    
    if parser is None:
        logger.warning("重新初始化文档解析器...")
        parser = DocumentParser()
    
    if rule_engine is None:
        logger.warning("重新初始化规则引擎...")
        rule_engine = RuleEngine(app.config['RULES_CONFIG_PATH'])
    
    if converter is None:
        logger.warning("重新初始化转换器...")
        converter = WordToHtmlConverter()

@app.route('/upload', methods=['POST'])
def upload_file():
    """处理文件上传"""
    try:
        # 直接导入session_manager
        from utils.session_manager import session_manager, file_manager
        
        if 'file' not in request.files:
            return jsonify({'error': '没有选择文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': '不支持的文件格式，请上传.docx或.doc文件'}), 400
        
        # 生成唯一的会话ID
        session_id = str(uuid.uuid4())
        filename = secure_filename(file.filename)
        file_ext = filename.rsplit('.', 1)[1].lower()
        
        # 创建会话
        if not session_manager.create_session(session_id, filename):
            return jsonify({'error': '创建会话失败'}), 500
        
        # 保存文件（线程安全）
        file_path = file_manager.save_file(file, session_id, file_ext)
        
        logger.info(f"文件上传成功: {filename} -> {session_id}.{file_ext}")
        
        # 返回会话ID和原始文件名
        return jsonify({
            'success': True,
            'session_id': session_id,
            'filename': filename,
            'message': '文件上传成功'
        })
        
    except Exception as e:
        logger.error(f"文件上传错误: {e}")
        return jsonify({'error': f'文件上传失败: {str(e)}'}), 500

@app.route('/convert/<session_id>')
def convert_document(session_id):
    """将Word文档转换为HTML显示"""
    try:
        # 导入session_manager
        from utils.session_manager import session_manager
        
        # 验证会话
        session = session_manager.get_session(session_id)
        
        # 如果会话不存在，尝试重建
        if not session:
            upload_folder = Path(app.config['UPLOAD_FOLDER'])
            possible_files = list(upload_folder.glob(f"{session_id}.*"))
            
            if possible_files:
                filename = f"uploaded_file{possible_files[0].suffix}"
                session_manager.create_session(session_id, filename)
                session = session_manager.get_session(session_id)
                logger.info(f"重建会话用于转换: {session_id}")
        
        if not session:
            return jsonify({'error': '会话不存在或已过期'}), 404
        
        # 获取文件路径
        file_path = session_manager.get_session_file_path(session_id)
        if not file_path:
            return jsonify({'error': '文件不存在'}), 404
        
        # 转换为HTML
        html_content = converter.convert_to_html(file_path)
        
        return jsonify({
            'success': True,
            'html_content': html_content,
            'session_id': session_id
        })
        
    except Exception as e:
        logger.error(f"文档转换错误: {e}")
        return jsonify({'error': f'文档转换失败: {str(e)}'}), 500

@app.route('/validate/<session_id>')
def validate_document(session_id):
    """校验文档格式"""
    try:
        # 直接导入session_manager
        from utils.session_manager import session_manager
        
        # 确保组件已初始化
        ensure_components_initialized()
        
        # 验证会话
        session = session_manager.get_session(session_id)
        
        # 如果会话不存在，尝试重建
        if not session:
            upload_folder = Path(app.config['UPLOAD_FOLDER'])
            possible_files = list(upload_folder.glob(f"{session_id}.*"))
            
            if possible_files:
                filename = f"uploaded_file{possible_files[0].suffix}"
                session_manager.create_session(session_id, filename)
                session = session_manager.get_session(session_id)
                logger.info(f"重建会话用于校验: {session_id}")
        
        if not session:
            return jsonify({'error': '会话不存在或已过期'}), 404
        
        # 获取文件路径
        file_path = session_manager.get_session_file_path(session_id)
        if not file_path:
            return jsonify({'error': '文件不存在'}), 404
        
        logger.info(f"开始校验文档: {file_path}")
        
        # 解析文档
        doc_info = parser.parse_document(file_path)
        
        # 校验格式
        validation_results = rule_engine.validate_document(doc_info)
        
        # 检查是否缺少封面页
        cover_page_issue = check_cover_page(file_path, doc_info)
        if cover_page_issue:
            validation_results.issues.append(cover_page_issue)
            validation_results.error_count += 1
            validation_results.total_issues += 1
        
        # 转换结果为前端需要的格式
        issues_data = []
        for issue in validation_results.issues:
            # 确保每个问题都有段落索引
            paragraph_index = getattr(issue, 'paragraph_index', None)
            
            # 如果没有段落索引，尝试从位置信息中提取
            if not paragraph_index and hasattr(issue, 'location') and issue.location:
                # 尝试从location中提取段落号码
                import re
                match = re.search(r'段落\s*(\d+)|第\s*(\d+)\s*段', issue.location)
                if match:
                    paragraph_index = int(match.group(1) or match.group(2))
            
            issue_data = {
                'id': str(uuid.uuid4()),
                'title': issue.title,
                'description': issue.description,
                'severity': issue.severity,
                'category': issue.category,
                'location': issue.location,
                'expected': issue.expected,
                'actual': issue.actual,
                'suggestion': issue.suggestion,
                'paragraph_index': paragraph_index
            }
            issues_data.append(issue_data)
        
        # 分组（现在所有问题都会显示在统一的列表中）
        global_issues = [issue for issue in issues_data if not issue['paragraph_index']]
        local_issues = [issue for issue in issues_data if issue['paragraph_index']]
        
        result = {
            'success': True,
            'session_id': session_id,
            'is_compliant': validation_results.is_compliant,
            'total_issues': validation_results.total_issues,
            'error_count': validation_results.error_count,
            'warning_count': validation_results.warning_count,
            'info_count': validation_results.info_count,
            'global_issues': global_issues,
            'local_issues': local_issues,
            'all_issues': issues_data,
            'checked_rules': validation_results.checked_rules
        }
        
        logger.info(f"校验完成: {validation_results.total_issues} 个问题")
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"文档校验错误: {e}")
        return jsonify({'error': f'文档校验失败: {str(e)}'}), 500

@app.route('/report/<session_id>')
def generate_report(session_id):
    """生成详细报告"""
    try:
        # 查找文件
        upload_folder = Path(app.config['UPLOAD_FOLDER'])
        file_path = None
        
        for ext in ['docx', 'doc']:
            potential_path = upload_folder / f"{session_id}.{ext}"
            if potential_path.exists():
                file_path = potential_path
                break
        
        if not file_path:
            return jsonify({'error': '文件不存在'}), 404
        
        # 重新校验（或从缓存获取结果）
        doc_info = parser.parse_document(file_path)
        validation_results = rule_engine.validate_document(doc_info)
        
        # 生成报告
        temp_output_dir = Path(tempfile.gettempdir()) / 'turabian_reports'
        temp_output_dir.mkdir(exist_ok=True)
        
        report_generator = ReportGenerator(temp_output_dir)
        report_path = report_generator.generate_report(file_path, validation_results)
        
        # 读取报告内容
        with open(report_path, 'r', encoding='utf-8') as f:
            report_content = f.read()
        
        return jsonify({
            'success': True,
            'report_content': report_content,
            'session_id': session_id
        })
        
    except Exception as e:
        logger.error(f"生成报告错误: {e}")
        return jsonify({'error': f'生成报告失败: {str(e)}'}), 500

@app.route('/cleanup/<session_id>', methods=['DELETE'])
def cleanup_session(session_id):
    """清理会话文件"""
    try:
        # 导入session_manager
        from utils.session_manager import session_manager
        
        # 使用会话管理器清理
        if session_manager.cleanup_session(session_id):
            return jsonify({
                'success': True,
                'message': '会话清理完成'
            })
        else:
            return jsonify({'error': '清理失败'}), 500
        
    except Exception as e:
        logger.error(f"清理会话错误: {e}")
        return jsonify({'error': f'清理失败: {str(e)}'}), 500

@app.errorhandler(413)
def too_large(e):
    """处理文件过大错误"""
    return jsonify({'error': '文件过大，请上传小于16MB的文件'}), 413

@app.errorhandler(404)
def not_found(e):
    """处理404错误"""
    return jsonify({'error': '页面未找到'}), 404

@app.errorhandler(500)
def internal_error(e):
    """处理500错误"""
    logger.error(f"内部服务器错误: {e}")
    return jsonify({'error': '内部服务器错误'}), 500

if __name__ == '__main__':
    try:
        # 初始化系统组件
        init_components()
        
        # 启动服务器
        logger.info("启动Turabian格式校验Web应用...")
        port = int(os.environ.get('PORT', getattr(config_class, 'PORT', 5000)))
        app.run(
            host=getattr(config_class, 'HOST', '0.0.0.0'),
            port=port,
            debug=getattr(config_class, 'DEBUG', True),
            threaded=getattr(config_class, 'THREADED', True)
        )
        
    except Exception as e:
        logger.error(f"应用启动失败: {e}")
        sys.exit(1)