#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
URL2PDF 主程序入口
版本：v1.0
日期：2026-04-26
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config_loader import ConfigLoader
from logger import get_logger
from bookmark_reader import BookmarkReader
from url_processor import URLProcessor
from pdf_converter import PDFConverter
from history_manager import HistoryManager

class URL2PDF:
    """URL2PDF 主类"""

    def __init__(self):
        self.config = ConfigLoader()
        self.logger = get_logger()
        self.bookmark_reader = BookmarkReader(self.config)
        self.url_processor = URLProcessor(self.config)
        self.pdf_converter = PDFConverter(self.config)
        self.history_manager = HistoryManager(self.config)

    def run(self):
        """执行主流程"""
        self.logger.info("=" * 60)
        self.logger.info("URL2PDF 开始执行")
        self.logger.info("=" * 60)

        # Step 1: Edge书签存档
        self.logger.info("\n[Step 1] Edge书签存档...")
        edge_urls = self.bookmark_reader.save_edge_bookmarks()
        self.logger.info(f"  → Edge书签存档完成，共 {len(edge_urls)} 个URL")

        # Step 2: 读取书签
        self.logger.info("\n[Step 2] 读取书签...")
        all_urls = self.bookmark_reader.read_all_bookmarks()
        self.logger.info(f"  → 读取完成，共 {len(all_urls)} 个URL")

        # Step 3: URL处理（去重+屏蔽检查）
        self.logger.info("\n[Step 3] URL处理...")
        processed_urls = self.url_processor.process_urls(all_urls)
        self.logger.info(f"  → 处理完成，{len(processed_urls['valid'])} 个有效URL，{len(processed_urls['blocked'])} 个被屏蔽")
        for blocked in processed_urls['blocked']:
            self.logger.info(f"    屏蔽: {blocked['url']} — {blocked['reason']}")

        # Step 3.5: 增量处理 — 跳过已成功转换的URL
        self.logger.info("\n[Step 3.5] 增量检查...")
        to_process = self.url_processor.skip_already_processed(processed_urls['valid'])

        # Step 4: 网页元素提取+转PDF
        self.logger.info("\n[Step 4] 网页元素提取+转PDF...")
        results = self.pdf_converter.process_batch(to_process)
        self.logger.info(f"  → PDF转换完成，成功 {results['success']} 个，失败 {results['failed']} 个")

        # Step 5: 结果归档
        self.logger.info("\n[Step 5] 结果归档...")
        results['blocked'] = processed_urls['blocked']
        self.history_manager.archive(results)
        self.logger.info("  → 归档完成")

        self.logger.info("\n" + "=" * 60)
        self.logger.info("URL2PDF 执行完成")
        self.logger.info("=" * 60)

        return results

if __name__ == "__main__":
    app = URL2PDF()
    app.run()
