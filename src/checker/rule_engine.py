#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
格式校验规则引擎
根据Turabian第九版规范对Word文档进行格式校验
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field

from .document_parser import DocumentInfo, ParagraphInfo, SectionInfo, FontInfo

logger = logging.getLogger(__name__)

@dataclass
class ValidationIssue:
    """校验问题"""
    rule_id: str
    severity: str  # "error", "warning", "info"
    category: str  # "page_layout", "fonts", "structure", etc.
    title: str
    description: str
    location: str = ""
    expected: str = ""
    actual: str = ""
    suggestion: str = ""

@dataclass
class ValidationResult:
    """校验结果"""
    document_path: Path = None
    document_type: str = ""
    total_issues: int = 0
    error_count: int = 0
    warning_count: int = 0
    info_count: int = 0
    issues: List[ValidationIssue] = field(default_factory=list)
    checked_rules: List[str] = field(default_factory=list)
    is_compliant: bool = False
    summary: str = ""

class RuleEngine:
    """格式校验规则引擎"""
    
    def __init__(self, config_dir: Path = None):
        self.logger = logging.getLogger(self.__class__.__name__)
        
        if config_dir is None:
            config_dir = Path(__file__).parent.parent.parent / "config"
        
        self.config_dir = Path(config_dir)
        self.rules_config = self._load_rules_config()
        self.settings = self._load_settings()
        
    def _load_rules_config(self) -> Dict:
        """加载规则配置"""
        config_file = self.config_dir / "rules_config.json"
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"加载规则配置文件失败: {e}")
            return {}
    
    def _load_settings(self) -> Dict:
        """加载系统设置"""
        settings_file = self.config_dir / "settings.json"
        try:
            with open(settings_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"加载设置文件失败: {e}")
            return {}
    
    def validate_document(self, doc_info: DocumentInfo) -> ValidationResult:
        """
        对文档进行完整的格式校验
        
        Args:
            doc_info: 解析得到的文档信息
            
        Returns:
            ValidationResult: 校验结果
        """
        self.logger.info(f"开始校验文档: {doc_info.file_path}")
        
        result = ValidationResult()
        result.document_path = doc_info.file_path
        result.document_type = doc_info.document_type
        
        # 执行各类规则检查
        self._check_page_layout(doc_info, result)
        self._check_fonts(doc_info, result)
        self._check_line_spacing(doc_info, result)
        self._check_paragraph_formatting(doc_info, result)
        self._check_headings(doc_info, result)
        self._check_document_structure(doc_info, result)
        self._check_citations(doc_info, result)
        self._check_footnotes(doc_info, result)
        
        # 统计结果
        result.total_issues = len(result.issues)
        result.error_count = sum(1 for issue in result.issues if issue.severity == "error")
        result.warning_count = sum(1 for issue in result.issues if issue.severity == "warning")
        result.info_count = sum(1 for issue in result.issues if issue.severity == "info")
        result.is_compliant = result.error_count == 0
        result.summary = self._generate_summary(result)
        
        self.logger.info(f"校验完成: {result.total_issues} 个问题 "
                        f"(错误: {result.error_count}, 警告: {result.warning_count})")
        
        return result
    
    def _check_page_layout(self, doc_info: DocumentInfo, result: ValidationResult):
        """检查页面布局"""
        if not doc_info.sections:
            return
        
        result.checked_rules.append("page_layout")
        page_config = self.rules_config.get("page_layout", {})
        
        for i, section in enumerate(doc_info.sections):
            # 检查纸张大小
            expected_width = page_config.get("paper_size", {}).get("width_inches", 8.5)
            expected_height = page_config.get("paper_size", {}).get("height_inches", 11.0)
            
            if abs(section.page_info.width_inches - expected_width) > 0.1:
                result.issues.append(ValidationIssue(
                    rule_id="page_size_width",
                    severity="error",
                    category="page_layout",
                    title="纸张宽度不符合要求",
                    description="必须使用Letter size (8.5×11英寸)",
                    location=f"第{i+1}节",
                    expected=f"{expected_width}英寸",
                    actual=f"{section.page_info.width_inches:.1f}英寸",
                    suggestion="请在页面设置中修改纸张大小为Letter (8.5×11英寸)"
                ))
            
            if abs(section.page_info.height_inches - expected_height) > 0.1:
                result.issues.append(ValidationIssue(
                    rule_id="page_size_height",
                    severity="error",
                    category="page_layout",
                    title="纸张高度不符合要求",
                    description="必须使用Letter size (8.5×11英寸)",
                    location=f"第{i+1}节",
                    expected=f"{expected_height}英寸",
                    actual=f"{section.page_info.height_inches:.1f}英寸",
                    suggestion="请在页面设置中修改纸张大小为Letter (8.5×11英寸)"
                ))
            
            # 检查页边距 - 统一使用正文页规则，容差为0
            margin_config = page_config.get("margins", {})
            expected_margins = margin_config.get("content_pages", {})
            
            margins_to_check = [
                ("top_margin", "上边距", section.page_info.top_margin_inches, expected_margins.get("top_inches")),
                ("bottom_margin", "下边距", section.page_info.bottom_margin_inches, expected_margins.get("bottom_inches")),
                ("left_margin", "左边距", section.page_info.left_margin_inches, expected_margins.get("left_inches")),
                ("right_margin", "右边距", section.page_info.right_margin_inches, expected_margins.get("right_inches"))
            ]
            
            for margin_id, margin_name, actual_margin, expected_margin in margins_to_check:
                if expected_margin and actual_margin != expected_margin:
                    # 为所有段落添加margin错误，这样用户悬停任何段落都能看到margin问题
                    for j in range(1, len(doc_info.paragraphs) + 1):
                        issue = ValidationIssue(
                            rule_id=f"margin_{margin_id}",
                            severity="error",
                            category="page_layout",
                            title=f"{margin_name}不符合要求",
                            description=f"正文页{margin_name}设置不正确",
                            location=f"第{i+1}节",
                            expected=f"{expected_margin}英寸",
                            actual=f"{actual_margin:.1f}英寸",
                            suggestion=f"请调整{margin_name}为{expected_margin}英寸"
                        )
                        # 将问题关联到该段落
                        issue.paragraph_index = j
                        result.issues.append(issue)
    
    def _check_fonts(self, doc_info: DocumentInfo, result: ValidationResult):
        """检查字体规范"""
        result.checked_rules.append("fonts")
        font_config = self.rules_config.get("fonts", {})
        
        self.logger.info(f"==== 开始字体检查 ====")
        self.logger.info(f"共有 {len(doc_info.paragraphs)} 个段落需要检查")
        
        expected_chinese_fonts = [
            font_config.get("chinese_traditional", {}).get("name", "PMingLiU"),
            font_config.get("chinese_simplified", {}).get("name", "SimSun")
        ]
        expected_english_font = font_config.get("english_numbers", {}).get("name", "Times New Roman")
        expected_main_size = font_config.get("main_text_size", 12)
        
        for i, para in enumerate(doc_info.paragraphs):
            self.logger.info(f"段落 {i+1}: '{para.text.strip()}' | 字体: '{para.font_info.name}' | 大小: {para.font_info.size_pt}")
            if not para.font_info.name:
                self.logger.info(f"段落 {i+1} 跳过：字体信息为空")
                continue
            
            # 检查字体名称
            text = para.text
            self.logger.info(f"段落 {i+1}: '{text.strip()}'")
            has_chinese = bool(self._contains_chinese(text))
            has_english = bool(self._contains_english_or_numbers(text))
            
            # 添加详细日志记录
            if "Chicago" in text or "論文" in text:
                self.logger.info(f"==== 发现目标文本 ====")
                self.logger.info(f"段落 {i+1}: '{text.strip()}'")
                self.logger.info(f"字体名称: '{para.font_info.name}'")
                self.logger.info(f"字体大小: {para.font_info.size_pt}pt")
                self.logger.info(f"包含中文: {has_chinese}")
                self.logger.info(f"包含英文: {has_english}")
                self.logger.info(f"期望中文字体: {expected_chinese_fonts}")
                self.logger.info(f"期望英文字体: {expected_english_font}")
                self.logger.info(f"期望字号: {expected_main_size}")
                self.logger.info(f"是否标题: {para.is_heading}")
                self.logger.info("====================")
            
            if has_chinese and para.font_info.name not in expected_chinese_fonts:
                issue = ValidationIssue(
                    rule_id="font_chinese",
                    severity="warning",
                    category="fonts",
                    title="中文字体不符合要求",
                    description="中文应使用新细明体(PMingLiU)或微软宋体(SimSun)",
                    location=f"第{i+1}段",
                    expected="PMingLiU 或 SimSun",
                    actual=para.font_info.name,
                    suggestion="请修改中文字体为新细明体或微软宋体"
                )
                issue.paragraph_index = i + 1
                result.issues.append(issue)
            
            if has_english and para.font_info.name != expected_english_font:
                issue = ValidationIssue(
                    rule_id="font_english", 
                    severity="warning",
                    category="fonts",
                    title="英文字体不符合要求",
                    description="英文、数字、罗马数字应使用Times New Roman",
                    location=f"第{i+1}段",
                    expected=expected_english_font,
                    actual=para.font_info.name,
                    suggestion="请修改英文字体为Times New Roman"
                )
                issue.paragraph_index = i + 1
                result.issues.append(issue)
            
            # 检查字号
            if not para.is_heading and abs(para.font_info.size_pt - expected_main_size) > 0.5:
                issue = ValidationIssue(
                    rule_id="font_size_main",
                    severity="error",
                    category="fonts", 
                    title="正文字号不符合要求",
                    description="正文应使用12号字",
                    location=f"第{i+1}段",
                    expected=f"{expected_main_size}号字",
                    actual=f"{para.font_info.size_pt}号字",
                    suggestion="请修改正文字号为12号"
                )
                issue.paragraph_index = i + 1
                result.issues.append(issue)
    
    def _check_line_spacing(self, doc_info: DocumentInfo, result: ValidationResult):
        """检查行距"""
        result.checked_rules.append("line_spacing")
        spacing_config = self.rules_config.get("line_spacing", {})
        expected_spacing = spacing_config.get("main_content", {}).get("multiple", 1.25)
        
        for i, para in enumerate(doc_info.paragraphs):
            if para.line_spacing > 0 and abs(para.line_spacing - expected_spacing) > 0.1:
                result.issues.append(ValidationIssue(
                    rule_id="line_spacing_main",
                    severity="warning",
                    category="line_spacing",
                    title="行距不符合要求",
                    description="正文行距应为1.25倍行高",
                    location=f"第{i+1}段",
                    expected=f"{expected_spacing}倍行高",
                    actual=f"{para.line_spacing}倍行高",
                    suggestion="请设置行距为1.25倍行高"
                ))
    
    def _check_paragraph_formatting(self, doc_info: DocumentInfo, result: ValidationResult):
        """检查段落格式"""
        result.checked_rules.append("paragraph_formatting")
        para_config = self.rules_config.get("paragraph_formatting", {})
        
        expected_chinese_indent = para_config.get("chinese_indent", {}).get("first_line_chars", 2)
        expected_english_indent = para_config.get("english_indent", {}).get("first_line_inches", 0.5)
        
        for i, para in enumerate(doc_info.paragraphs):
            if para.is_heading:
                continue
            
            text = para.text
            has_chinese = self._contains_chinese(text)
            
            # 检查段落缩进
            if has_chinese:
                # 对于中文段落，检查是否缩进了约2个全形字符
                # 假设一个全形字符约等于12pt，两个字符约为24pt，转换为英寸约为0.33英寸
                expected_indent_inches = expected_chinese_indent * 12 / 72  # 约0.33英寸
                if abs(para.first_line_indent_inches - expected_indent_inches) > 0.1:
                    result.issues.append(ValidationIssue(
                        rule_id="paragraph_indent_chinese",
                        severity="warning",
                        category="paragraph_formatting",
                        title="中文段落缩进不符合要求",
                        description="中文段落首行应缩进2个全形字符",
                        location=f"第{i+1}段",
                        expected="缩进2个全形字符",
                        actual=f"缩进{para.first_line_indent_inches:.2f}英寸",
                        suggestion="请设置中文段落首行缩进为2个全形字符"
                    ))
            else:
                # 对于英文段落
                if abs(para.first_line_indent_inches - expected_english_indent) > 0.1:
                    result.issues.append(ValidationIssue(
                        rule_id="paragraph_indent_english",
                        severity="warning",
                        category="paragraph_formatting",
                        title="英文段落缩进不符合要求", 
                        description="英文段落首行应缩进0.5英寸",
                        location=f"第{i+1}段",
                        expected=f"{expected_english_indent}英寸",
                        actual=f"{para.first_line_indent_inches:.2f}英寸",
                        suggestion="请设置英文段落首行缩进为0.5英寸"
                    ))
    
    def _check_headings(self, doc_info: DocumentInfo, result: ValidationResult):
        """检查标题格式"""
        result.checked_rules.append("headings")
        heading_config = self.rules_config.get("headings", {})
        
        for i, para in enumerate(doc_info.headings):
            # 根据标题内容判断应该使用的格式
            title_type = self._classify_heading(para.text)
            expected_config = heading_config.get(title_type, {})
            
            if not expected_config:
                continue
            
            # 检查字号
            expected_size = expected_config.get("font_size", 12)
            if abs(para.font_info.size_pt - expected_size) > 0.5:
                result.issues.append(ValidationIssue(
                    rule_id=f"heading_size_{title_type}",
                    severity="error",
                    category="headings",
                    title=f"{title_type}标题字号不符合要求",
                    description=f"{title_type}应使用{expected_size}号字",
                    location=f"标题: {para.text[:30]}...",
                    expected=f"{expected_size}号字",
                    actual=f"{para.font_info.size_pt}号字",
                    suggestion=f"请修改标题字号为{expected_size}号"
                ))
            
            # 检查加粗
            expected_bold = expected_config.get("bold", False)
            if para.font_info.bold != expected_bold:
                result.issues.append(ValidationIssue(
                    rule_id=f"heading_bold_{title_type}",
                    severity="error",
                    category="headings",
                    title=f"{title_type}标题加粗格式不符合要求",
                    description=f"{title_type}标题应该{'加粗' if expected_bold else '不加粗'}",
                    location=f"标题: {para.text[:30]}...",
                    expected="加粗" if expected_bold else "不加粗",
                    actual="加粗" if para.font_info.bold else "不加粗",
                    suggestion=f"请{'加粗' if expected_bold else '取消加粗'}{title_type}标题"
                ))
            
            # 检查对齐方式
            expected_alignment = expected_config.get("alignment", "left")
            if para.alignment != expected_alignment:
                result.issues.append(ValidationIssue(
                    rule_id=f"heading_alignment_{title_type}",
                    severity="error", 
                    category="headings",
                    title=f"{title_type}标题对齐方式不符合要求",
                    description=f"{title_type}标题应该{self._get_alignment_chinese(expected_alignment)}",
                    location=f"标题: {para.text[:30]}...",
                    expected=self._get_alignment_chinese(expected_alignment),
                    actual=self._get_alignment_chinese(para.alignment),
                    suggestion=f"请设置{title_type}标题为{self._get_alignment_chinese(expected_alignment)}"
                ))
    
    def _check_document_structure(self, doc_info: DocumentInfo, result: ValidationResult):
        """检查文档结构"""
        result.checked_rules.append("document_structure")
        structure_config = self.rules_config.get("document_structure", {})
        doc_type_config = structure_config.get(doc_info.document_type, {})
        
        if not doc_type_config:
            return
        
        required_sections = doc_type_config.get("required_sections", [])
        found_sections = []
        
        # 检查必需章节是否存在
        all_text = " ".join([para.text for para in doc_info.paragraphs])
        
        for section_info in required_sections:
            section_name = section_info["name"]
            section_found = False
            
            # 根据章节名称进行匹配
            if section_name in all_text:
                section_found = True
                found_sections.append(section_name)
            
            if not section_found:
                result.issues.append(ValidationIssue(
                    rule_id="missing_section",
                    severity="error" if section_info.get("required", True) else "warning",
                    category="document_structure",
                    title=f"缺少必需章节: {section_name}",
                    description=f"{doc_info.document_type}类型文档必须包含{section_name}",
                    location="文档结构",
                    expected=f"包含{section_name}",
                    actual="未找到该章节",
                    suggestion=f"请添加{section_name}章节"
                ))
    
    def _check_citations(self, doc_info: DocumentInfo, result: ValidationResult):
        """检查引用格式"""
        result.checked_rules.append("citations")
        # 这里可以添加引用格式检查的具体逻辑
        # 由于引用格式检查比较复杂，这里只做简单示例
        pass
    
    def _check_footnotes(self, doc_info: DocumentInfo, result: ValidationResult):
        """检查脚注格式"""
        result.checked_rules.append("footnotes")
        # 由于python-docx对脚注支持有限，这里暂时跳过
        pass
    
    def _classify_heading(self, text: str) -> str:
        """分类标题类型"""
        text = text.strip()
        
        # 内容标题
        content_titles = ["目录", "目錄", "谨献文", "謹獻文", "序言", "摘要", "附图一览表", "附表一览表"]
        if any(title in text for title in content_titles):
            return "content_title"
        
        # 章标题
        chapter_patterns = ["第.*章", "附录", "附錄", "参考书目", "參考書目"]
        if any(pattern in text for pattern in chapter_patterns):
            return "chapter_title"
        
        # 节标题
        section_patterns = ["第.*节", "第.*節"]
        if any(pattern in text for pattern in section_patterns):
            return "section_title"
        
        return "paragraph_headings"
    
    def _contains_chinese(self, text: str) -> bool:
        """检查文本是否包含中文字符"""
        import re
        return bool(re.search(r'[\u4e00-\u9fff]', text))
    
    def _contains_english_or_numbers(self, text: str) -> bool:
        """检查文本是否包含英文或数字"""
        import re
        return bool(re.search(r'[a-zA-Z0-9]', text))
    
    def _get_alignment_chinese(self, alignment: str) -> str:
        """获取对齐方式的中文描述"""
        alignment_map = {
            "left": "左对齐",
            "center": "居中对齐", 
            "right": "右对齐",
            "justify": "两端对齐"
        }
        return alignment_map.get(alignment, "左对齐")
    
    def _generate_summary(self, result: ValidationResult) -> str:
        """生成校验结果摘要"""
        if result.total_issues == 0:
            return "文档格式完全符合Turabian第九版规范"
        
        summary = f"共发现 {result.total_issues} 个格式问题："
        if result.error_count > 0:
            summary += f"\n- 错误: {result.error_count} 个（必须修复）"
        if result.warning_count > 0:
            summary += f"\n- 警告: {result.warning_count} 个（建议修复）"
        if result.info_count > 0:
            summary += f"\n- 提示: {result.info_count} 个（可选修复）"
        
        return summary