#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Turabian 格式校验系统主程序
根据正道福音神学院《中文格式 (Turabian 第九版) 指南》进行Word文档格式校验
"""

import os
import sys
import logging
import argparse
from pathlib import Path

# 添加src目录到Python路径
current_dir = Path(__file__).parent
src_dir = current_dir / "src"
sys.path.insert(0, str(src_dir))

from monitors.file_monitor import FileMonitor
from checker.document_parser import DocumentParser
from checker.rule_engine import RuleEngine
from checker.report_generator import ReportGenerator

def setup_logging(log_level=logging.INFO):
    """设置日志配置"""
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('turabian_checker.log', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

def main():
    """主程序入口"""
    parser = argparse.ArgumentParser(description='Turabian格式校验系统')
    parser.add_argument('--input-dir', '-i', default='./input', 
                       help='待检查的Word文件目录 (默认: ./input)')
    parser.add_argument('--output-dir', '-o', default='./output',
                       help='校验结果输出目录 (默认: ./output)')
    parser.add_argument('--watch', '-w', action='store_true',
                       help='监控模式：持续监控input目录中的文件变化')
    parser.add_argument('--check-file', '-f', 
                       help='检查指定的单个Word文件')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='详细输出模式')
    
    args = parser.parse_args()
    
    # 设置日志级别
    log_level = logging.DEBUG if args.verbose else logging.INFO
    setup_logging(log_level)
    
    logger = logging.getLogger(__name__)
    logger.info("启动Turabian格式校验系统")
    
    # 创建必要的目录
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    input_dir.mkdir(exist_ok=True)
    output_dir.mkdir(exist_ok=True)
    
    # 初始化核心组件
    parser = DocumentParser()
    rule_engine = RuleEngine()
    report_generator = ReportGenerator(output_dir)
    
    def check_document(file_path):
        """检查单个文档"""
        try:
            logger.info(f"开始检查文档: {file_path}")
            
            # 解析文档
            doc_info = parser.parse_document(file_path)
            
            # 执行规则检查
            validation_results = rule_engine.validate_document(doc_info)
            
            # 生成报告
            report_path = report_generator.generate_report(
                file_path, validation_results
            )
            
            logger.info(f"校验完成，报告保存至: {report_path}")
            return report_path
            
        except Exception as e:
            logger.error(f"检查文档时出错: {e}")
            return None
    
    if args.check_file:
        # 单文件检查模式
        file_path = Path(args.check_file)
        if not file_path.exists():
            logger.error(f"文件不存在: {file_path}")
            sys.exit(1)
        
        if not file_path.suffix.lower() in ['.docx', '.doc']:
            logger.error(f"不支持的文件格式: {file_path.suffix}")
            sys.exit(1)
            
        check_document(file_path)
        
    elif args.watch:
        # 监控模式
        logger.info(f"开始监控目录: {input_dir}")
        
        def on_file_added(file_path):
            """文件添加或修改时的回调"""
            if file_path.suffix.lower() in ['.docx', '.doc']:
                check_document(file_path)
        
        monitor = FileMonitor(input_dir, on_file_added)
        try:
            monitor.start()
            logger.info("文件监控已启动，按Ctrl+C退出")
            while True:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("收到停止信号，正在关闭监控...")
            monitor.stop()
            
    else:
        # 批处理模式：检查input目录中的所有Word文件
        logger.info(f"批处理模式：检查目录 {input_dir} 中的所有Word文件")
        
        word_files = []
        for ext in ['*.docx', '*.doc']:
            word_files.extend(input_dir.glob(ext))
        
        if not word_files:
            logger.warning(f"在目录 {input_dir} 中未找到Word文件")
            return
            
        for file_path in word_files:
            check_document(file_path)
        
        logger.info(f"批处理完成，共检查了 {len(word_files)} 个文件")

if __name__ == "__main__":
    main()