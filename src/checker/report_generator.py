#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
校验报告生成器
将格式校验结果生成为详细的文本报告
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
from .rule_engine import ValidationResult, ValidationIssue

logger = logging.getLogger(__name__)

class ReportGenerator:
    """校验报告生成器"""
    
    def __init__(self, output_dir: Path):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def generate_report(self, document_path: Path, result: ValidationResult) -> Path:
        """
        生成校验报告
        
        Args:
            document_path: 被校验的文档路径
            result: 校验结果
            
        Returns:
            Path: 生成的报告文件路径
        """
        # 生成报告文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        doc_name = document_path.stem
        report_filename = f"{doc_name}_校验报告_{timestamp}.txt"
        report_path = self.output_dir / report_filename
        
        # 生成报告内容
        report_content = self._build_report_content(document_path, result)
        
        # 写入文件
        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            self.logger.info(f"报告已生成: {report_path}")
            return report_path
            
        except Exception as e:
            self.logger.error(f"生成报告时出错: {e}")
            raise
    
    def _build_report_content(self, document_path: Path, result: ValidationResult) -> str:
        """构建报告内容"""
        lines = []
        
        # 报告标题
        lines.extend(self._build_header(document_path, result))
        lines.append("")
        
        # 执行摘要
        lines.extend(self._build_summary(result))
        lines.append("")
        
        # 详细问题列表
        if result.issues:
            lines.extend(self._build_issues_section(result))
            lines.append("")
        
        # 按类别统计
        lines.extend(self._build_category_summary(result))
        lines.append("")
        
        # 修复建议
        lines.extend(self._build_suggestions(result))
        lines.append("")
        
        # 报告尾部
        lines.extend(self._build_footer())
        
        return "\n".join(lines)
    
    def _build_header(self, document_path: Path, result: ValidationResult) -> List[str]:
        """构建报告头部"""
        lines = []
        lines.append("="*80)
        lines.append("Turabian格式校验报告".center(80))
        lines.append("基于《中文格式 (Turabian 第九版) 指南》".center(80))
        lines.append("="*80)
        lines.append("")
        
        # 文档信息
        lines.append("文档信息:")
        lines.append("-" * 40)
        lines.append(f"文档路径: {document_path}")
        lines.append(f"文档名称: {document_path.name}")
        lines.append(f"文档类型: {self._get_document_type_name(result.document_type)}")
        lines.append(f"检查时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}")
        
        return lines
    
    def _build_summary(self, result: ValidationResult) -> List[str]:
        """构建执行摘要"""
        lines = []
        lines.append("执行摘要:")
        lines.append("-" * 40)
        
        # 总体结果
        if result.is_compliant:
            lines.append("✓ 恭喜！文档格式完全符合Turabian第九版规范")
        else:
            lines.append("✗ 文档格式存在问题，需要修复后才能符合规范")
        
        lines.append("")
        lines.append(f"总问题数: {result.total_issues}")
        lines.append(f"  - 错误 (必须修复): {result.error_count}")
        lines.append(f"  - 警告 (建议修复): {result.warning_count}")
        lines.append(f"  - 提示 (可选修复): {result.info_count}")
        
        if result.checked_rules:
            lines.append("")
            lines.append("已检查的规则类别:")
            for rule in result.checked_rules:
                lines.append(f"  ✓ {self._get_rule_category_name(rule)}")
        
        return lines
    
    def _build_issues_section(self, result: ValidationResult) -> List[str]:
        """构建问题详情部分"""
        lines = []
        lines.append("问题详情:")
        lines.append("-" * 40)
        
        # 按严重程度分组
        errors = [issue for issue in result.issues if issue.severity == "error"]
        warnings = [issue for issue in result.issues if issue.severity == "warning"] 
        infos = [issue for issue in result.issues if issue.severity == "info"]
        
        # 错误部分
        if errors:
            lines.append("")
            lines.append(f"【错误】({len(errors)} 个) - 必须修复")
            lines.append("=" * 50)
            for i, issue in enumerate(errors, 1):
                lines.extend(self._format_issue(i, issue))
                lines.append("")
        
        # 警告部分
        if warnings:
            lines.append("")
            lines.append(f"【警告】({len(warnings)} 个) - 建议修复")
            lines.append("=" * 50)
            for i, issue in enumerate(warnings, 1):
                lines.extend(self._format_issue(i, issue))
                lines.append("")
        
        # 提示部分
        if infos:
            lines.append("")
            lines.append(f"【提示】({len(infos)} 个) - 可选修复")
            lines.append("=" * 50)
            for i, issue in enumerate(infos, 1):
                lines.extend(self._format_issue(i, issue))
                lines.append("")
        
        return lines
    
    def _format_issue(self, index: int, issue: ValidationIssue) -> List[str]:
        """格式化单个问题"""
        lines = []
        
        # 问题标题
        severity_icon = {"error": "❌", "warning": "⚠️", "info": "💡"}
        icon = severity_icon.get(issue.severity, "•")
        lines.append(f"{index}. {icon} {issue.title}")
        
        # 问题描述
        if issue.description:
            lines.append(f"   描述: {issue.description}")
        
        # 位置信息
        if issue.location:
            lines.append(f"   位置: {issue.location}")
        
        # 期望值与实际值
        if issue.expected and issue.actual:
            lines.append(f"   期望: {issue.expected}")
            lines.append(f"   实际: {issue.actual}")
        
        # 修复建议
        if issue.suggestion:
            lines.append(f"   建议: {issue.suggestion}")
        
        return lines
    
    def _build_category_summary(self, result: ValidationResult) -> List[str]:
        """构建分类统计"""
        lines = []
        lines.append("问题分类统计:")
        lines.append("-" * 40)
        
        # 按类别统计问题
        category_stats = {}
        for issue in result.issues:
            category = issue.category
            if category not in category_stats:
                category_stats[category] = {"error": 0, "warning": 0, "info": 0}
            category_stats[category][issue.severity] += 1
        
        if not category_stats:
            lines.append("无问题")
            return lines
        
        # 输出统计信息
        for category, stats in sorted(category_stats.items()):
            category_name = self._get_rule_category_name(category)
            total = sum(stats.values())
            lines.append(f"{category_name}: {total} 个问题")
            if stats["error"] > 0:
                lines.append(f"  └─ 错误: {stats['error']} 个")
            if stats["warning"] > 0:
                lines.append(f"  └─ 警告: {stats['warning']} 个")
            if stats["info"] > 0:
                lines.append(f"  └─ 提示: {stats['info']} 个")
        
        return lines
    
    def _build_suggestions(self, result: ValidationResult) -> List[str]:
        """构建总体修复建议"""
        lines = []
        lines.append("总体修复建议:")
        lines.append("-" * 40)
        
        if result.is_compliant:
            lines.append("✓ 您的文档已完全符合Turabian第九版格式要求！")
            return lines
        
        suggestions = []
        
        # 按严重程度给出建议
        if result.error_count > 0:
            suggestions.append("1. 优先修复所有错误项目，这些是格式规范的强制要求")
        
        if result.warning_count > 0:
            suggestions.append("2. 建议修复警告项目，这些有助于提高文档的规范性")
        
        if result.info_count > 0:
            suggestions.append("3. 可以考虑修复提示项目，这些能进一步完善文档格式")
        
        # 常见修复步骤
        suggestions.extend([
            "",
            "常见修复步骤:",
            "• 页面设置 → 纸张 → 选择Letter (8.5×11英寸)",
            "• 页面设置 → 边距 → 根据要求设置上下左右边距",
            "• 字体设置 → 中文使用新细明体或微软宋体",
            "• 字体设置 → 英文数字使用Times New Roman",
            "• 段落格式 → 行距设置为1.25倍行高",
            "• 段落格式 → 中文段落首行缩进2个字符",
            "• 标题格式 → 按层级设置相应的字号和对齐方式"
        ])
        
        lines.extend(suggestions)
        return lines
    
    def _build_footer(self) -> List[str]:
        """构建报告尾部"""
        lines = []
        lines.append("-" * 80)
        lines.append("报告说明:")
        lines.append("• 此报告基于《正道福音神学院中文格式 (Turabian 第九版) 指南》")
        lines.append("• 错误项目为格式规范的强制要求，必须修复")
        lines.append("• 警告项目为格式规范的建议要求，建议修复")
        lines.append("• 提示项目为格式优化建议，可选修复")
        lines.append("")
        lines.append("如有疑问，请参考:")
        lines.append("• 《正道福音神学院中文格式 (Turabian 第九版) 指南》")
        lines.append("• Chicago Manual of Style (第17版)")
        lines.append("• A Manual for Writers of Research Papers, Theses, and Dissertations (第9版)")
        lines.append("")
        lines.append(f"报告生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}")
        lines.append("="*80)
        
        return lines
    
    def _get_document_type_name(self, doc_type: str) -> str:
        """获取文档类型的中文名称"""
        type_names = {
            "term_paper": "学期报告",
            "thesis": "毕业论文",
            "unknown": "未知类型"
        }
        return type_names.get(doc_type, "未知类型")
    
    def _get_rule_category_name(self, category: str) -> str:
        """获取规则类别的中文名称"""
        category_names = {
            "page_layout": "页面布局",
            "fonts": "字体规范",
            "line_spacing": "行距设置",
            "paragraph_formatting": "段落格式",
            "headings": "标题格式",
            "document_structure": "文档结构",
            "citations": "引用格式",
            "footnotes": "脚注格式",
            "tables_figures": "表格图片",
            "bibliography": "参考书目"
        }
        return category_names.get(category, category)