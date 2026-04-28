#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
书签读取模块
负责读取Edge和Safari书签文件
"""

import json
import re
from pathlib import Path
from bs4 import BeautifulSoup
from logger import get_logger

class BookmarkReader:
    """书签读取器"""

    def __init__(self, config):
        self.config = config
        self.logger = get_logger()
        self.edge_source = Path.home() / "Library/Application Support/Microsoft Edge/Default/Bookmarks"

    def save_edge_bookmarks(self):
        """读取Edge书签并存档到input目录"""
        urls = self._read_edge_bookmark(self.edge_source)
        edge_dir = Path(self.config.get('路径配置', 'Edge书签目录'))
        edge_dir.mkdir(parents=True, exist_ok=True)

        # 存档为文件
        archive_file = edge_dir / f"edge_bookmarks_{self._get_timestamp()}.txt"
        with open(archive_file, 'w', encoding='utf-8') as f:
            for url in urls:
                f.write(url + '\n')

        return urls

    def _read_edge_bookmark(self, file_path):
        """读取Edge书签JSON文件，提取所有URL"""
        urls = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            urls = self._extract_urls_from_json(data)
        except Exception as e:
            self.logger.warning(f"  读取Edge书签失败 {e}")

        return urls

    def _extract_urls_from_json(self, obj):
        """递归从Edge书签JSON中提取所有URL"""
        urls = []
        if isinstance(obj, dict):
            if obj.get('type') == 'url' and obj.get('url'):
                urls.append(obj['url'])
            for value in obj.values():
                if isinstance(value, (dict, list)):
                    urls.extend(self._extract_urls_from_json(value))
        elif isinstance(obj, list):
            for item in obj:
                urls.extend(self._extract_urls_from_json(item))
        return urls

    def read_all_bookmarks(self):
        """读取所有书签文件（Edge存档 + Safari导入）"""
        urls = []

        # 读取Edge存档
        edge_dir = Path(self.config.get('路径配置', 'Edge书签目录'))
        if edge_dir.exists():
            for file in edge_dir.glob("*.txt"):
                urls.extend(self._read_txt_file(file))

        # 读取Safari书签
        safari_dir = Path(self.config.get('路径配置', 'Safari书签目录'))
        if safari_dir.exists():
            for file in safari_dir.glob("*.html"):
                urls.extend(self._read_html_bookmark(file))

        return list(set(urls))  # 去重

    def _read_txt_file(self, file_path):
        """读取TXT格式书签"""
        urls = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and line.startswith('http'):
                    urls.append(line)
        return urls

    def _read_html_bookmark(self, file_path):
        """读取HTML格式书签（如Safari导出）"""
        urls = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                soup = BeautifulSoup(f, 'html.parser')
            for a in soup.find_all('a'):
                href = a.get('href')
                if href and href.startswith('http'):
                    urls.append(href)
        except Exception as e:
            self.logger.warning(f"  读取Safari书签失败 {e}")

        return urls

    def _get_timestamp(self):
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y%m%d_%H%M%S")
