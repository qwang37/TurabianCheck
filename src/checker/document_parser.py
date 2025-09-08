#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Word文档解析器
解析Word文档的格式信息，包括页面设置、字体、段落格式、标题结构等
"""

import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
import re

try:
    from docx import Document
    from docx.shared import Inches, Pt
    from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
    from docx.enum.section import WD_SECTION_START
except ImportError:
    raise ImportError("请安装python-docx库: pip install python-docx")

logger = logging.getLogger(__name__)

@dataclass
class PageInfo:
    """页面信息"""
    width_inches: float = 0.0
    height_inches: float = 0.0
    top_margin_inches: float = 0.0
    bottom_margin_inches: float = 0.0
    left_margin_inches: float = 0.0
    right_margin_inches: float = 0.0
    header_distance_inches: float = 0.0
    footer_distance_inches: float = 0.0

@dataclass
class FontInfo:
    """字体信息"""
    name: str = ""
    size_pt: float = 0.0
    bold: bool = False
    italic: bool = False
    color: str = ""

@dataclass
class ParagraphInfo:
    """段落信息"""
    text: str = ""
    font_info: FontInfo = field(default_factory=FontInfo)
    alignment: str = ""
    line_spacing: float = 0.0
    space_before_pt: float = 0.0
    space_after_pt: float = 0.0
    first_line_indent_inches: float = 0.0
    left_indent_inches: float = 0.0
    right_indent_inches: float = 0.0
    style_name: str = ""
    is_heading: bool = False
    heading_level: int = 0
    language_type: str = "unknown"  # "chinese", "english", "mixed"

@dataclass
class SectionInfo:
    """章节信息"""
    page_info: PageInfo = field(default_factory=PageInfo)
    start_type: str = ""
    has_header: bool = False
    has_footer: bool = False
    page_number_start: Optional[int] = None

@dataclass
class DocumentInfo:
    """文档信息"""
    file_path: Path = None
    file_size: int = 0
    sections: List[SectionInfo] = field(default_factory=list)
    paragraphs: List[ParagraphInfo] = field(default_factory=list)
    headings: List[ParagraphInfo] = field(default_factory=list)
    footnotes: List[ParagraphInfo] = field(default_factory=list)
    tables_count: int = 0
    images_count: int = 0
    total_pages: Optional[int] = None
    word_count: int = 0
    has_toc: bool = False
    document_type: str = "unknown"  # "term_paper" or "thesis"

class DocumentParser:
    """Word文档解析器"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def parse_document(self, file_path: Path) -> DocumentInfo:
        """
        解析Word文档
        
        Args:
            file_path: Word文档路径
            
        Returns:
            DocumentInfo: 解析得到的文档信息
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        if file_path.suffix.lower() not in ['.docx', '.doc']:
            raise ValueError(f"不支持的文件格式: {file_path.suffix}")
        
        self.logger.info(f"开始解析文档: {file_path}")
        
        try:
            # 打开Word文档
            doc = Document(str(file_path))
            
            # 创建文档信息对象
            doc_info = DocumentInfo()
            doc_info.file_path = file_path
            doc_info.file_size = file_path.stat().st_size
            
            # 解析各个部分
            doc_info.sections = self._parse_sections(doc)
            doc_info.paragraphs = self._parse_paragraphs(doc)
            doc_info.headings = self._extract_headings(doc_info.paragraphs)
            doc_info.footnotes = self._parse_footnotes(doc)
            doc_info.tables_count = len(doc.tables)
            doc_info.images_count = self._count_images(doc)
            doc_info.word_count = self._count_words(doc_info.paragraphs)
            doc_info.has_toc = self._detect_toc(doc_info.paragraphs)
            doc_info.document_type = self._detect_document_type(doc_info)
            
            self.logger.info(f"文档解析完成: {len(doc_info.paragraphs)} 个段落, "
                           f"{len(doc_info.headings)} 个标题, "
                           f"{doc_info.tables_count} 个表格")
            
            return doc_info
            
        except Exception as e:
            self.logger.error(f"解析文档时出错: {e}")
            raise
    
    def _parse_sections(self, doc: Document) -> List[SectionInfo]:
        """解析文档章节信息"""
        sections = []
        
        for section in doc.sections:
            section_info = SectionInfo()
            
            # 页面设置
            section_info.page_info = PageInfo(
                width_inches=self._twips_to_inches(section.page_width.twips),
                height_inches=self._twips_to_inches(section.page_height.twips),
                top_margin_inches=self._twips_to_inches(section.top_margin.twips),
                bottom_margin_inches=self._twips_to_inches(section.bottom_margin.twips),
                left_margin_inches=self._twips_to_inches(section.left_margin.twips),
                right_margin_inches=self._twips_to_inches(section.right_margin.twips),
                header_distance_inches=self._twips_to_inches(section.header_distance.twips),
                footer_distance_inches=self._twips_to_inches(section.footer_distance.twips)
            )
            
            # 节的开始类型
            section_info.start_type = self._get_section_start_type(section.start_type)
            
            # 页眉页脚
            section_info.has_header = bool(section.header.paragraphs and 
                                         any(p.text.strip() for p in section.header.paragraphs))
            section_info.has_footer = bool(section.footer.paragraphs and 
                                         any(p.text.strip() for p in section.footer.paragraphs))
            
            sections.append(section_info)
        
        return sections
    
    def _parse_paragraphs(self, doc: Document) -> List[ParagraphInfo]:
        """解析段落信息"""
        paragraphs = []
        
        for paragraph in doc.paragraphs:
            if not paragraph.text.strip():
                continue
                
            para_info = ParagraphInfo()
            para_info.text = paragraph.text
            para_info.style_name = paragraph.style.name if paragraph.style else ""
            
            # 判断段落语言类型
            para_info.language_type = self._detect_paragraph_language(paragraph.text)
            
            # 解析字体信息
            if paragraph.runs:
                # 使用第一个run的格式信息
                run = paragraph.runs[0]
                para_info.font_info = self._extract_font_info(run, para_info.language_type)
            
            # 段落格式
            para_info.alignment = self._get_alignment_name(paragraph.alignment)
            
            # 行距信息
            if paragraph.paragraph_format.line_spacing:
                para_info.line_spacing = float(paragraph.paragraph_format.line_spacing)
            
            # 间距信息
            if paragraph.paragraph_format.space_before:
                para_info.space_before_pt = paragraph.paragraph_format.space_before.pt
            if paragraph.paragraph_format.space_after:
                para_info.space_after_pt = paragraph.paragraph_format.space_after.pt
            
            # 缩进信息
            if paragraph.paragraph_format.first_line_indent:
                para_info.first_line_indent_inches = self._twips_to_inches(
                    paragraph.paragraph_format.first_line_indent.twips)
            if paragraph.paragraph_format.left_indent:
                para_info.left_indent_inches = self._twips_to_inches(
                    paragraph.paragraph_format.left_indent.twips)
            if paragraph.paragraph_format.right_indent:
                para_info.right_indent_inches = self._twips_to_inches(
                    paragraph.paragraph_format.right_indent.twips)
            
            # 判断是否为标题
            para_info.is_heading, para_info.heading_level = self._detect_heading(paragraph)
            
            paragraphs.append(para_info)
        
        # 执行逻辑段落合并
        paragraphs = self._merge_logical_paragraphs(paragraphs)
        
        return paragraphs
    
    def _merge_logical_paragraphs(self, paragraphs: List[ParagraphInfo]) -> List[ParagraphInfo]:
        """合并逻辑上应该属于同一段落的内容"""
        if not paragraphs:
            return paragraphs
        
        merged_paragraphs = []
        i = 0
        
        while i < len(paragraphs):
            current_para = paragraphs[i]
            
            # 检查是否需要与下一个段落合并
            if i + 1 < len(paragraphs):
                next_para = paragraphs[i + 1]
                
                # 合并条件：
                # 1. 当前段落以问号或冒号结尾，下一个段落不是标题且很短（可能是回答）
                # 2. 当前段落是问题，下一个段落是简短的回答（如作者姓名）
                if self._should_merge_paragraphs(current_para, next_para):
                    self.logger.info(f"[段落合并] 合并段落: '{current_para.text[:50]}...' 与 '{next_para.text[:50]}...'")
                    
                    # 创建合并后的段落
                    merged_para = ParagraphInfo()
                    merged_para.text = current_para.text + "\n" + next_para.text
                    merged_para.font_info = current_para.font_info  # 使用第一个段落的格式
                    merged_para.alignment = current_para.alignment
                    merged_para.line_spacing = current_para.line_spacing
                    merged_para.space_before_pt = current_para.space_before_pt
                    merged_para.space_after_pt = next_para.space_after_pt  # 使用第二个段落的后间距
                    merged_para.first_line_indent_inches = current_para.first_line_indent_inches
                    merged_para.left_indent_inches = current_para.left_indent_inches
                    merged_para.right_indent_inches = current_para.right_indent_inches
                    merged_para.style_name = current_para.style_name
                    merged_para.is_heading = current_para.is_heading
                    merged_para.heading_level = current_para.heading_level
                    merged_para.language_type = self._detect_paragraph_language(merged_para.text)
                    
                    merged_paragraphs.append(merged_para)
                    i += 2  # 跳过下一个段落
                else:
                    merged_paragraphs.append(current_para)
                    i += 1
            else:
                merged_paragraphs.append(current_para)
                i += 1
        
        return merged_paragraphs
    
    def _should_merge_paragraphs(self, current: ParagraphInfo, next_para: ParagraphInfo) -> bool:
        """判断两个段落是否应该合并"""
        # 如果下一个段落是标题，不合并
        if next_para.is_heading:
            return False
        
        # 如果当前段落是标题，不合并
        if current.is_heading:
            return False
            
        current_text = current.text.strip()
        next_text = next_para.text.strip()
        
        # 条件1：当前段落以冒号结尾，下一个段落很短且不包含标点符号（可能是回答）
        if (current_text.endswith('：') or current_text.endswith(':')) and len(next_text) < 150:
            # 检查下一个段落是否像是一个简短回答（主要是人名、术语等）
            if self._is_short_answer(next_text):
                return True
        
        # 条件2：当前段落是问题（包含问号），下一个段落很短
        if ('？' in current_text or '?' in current_text) and len(next_text) < 100:
            if self._is_short_answer(next_text):
                return True
        
        # 条件3：当前段落以"将...写下"等指示性语句结尾，下一段落是简短内容
        merge_patterns = [
            r'将.*写下[：:]?\s*$',
            r'寫下.*[：:]?\s*$', 
            r'填入.*[：:]?\s*$',
            r'回答.*[：:]?\s*$'
        ]
        
        for pattern in merge_patterns:
            if re.search(pattern, current_text) and len(next_text) < 200:
                if self._is_short_answer(next_text):
                    return True
        
        return False
    
    def _is_short_answer(self, text: str) -> bool:
        """判断文本是否像是一个简短的回答"""
        text = text.strip()
        
        # 空文本不合并
        if not text:
            return False
        
        # 如果包含问号，可能是另一个问题，不合并
        if '？' in text or '?' in text:
            return False
        
        # 如果包含练习、题目等关键词，可能是新的题目，不合并
        exercise_keywords = ['練習', '练习', '題', '题', '问题', '問題', '作业', '作業']
        if any(keyword in text for keyword in exercise_keywords):
            return False
        
        # 如果是人名模式（包含英文大写字母和连字符）
        if re.search(r'^[A-Z][a-z]+\s+[A-Z][a-z]+.*', text):
            return True
        
        # 如果是简短的术语或定义
        if len(text) < 50 and not text.endswith('。') and not text.endswith('.'):
            return True
        
        # 如果是引用文献格式
        if re.search(r'^[A-Z][a-z]+.*-\s*(Professor|Dr\.|PhD)', text):
            return True
            
        return False
    
    def _extract_font_info(self, run, language_type: str = "unknown") -> FontInfo:
        """提取字体信息"""
        font_info = FontInfo()
        
        # 调试信息
        self.logger.info(f"[字体提取] run.font.name = '{run.font.name}', run.font.size = '{run.font.size}'")
        
        # 获取字体名称
        if run.font.name:
            font_info.name = run.font.name
        else:
            # 尝试从XML获取字体信息
            try:
                if hasattr(run, '_element') and run._element is not None:
                    # 检查是否有字体信息
                    font_elements = run._element.xpath('.//w:rPr/w:rFonts')
                    if font_elements:
                        ascii_font = font_elements[0].get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}ascii')
                        east_asian_font = font_elements[0].get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia')
                        
                        # 优先使用ASCII字体，如果没有则使用东亚字体
                        font_name = ascii_font or east_asian_font
                        if font_name:
                            font_info.name = font_name
                            self.logger.info(f"[字体提取] 从XML获取字体名称: {font_name}")
                
                # 如果还是没有字体名称，根据语言类型使用默认字体
                if not font_info.name:
                    if language_type in ["chinese", "mixed"]:
                        font_info.name = "Microsoft YaHei"  # 中文字体
                    else:
                        font_info.name = "Calibri"  # 英文字体
                    self.logger.info(f"[字体提取] 根据语言类型({language_type})使用默认字体: {font_info.name}")
                    
            except Exception as e:
                self.logger.warning(f"[字体提取] 获取字体名称时出错: {e}")
                font_info.name = "Calibri"  # 默认字体
        
        # 获取字体大小
        if run.font.size:
            font_info.size_pt = run.font.size.pt
        else:
            # 尝试从XML获取字体大小
            try:
                if hasattr(run, '_element') and run._element is not None:
                    size_elements = run._element.xpath('.//w:rPr/w:sz')
                    if size_elements:
                        size_val = size_elements[0].get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val')
                        if size_val:
                            # Word中字体大小以半磅为单位存储
                            font_info.size_pt = float(size_val) / 2
                            self.logger.info(f"[字体提取] 从XML获取字体大小: {font_info.size_pt}pt")
                
                # 如果还是没有，根据语言类型使用默认大小
                if font_info.size_pt == 0.0:
                    if language_type in ["chinese", "mixed"]:
                        font_info.size_pt = 12.0  # 中文字体默认大小
                    else:
                        font_info.size_pt = 11.0  # 英文字体默认大小
                    self.logger.info(f"[字体提取] 根据语言类型({language_type})使用默认字体大小: {font_info.size_pt}pt")
                    
            except Exception as e:
                self.logger.warning(f"[字体提取] 获取字体大小时出错: {e}")
                font_info.size_pt = 11.0  # 默认字体大小
        
        font_info.bold = bool(run.font.bold)
        font_info.italic = bool(run.font.italic)
        
        # 颜色信息（如果有的话）
        if run.font.color.rgb:
            font_info.color = str(run.font.color.rgb)
        
        return font_info
    
    def _detect_paragraph_language(self, text: str) -> str:
        """检测段落语言类型"""
        if not text.strip():
            return "unknown"
        
        # 统计中文字符数量
        chinese_chars = sum(1 for char in text if '\u4e00' <= char <= '\u9fff')
        # 统计英文字符数量
        english_chars = sum(1 for char in text if char.isalpha() and ord(char) < 128)
        # 总字符数量（排除空格和标点）
        total_chars = chinese_chars + english_chars
        
        if total_chars == 0:
            return "unknown"
        
        chinese_ratio = chinese_chars / total_chars
        english_ratio = english_chars / total_chars
        
        # 如果中文字符占比超过15%，认为是中文段落
        if chinese_ratio > 0.15:
            return "chinese"
        # 如果英文字符占比超过85%，认为是英文段落
        elif english_ratio > 0.85:
            return "english"
        # 否则认为是混合语言，按中文规则处理
        else:
            return "mixed"
    
    def _get_font_from_style(self, style_name: str) -> str:
        """从文档样式获取字体名称"""
        try:
            # 这里可以扩展为从文档样式表获取字体信息
            # 目前返回空字符串，让调用者使用默认字体
            return ""
        except Exception as e:
            self.logger.warning(f"[字体提取] 从样式获取字体时出错: {e}")
            return ""
    
    def _extract_headings(self, paragraphs: List[ParagraphInfo]) -> List[ParagraphInfo]:
        """提取标题段落"""
        headings = []
        for para in paragraphs:
            if para.is_heading:
                headings.append(para)
        return headings
    
    def _parse_footnotes(self, doc: Document) -> List[ParagraphInfo]:
        """解析脚注（这是一个简化版，实际实现可能需要访问XML）"""
        # 由于python-docx对脚注的支持有限，这里返回空列表
        # 在实际应用中，可能需要直接解析docx文件的XML内容
        return []
    
    def _count_images(self, doc: Document) -> int:
        """统计图片数量"""
        image_count = 0
        for paragraph in doc.paragraphs:
            for run in paragraph.runs:
                if run._element.xpath('.//a:blip'):  # 查找图片元素
                    image_count += 1
        return image_count
    
    def _count_words(self, paragraphs: List[ParagraphInfo]) -> int:
        """统计单词/字符数"""
        total_chars = 0
        for para in paragraphs:
            # 对于中文，计算字符数；对于英文，计算单词数
            chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', para.text))
            english_words = len(re.findall(r'[a-zA-Z]+', para.text))
            total_chars += chinese_chars + english_words
        return total_chars
    
    def _detect_toc(self, paragraphs: List[ParagraphInfo]) -> bool:
        """检测是否有目录"""
        for para in paragraphs:
            if "目录" in para.text or "目錄" in para.text:
                return True
        return False
    
    def _detect_document_type(self, doc_info: DocumentInfo) -> str:
        """检测文档类型（学期报告或毕业论文）"""
        text_content = " ".join([p.text for p in doc_info.paragraphs])
        
        # 毕业论文的特征
        thesis_keywords = ["毕业论文", "畢業論文", "核准书", "核准書", "谨献", "謹獻", 
                          "作者简历", "作者簡歷", "论文摘要", "論文摘要"]
        
        for keyword in thesis_keywords:
            if keyword in text_content:
                return "thesis"
        
        return "term_paper"
    
    def _detect_heading(self, paragraph) -> tuple:
        """检测是否为标题及其级别"""
        style_name = paragraph.style.name.lower() if paragraph.style else ""
        text = paragraph.text.strip()
        
        # 检查是否使用标题样式
        if 'heading' in style_name or '标题' in style_name:
            level = 1
            if any(char.isdigit() for char in style_name):
                level = int(''.join(filter(str.isdigit, style_name))) or 1
            return True, level
        
        # 检查文本模式
        heading_patterns = [
            r'^第[一二三四五六七八九十\d]+章\s+',  # 章标题
            r'^第[一二三四五六七八九十\d]+节\s+',  # 节标题
            r'^[IVX]+\.\s+',  # 罗马数字标题
            r'^[A-Z]\.\s+',   # 字母标题
            r'^\d+\.\s+',     # 数字标题
        ]
        
        for pattern in heading_patterns:
            if re.match(pattern, text):
                return True, self._determine_heading_level(text)
        
        # 检查特殊标题
        special_titles = ['目录', '目錄', '摘要', '參考書目', '参考书目', '附录', '附錄', 
                         '绪论', '緒論', '结论', '結論']
        
        if any(title in text for title in special_titles):
            return True, 1
        
        return False, 0
    
    def _determine_heading_level(self, text: str) -> int:
        """根据文本内容判断标题级别"""
        if re.match(r'^第[一二三四五六七八九十\d]+章', text):
            return 1
        elif re.match(r'^第[一二三四五六七八九十\d]+节', text):
            return 2
        elif re.match(r'^[IVX]+\.', text):
            return 3
        elif re.match(r'^[A-Z]\.', text):
            return 4
        elif re.match(r'^\d+\.', text):
            return 5
        return 1
    
    def _get_alignment_name(self, alignment) -> str:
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
    
    def _get_section_start_type(self, start_type) -> str:
        """获取节开始类型"""
        if start_type == WD_SECTION_START.NEW_PAGE:
            return "new_page"
        elif start_type == WD_SECTION_START.CONTINUOUS:
            return "continuous"
        elif start_type == WD_SECTION_START.EVEN_PAGE:
            return "even_page"
        elif start_type == WD_SECTION_START.ODD_PAGE:
            return "odd_page"
        else:
            return "new_column"
    
    @staticmethod
    def _twips_to_inches(twips: int) -> float:
        """将twips转换为英寸"""
        return twips / 1440.0 if twips else 0.0