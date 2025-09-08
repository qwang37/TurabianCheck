#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中文处理工具
提供中文文本处理相关的工具函数
"""

import re
import logging
from typing import List, Tuple, Dict, Optional

logger = logging.getLogger(__name__)

class ChineseTextProcessor:
    """中文文本处理器"""
    
    # 中文字符范围
    CJK_RANGES = [
        (0x4E00, 0x9FFF),    # CJK Unified Ideographs
        (0x3400, 0x4DBF),    # CJK Extension A
        (0x20000, 0x2A6DF),  # CJK Extension B
        (0x2A700, 0x2B73F),  # CJK Extension C
        (0x2B740, 0x2B81F),  # CJK Extension D
        (0x2B820, 0x2CEAF),  # CJK Extension E
        (0xF900, 0xFAFF),    # CJK Compatibility Ideographs
        (0x2F800, 0x2FA1F),  # CJK Compatibility Supplement
    ]
    
    # 中文标点符号
    CHINESE_PUNCTUATION = {
        '，': ',',   # 中文逗号 vs 英文逗号
        '。': '.',   # 中文句号 vs 英文句号
        '！': '!',   # 中文感叹号 vs 英文感叹号
        '？': '?',   # 中文问号 vs 英文问号
        '；': ';',   # 中文分号 vs 英文分号
        '：': ':',   # 中文冒号 vs 英文冒号
        '「': '"',   # 中文左引号
        '」': '"',   # 中文右引号
        '『': "'",   # 中文左引号（嵌套）
        '』': "'",   # 中文右引号（嵌套）
        '（': '(',   # 中文左括号 vs 英文左括号
        '）': ')',   # 中文右括号 vs 英文右括号
        '【': '[',   # 中文左方括号
        '】': ']',   # 中文右方括号
        '《': '<',   # 中文左书名号
        '》': '>',   # 中文右书名号
        '－': '-',   # 中文连字符 vs 英文连字符
        '—': '--',  # 中文破折号
        '…': '...', # 中文省略号 vs 英文省略号
    }
    
    @classmethod
    def is_chinese_char(cls, char: str) -> bool:
        """判断字符是否为中文字符"""
        if not char:
            return False
        
        char_code = ord(char)
        for start, end in cls.CJK_RANGES:
            if start <= char_code <= end:
                return True
        return False
    
    @classmethod
    def contains_chinese(cls, text: str) -> bool:
        """判断文本是否包含中文字符"""
        return any(cls.is_chinese_char(char) for char in text)
    
    @classmethod
    def count_chinese_chars(cls, text: str) -> int:
        """统计中文字符数量"""
        return sum(1 for char in text if cls.is_chinese_char(char))
    
    @classmethod
    def count_english_words(cls, text: str) -> int:
        """统计英文单词数量"""
        # 移除中文字符，只保留英文部分
        english_text = re.sub(r'[\u4e00-\u9fff]+', ' ', text)
        # 提取英文单词
        words = re.findall(r'[a-zA-Z]+', english_text)
        return len(words)
    
    @classmethod
    def detect_text_language(cls, text: str) -> str:
        """检测文本主要语言"""
        chinese_count = cls.count_chinese_chars(text)
        english_count = cls.count_english_words(text)
        
        if chinese_count > english_count:
            return "chinese"
        elif english_count > chinese_count:
            return "english"
        else:
            return "mixed"
    
    @classmethod
    def is_traditional_chinese(cls, text: str) -> Optional[bool]:
        """
        简单判断是否为繁体中文
        注意：这只是一个粗略的判断，不是100%准确
        """
        if not cls.contains_chinese(text):
            return None
        
        # 一些常见的繁体字特征
        traditional_indicators = [
            '議', '該', '課', '學', '機', '構', '權', '業', '處', '關',
            '現', '際', '個', '這', '過', '對', '會', '來', '為', '與',
            '無', '體', '時', '經', '開', '問', '題', '語', '說', '話',
            '讀', '書', '報', '紙', '電', '腦', '網', '絡', '資', '訊'
        ]
        
        # 一些常见的简体字特征
        simplified_indicators = [
            '议', '该', '课', '学', '机', '构', '权', '业', '处', '关',
            '现', '际', '个', '这', '过', '对', '会', '来', '为', '与',
            '无', '体', '时', '经', '开', '问', '题', '语', '说', '话',
            '读', '书', '报', '纸', '电', '脑', '网', '络', '资', '讯'
        ]
        
        traditional_score = sum(1 for char in traditional_indicators if char in text)
        simplified_score = sum(1 for char in simplified_indicators if char in text)
        
        if traditional_score > simplified_score:
            return True
        elif simplified_score > traditional_score:
            return False
        else:
            return None  # 无法确定
    
    @classmethod
    def validate_chinese_punctuation(cls, text: str) -> List[Tuple[int, str, str]]:
        """
        验证中文标点符号使用
        返回错误位置、错误字符和建议字符的列表
        """
        errors = []
        
        # 检查是否在中文文本中使用了英文标点
        chinese_parts = re.finditer(r'[\u4e00-\u9fff]+', text)
        
        for match in chinese_parts:
            start, end = match.span()
            # 检查中文文本前后的标点符号
            
            # 检查前面的字符
            if start > 0:
                prev_char = text[start - 1]
                if prev_char in [',', '.', '!', '?', ';', ':', '"', "'", '(', ')']:
                    # 找到对应的中文标点
                    for chinese_punct, english_punct in cls.CHINESE_PUNCTUATION.items():
                        if prev_char == english_punct or prev_char in english_punct:
                            errors.append((start - 1, prev_char, chinese_punct))
                            break
            
            # 检查后面的字符
            if end < len(text):
                next_char = text[end]
                if next_char in [',', '.', '!', '?', ';', ':', '"', "'", '(', ')']:
                    # 找到对应的中文标点
                    for chinese_punct, english_punct in cls.CHINESE_PUNCTUATION.items():
                        if next_char == english_punct or next_char in english_punct:
                            errors.append((end, next_char, chinese_punct))
                            break
        
        return errors
    
    @classmethod
    def calculate_fullwidth_chars(cls, text: str) -> int:
        """
        计算全角字符数量（用于段落缩进计算）
        中文字符和全角标点符号算作全角字符
        """
        fullwidth_count = 0
        
        for char in text:
            # 中文字符算作全角
            if cls.is_chinese_char(char):
                fullwidth_count += 1
            # 中文标点符号算作全角
            elif char in cls.CHINESE_PUNCTUATION:
                fullwidth_count += 1
            # 全角ASCII字符（U+FF00-U+FFEF）
            elif 0xFF00 <= ord(char) <= 0xFFEF:
                fullwidth_count += 1
        
        return fullwidth_count
    
    @classmethod
    def estimate_paragraph_indent(cls, text: str) -> float:
        """
        估算段落缩进（以全角字符为单位）
        这是一个简化的实现，实际缩进需要从Word文档的格式信息中获取
        """
        # 计算行首空白字符
        leading_spaces = len(text) - len(text.lstrip())
        
        if leading_spaces == 0:
            return 0.0
        
        # 粗略估算：假设一个空格相当于半个全角字符
        return leading_spaces * 0.5
    
    @classmethod
    def extract_quoted_text(cls, text: str) -> List[Tuple[int, int, str]]:
        """
        提取引用文本（用于检查引用格式）
        返回：[(开始位置, 结束位置, 引用内容), ...]
        """
        quotes = []
        
        # 查找中文引号「」
        pattern1 = re.compile(r'「([^」]*)」')
        for match in pattern1.finditer(text):
            quotes.append((match.start(), match.end(), match.group(1)))
        
        # 查找中文双引号『』
        pattern2 = re.compile(r'『([^』]*)』')
        for match in pattern2.finditer(text):
            quotes.append((match.start(), match.end(), match.group(1)))
        
        # 查找英文引号""
        pattern3 = re.compile(r'"([^"]*)"')
        for match in pattern3.finditer(text):
            quotes.append((match.start(), match.end(), match.group(1)))
        
        return sorted(quotes, key=lambda x: x[0])
    
    @classmethod
    def count_lines_in_quote(cls, quoted_text: str, chars_per_line: int = 32) -> int:
        """
        估算引用文本的行数（用于判断长短引文）
        """
        if not quoted_text.strip():
            return 0
        
        # 简单计算：字符数除以每行字符数
        char_count = len(quoted_text)
        line_count = (char_count + chars_per_line - 1) // chars_per_line
        
        # 考虑换行符
        explicit_lines = quoted_text.count('\n') + 1
        
        return max(line_count, explicit_lines)
    
    @classmethod
    def extract_heading_hierarchy(cls, text: str) -> Optional[Dict[str, any]]:
        """
        提取标题层次信息
        """
        text = text.strip()
        
        # 章级标题：第X章
        chapter_match = re.match(r'^第([一二三四五六七八九十\d]+)章\s*(.*)', text)
        if chapter_match:
            return {
                'level': 1,
                'type': 'chapter',
                'number': chapter_match.group(1),
                'title': chapter_match.group(2)
            }
        
        # 节级标题：第X节
        section_match = re.match(r'^第([一二三四五六七八九十\d]+)节\s*(.*)', text)
        if section_match:
            return {
                'level': 2,
                'type': 'section',
                'number': section_match.group(1),
                'title': section_match.group(2)
            }
        
        # 罗马数字标题：I. II. III.
        roman_match = re.match(r'^([IVX]+)\.\s*(.*)', text)
        if roman_match:
            return {
                'level': 3,
                'type': 'roman',
                'number': roman_match.group(1),
                'title': roman_match.group(2)
            }
        
        # 字母标题：A. B. C.
        alpha_match = re.match(r'^([A-Z])\.\s*(.*)', text)
        if alpha_match:
            return {
                'level': 4,
                'type': 'alpha',
                'number': alpha_match.group(1),
                'title': alpha_match.group(2)
            }
        
        # 数字标题：1. 2. 3.
        number_match = re.match(r'^(\d+)\.\s*(.*)', text)
        if number_match:
            return {
                'level': 5,
                'type': 'number',
                'number': number_match.group(1),
                'title': number_match.group(2)
            }
        
        return None