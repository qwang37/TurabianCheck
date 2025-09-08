#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Word文档辅助工具
提供Word文档操作的辅助功能
"""

import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
import re

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
    from docx.enum.style import WD_STYLE_TYPE
except ImportError:
    raise ImportError("请安装python-docx库: pip install python-docx")

logger = logging.getLogger(__name__)

class DocxHelper:
    """Word文档辅助工具类"""
    
    @staticmethod
    def is_valid_docx_file(file_path: Path) -> bool:
        """检查是否为有效的Word文档"""
        try:
            if not file_path.exists():
                return False
            
            if file_path.suffix.lower() not in ['.docx', '.doc']:
                return False
            
            # 尝试打开文档
            Document(str(file_path))
            return True
            
        except Exception:
            return False
    
    @staticmethod
    def extract_text_content(doc: Document) -> str:
        """提取文档的纯文本内容"""
        text_parts = []
        
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)
        
        return "\n".join(text_parts)
    
    @staticmethod
    def get_document_statistics(doc: Document) -> Dict[str, Any]:
        """获取文档统计信息"""
        stats = {
            'total_paragraphs': 0,
            'non_empty_paragraphs': 0,
            'total_runs': 0,
            'tables_count': len(doc.tables),
            'sections_count': len(doc.sections),
            'styles_count': 0,
            'images_count': 0
        }
        
        # 统计段落和run
        for paragraph in doc.paragraphs:
            stats['total_paragraphs'] += 1
            if paragraph.text.strip():
                stats['non_empty_paragraphs'] += 1
            stats['total_runs'] += len(paragraph.runs)
        
        # 统计样式
        styles = set()
        for paragraph in doc.paragraphs:
            if paragraph.style:
                styles.add(paragraph.style.name)
        stats['styles_count'] = len(styles)
        
        # 统计图片（简化版）
        for paragraph in doc.paragraphs:
            for run in paragraph.runs:
                if run._element.xpath('.//a:blip'):
                    stats['images_count'] += 1
        
        return stats
    
    @staticmethod
    def extract_font_names(doc: Document) -> List[str]:
        """提取文档中使用的所有字体名称"""
        fonts = set()
        
        for paragraph in doc.paragraphs:
            for run in paragraph.runs:
                if run.font.name:
                    fonts.add(run.font.name)
        
        return sorted(list(fonts))
    
    @staticmethod
    def extract_styles_info(doc: Document) -> Dict[str, Dict[str, Any]]:
        """提取样式信息"""
        styles_info = {}
        
        for paragraph in doc.paragraphs:
            if paragraph.style and paragraph.style.name not in styles_info:
                style_name = paragraph.style.name
                styles_info[style_name] = {
                    'type': 'paragraph',
                    'usage_count': 0,
                    'font_name': None,
                    'font_size': None,
                    'alignment': None
                }
                
                # 从第一个使用该样式的段落获取格式信息
                if paragraph.runs:
                    first_run = paragraph.runs[0]
                    if first_run.font.name:
                        styles_info[style_name]['font_name'] = first_run.font.name
                    if first_run.font.size:
                        styles_info[style_name]['font_size'] = first_run.font.size.pt
                
                styles_info[style_name]['alignment'] = DocxHelper._get_alignment_name(paragraph.alignment)
            
            if paragraph.style:
                styles_info[paragraph.style.name]['usage_count'] += 1
        
        return styles_info
    
    @staticmethod
    def check_table_formatting(doc: Document) -> List[Dict[str, Any]]:
        """检查表格格式"""
        tables_info = []
        
        for i, table in enumerate(doc.tables):
            table_info = {
                'index': i,
                'rows': len(table.rows),
                'columns': len(table.columns) if table.rows else 0,
                'has_header': False,
                'alignment': None,
                'style': table.style.name if table.style else None
            }
            
            # 简单检查是否有表头（第一行是否加粗）
            if table.rows:
                first_row = table.rows[0]
                first_cell_runs = []
                for cell in first_row.cells:
                    for paragraph in cell.paragraphs:
                        first_cell_runs.extend(paragraph.runs)
                
                if any(run.font.bold for run in first_cell_runs):
                    table_info['has_header'] = True
            
            tables_info.append(table_info)
        
        return tables_info
    
    @staticmethod
    def extract_heading_structure(doc: Document) -> List[Dict[str, Any]]:
        """提取标题结构"""
        headings = []
        
        for paragraph in doc.paragraphs:
            is_heading, level = DocxHelper._detect_heading_level(paragraph)
            
            if is_heading:
                heading_info = {
                    'text': paragraph.text.strip(),
                    'level': level,
                    'style': paragraph.style.name if paragraph.style else None,
                    'font_name': None,
                    'font_size': None,
                    'bold': False,
                    'alignment': DocxHelper._get_alignment_name(paragraph.alignment)
                }
                
                # 获取字体信息
                if paragraph.runs:
                    first_run = paragraph.runs[0]
                    if first_run.font.name:
                        heading_info['font_name'] = first_run.font.name
                    if first_run.font.size:
                        heading_info['font_size'] = first_run.font.size.pt
                    heading_info['bold'] = bool(first_run.font.bold)
                
                headings.append(heading_info)
        
        return headings
    
    @staticmethod
    def _detect_heading_level(paragraph) -> tuple:
        """检测标题级别"""
        style_name = paragraph.style.name.lower() if paragraph.style else ""
        text = paragraph.text.strip()
        
        # 检查样式名称
        if 'heading' in style_name or '标题' in style_name:
            level = 1
            if any(char.isdigit() for char in style_name):
                level = int(''.join(filter(str.isdigit, style_name))) or 1
            return True, level
        
        # 检查文本模式
        heading_patterns = [
            (r'^第[一二三四五六七八九十\d]+章\s+', 1),  # 章标题
            (r'^第[一二三四五六七八九十\d]+节\s+', 2),  # 节标题
            (r'^[IVX]+\.\s+', 3),  # 罗马数字标题
            (r'^[A-Z]\.\s+', 4),   # 字母标题
            (r'^\d+\.\s+', 5),     # 数字标题
        ]
        
        for pattern, level in heading_patterns:
            if re.match(pattern, text):
                return True, level
        
        # 检查特殊标题
        special_titles = ['目录', '目錄', '摘要', '參考書目', '参考书目', '附录', '附錄', 
                         '绪论', '緒論', '结论', '結論']
        
        if any(title in text for title in special_titles):
            return True, 1
        
        return False, 0
    
    @staticmethod
    def _get_alignment_name(alignment) -> str:
        """获取对齐方式名称"""
        if alignment is None:
            return "left"
        
        alignment_map = {
            WD_PARAGRAPH_ALIGNMENT.LEFT: "left",
            WD_PARAGRAPH_ALIGNMENT.CENTER: "center", 
            WD_PARAGRAPH_ALIGNMENT.RIGHT: "right",
            WD_PARAGRAPH_ALIGNMENT.JUSTIFY: "justify"
        }
        return alignment_map.get(alignment, "left")
    
    @staticmethod
    def get_page_count(doc: Document) -> Optional[int]:
        """获取页面数量（简化实现）"""
        # 注意：python-docx无法直接获取页面数量
        # 这里提供一个粗略的估算方法
        
        total_content = ""
        for paragraph in doc.paragraphs:
            total_content += paragraph.text + "\n"
        
        # 粗略估算：假设每页约500个字符（包括空格）
        if len(total_content) == 0:
            return 1
        
        estimated_pages = max(1, len(total_content) // 500)
        return estimated_pages
    
    @staticmethod
    def validate_document_integrity(file_path: Path) -> Dict[str, Any]:
        """验证文档完整性"""
        result = {
            'is_valid': False,
            'error_message': None,
            'file_size': 0,
            'can_open': False
        }
        
        try:
            if not file_path.exists():
                result['error_message'] = "文件不存在"
                return result
            
            result['file_size'] = file_path.stat().st_size
            
            # 尝试打开文档
            doc = Document(str(file_path))
            result['can_open'] = True
            
            # 基本验证
            if len(doc.paragraphs) == 0 and len(doc.tables) == 0:
                result['error_message'] = "文档为空"
                return result
            
            result['is_valid'] = True
            
        except Exception as e:
            result['error_message'] = f"文档损坏或格式不正确: {str(e)}"
        
        return result