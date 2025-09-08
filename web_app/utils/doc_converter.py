#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Word文档转HTML转换器
"""

import logging
import re
from pathlib import Path
from typing import Dict, Any, List

try:
    import mammoth
    from docx import Document
except ImportError as e:
    raise ImportError("请安装依赖: pip install mammoth python-docx") from e

logger = logging.getLogger(__name__)

class WordToHtmlConverter:
    """Word文档转HTML转换器"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 设置样式映射
        self.style_map = """
        p[style-name='Normal'] => p.normal
        p[style-name='Heading 1'] => h1.heading1
        p[style-name='Heading 2'] => h2.heading2  
        p[style-name='Heading 3'] => h3.heading3
        p[style-name='Title'] => h1.title
        p[style-name='List Bullet'] => li.bullet:fresh
        p[style-name='List Number'] => li.number:fresh
        table => table.docx-table
        """
    
    def convert_to_html(self, file_path: Path) -> str:
        """
        将Word文档转换为HTML
        
        Args:
            file_path: Word文档路径
            
        Returns:
            str: HTML内容
        """
        try:
            self.logger.info(f"开始转换文档: {file_path}")
            
            # 使用mammoth转换
            with open(file_path, "rb") as docx_file:
                result = mammoth.convert_to_html(
                    docx_file,
                    style_map=self.style_map
                )
                
                html_content = result.value
                
                # 记录警告信息
                if result.messages:
                    for message in result.messages:
                        self.logger.warning(f"转换警告: {message}")
            
            # 后处理HTML内容
            html_content = self._post_process_html(html_content, file_path)
            
            # 添加段落和元素的索引标识
            html_content = self._add_element_indices(html_content)
            
            self.logger.info(f"文档转换完成: {len(html_content)} 字符")
            
            return html_content
            
        except Exception as e:
            self.logger.error(f"转换文档时出错: {e}")
            raise
    
    def _post_process_html(self, html_content: str, file_path: Path) -> str:
        """后处理HTML内容"""
        
        # 清理空段落
        html_content = re.sub(r'<p[^>]*>\s*</p>', '', html_content)
        
        # 处理表格样式
        html_content = html_content.replace(
            '<table>',
            '<table class="table table-bordered docx-table">'
        )
        
        # 处理列表
        html_content = re.sub(
            r'<li class="([^"]*)"[^>]*>',
            r'<li class="\1 list-item">',
            html_content
        )
        
        # 添加段落编号（用于错误定位）
        html_content = self._add_paragraph_numbers(html_content, file_path)
        
        return html_content
    
    def _add_paragraph_numbers(self, html_content: str, file_path: Path = None) -> str:
        """为段落添加编号标识，使用统一的段落解析逻辑"""
        
        if file_path:
            try:
                from src.checker.document_parser import DocumentParser
                parser = DocumentParser()
                doc_info = parser.parse_document(file_path)
                
                # 使用简单的顺序映射 - HTML中的段落按顺序对应解析后的段落
                paragraph_index = 0
                
                def replace_paragraph(match):
                    nonlocal paragraph_index
                    
                    tag_start = match.group(1)
                    content = match.group(2)
                    tag_end = match.group(3)
                    
                    # 如果已经有标记了，跳过
                    if 'data-paragraph-index=' in tag_start:
                        return match.group(0)
                    
                    # 递增段落索引
                    paragraph_index += 1
                    
                    # 确保不超出解析结果的范围
                    if paragraph_index <= len(doc_info.paragraphs):
                        actual_index = paragraph_index
                    else:
                        # 如果HTML段落比解析结果多，继续递增编号
                        actual_index = paragraph_index
                    
                    new_tag = f'{tag_start[:-1]} data-paragraph-index="{actual_index}" id="paragraph-{actual_index}">'
                    return f'{new_tag}{content}{tag_end}'
                
            except Exception as e:
                self.logger.warning(f"使用统一段落逻辑失败，回退到原始逻辑: {e}")
                # 回退到原始逻辑
                paragraph_counter = 0
                
                def replace_paragraph(match):
                    nonlocal paragraph_counter
                    paragraph_counter += 1
                    tag_start = match.group(1)
                    content = match.group(2)
                    tag_end = match.group(3)
                    
                    if 'data-paragraph-index=' in tag_start:
                        return match.group(0)
                        
                    new_tag = f'{tag_start[:-1]} data-paragraph-index="{paragraph_counter}" id="paragraph-{paragraph_counter}">'
                    return f'{new_tag}{content}{tag_end}'
        else:
            # 没有文件路径时的原始逻辑
            paragraph_counter = 0
            
            def replace_paragraph(match):
                nonlocal paragraph_counter
                paragraph_counter += 1
                tag_start = match.group(1)
                content = match.group(2)
                tag_end = match.group(3)
                
                if 'data-paragraph-index=' in tag_start:
                    return match.group(0)
                    
                new_tag = f'{tag_start[:-1]} data-paragraph-index="{paragraph_counter}" id="paragraph-{paragraph_counter}">'
                return f'{new_tag}{content}{tag_end}'
        
        # 匹配段落标签
        html_content = re.sub(
            r'(<p[^>]*>)(.*?)(</p>)',
            replace_paragraph,
            html_content,
            flags=re.DOTALL
        )
        
        # 对于标题标签，也使用相同的逻辑
        if file_path:
            # 使用统一逻辑处理标题
            html_content = re.sub(
                r'(<h[1-6][^>]*>)(.*?)(</h[1-6]>)',
                replace_paragraph,  # 复用相同的逻辑
                html_content,
                flags=re.DOTALL
            )
        else:
            # 原始标题处理逻辑
            def replace_heading_fallback(match):
                nonlocal paragraph_counter
                paragraph_counter += 1
                tag_start = match.group(1)
                content = match.group(2)
                tag_end = match.group(3)
                
                if 'data-paragraph-index=' in tag_start:
                    return match.group(0)
                    
                new_tag = f'{tag_start[:-1]} data-paragraph-index="{paragraph_counter}" id="paragraph-{paragraph_counter}">'
                return f'{new_tag}{content}{tag_end}'
            
            html_content = re.sub(
                r'(<h[1-6][^>]*>)(.*?)(</h[1-6]>)',
                replace_heading_fallback,
                html_content,
                flags=re.DOTALL
            )
        
        return html_content
    
    def _add_element_indices(self, html_content: str) -> str:
        """为HTML元素添加索引标识"""
        element_counter = 0
        
        def add_element_id(match):
            nonlocal element_counter
            element_counter += 1
            tag = match.group(0)
            
            # 如果已经有id，跳过
            if 'id=' in tag or 'data-element-index=' in tag:
                return tag
            
            # 在标签中添加元素索引
            if tag.endswith('>'):
                tag = tag[:-1] + f' data-element-index="{element_counter}">'
            
            return tag
        
        # 匹配所有开始标签
        html_content = re.sub(
            r'<(p|h[1-6]|li|td|th|div|span|strong|em|b|i)[^>]*>',
            add_element_id,
            html_content
        )
        
        return html_content
    
    def extract_structure_info(self, file_path: Path) -> Dict[str, Any]:
        """
        提取文档结构信息
        使用统一的段落解析逻辑（与document_parser保持一致）
        
        Args:
            file_path: Word文档路径
            
        Returns:
            Dict: 文档结构信息
        """
        try:
            # 导入统一的文档解析器
            from src.checker.document_parser import DocumentParser
            
            # 使用统一的解析逻辑
            parser = DocumentParser()
            doc_info = parser.parse_document(file_path)
            
            structure_info = {
                'paragraphs': [],
                'headings': [],
                'tables': [],
                'total_paragraphs': len(doc_info.paragraphs)
            }
            
            # 使用解析后的段落信息（已经包含了段落合并逻辑）
            for i, paragraph in enumerate(doc_info.paragraphs, 1):
                para_info = {
                    'index': i,
                    'text': paragraph.text[:100],  # 前100个字符
                    'style': paragraph.style_name or 'Normal',
                    'is_heading': paragraph.is_heading,
                    'heading_level': paragraph.heading_level
                }
                
                if paragraph.is_heading:
                    structure_info['headings'].append(para_info)
                
                structure_info['paragraphs'].append(para_info)
            
            # 表格信息（从doc_info获取）
            structure_info['tables'] = []  # 表格详细信息暂时为空，可以后续扩展
            # 只设置表格数量
            if hasattr(doc_info, 'tables_count'):
                for i in range(doc_info.tables_count):
                    table_info = {
                        'index': i,
                        'rows': 0,  # 具体行列信息需要额外解析
                        'columns': 0
                    }
                    structure_info['tables'].append(table_info)
            
            return structure_info
            
        except Exception as e:
            self.logger.error(f"提取文档结构时出错: {e}")
            raise
    
    def create_error_mapping(self, file_path: Path, issues: List[Dict]) -> Dict[str, List]:
        """
        创建错误与文档位置的映射
        
        Args:
            file_path: Word文档路径
            issues: 校验问题列表
            
        Returns:
            Dict: 错误映射信息
        """
        try:
            structure_info = self.extract_structure_info(file_path)
            
            # 将错误映射到段落
            paragraph_errors = {}
            global_errors = []
            
            for issue in issues:
                # 尝试从错误信息中提取段落索引
                paragraph_index = self._extract_paragraph_index(issue, structure_info)
                
                if paragraph_index is not None:
                    if paragraph_index not in paragraph_errors:
                        paragraph_errors[paragraph_index] = []
                    paragraph_errors[paragraph_index].append(issue)
                else:
                    global_errors.append(issue)
            
            return {
                'paragraph_errors': paragraph_errors,
                'global_errors': global_errors,
                'structure_info': structure_info
            }
            
        except Exception as e:
            self.logger.error(f"创建错误映射时出错: {e}")
            raise
    
    def _extract_paragraph_index(self, issue: Dict, structure_info: Dict) -> int:
        """从错误信息中提取段落索引"""
        
        # 检查location字段中是否包含段落信息
        location = issue.get('location', '')
        
        # 尝试从location中提取"第X段"
        paragraph_match = re.search(r'第(\d+)段', location)
        if paragraph_match:
            return int(paragraph_match.group(1))
        
        # 尝试从标题文本匹配
        if issue.get('category') == 'headings':
            title_text = issue.get('title', '')
            description = issue.get('description', '')
            
            # 在结构信息中查找匹配的标题
            for heading in structure_info['headings']:
                if heading['text'] in title_text or heading['text'] in description:
                    return heading['index']
        
        # 如果无法确定具体段落，返回None（表示全局错误）
        return None