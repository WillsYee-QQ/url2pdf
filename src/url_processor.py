#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
URL处理模块
负责URL去重、屏蔽检查等
"""

from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from logger import get_logger

class URLProcessor:
    """URL处理器"""

    def __init__(self, config):
        self.config = config
        self.logger = get_logger()
        self.blocklist = config.get_blocklist()

    def process_urls(self, urls):
        """处理URL列表：去重+验证+屏蔽检查"""
        unique_urls = list(set(urls))

        valid = []
        blocked = []
        invalid = []

        for url in unique_urls:
            if not self._is_valid_url(url):
                invalid.append({
                    'url': url,
                    'reason': 'URL格式无效',
                    'status': '已屏蔽'
                })
            elif block_info := self._check_blocklist(url):
                blocked.append({
                    'url': url,
                    'reason': block_info['reason'],
                    'status': '已屏蔽'
                })
            else:
                valid.append(url)

        # 无效URL合并到屏蔽列表
        if invalid:
            blocked.extend(invalid)

        return {
            'valid': valid,
            'blocked': blocked
        }

    @staticmethod
    def _is_valid_url(url):
        """验证URL格式是否有效"""
        try:
            parsed = urlparse(url)
            return parsed.scheme in ('http', 'https') and bool(parsed.netloc)
        except Exception:
            return False

    def _check_blocklist(self, url):
        """检查URL是否在屏蔽名单中（按域名精确匹配）"""
        parsed = urlparse(url)
        hostname = parsed.netloc.lower()
        # 移除 www. 前缀以便匹配
        hostname_normalized = hostname[4:] if hostname.startswith('www.') else hostname

        for item in self.blocklist:
            pattern = item['url'].lower().strip()
            # 如果屏蔽项是域名关键词（无协议头），匹配主机名
            if not pattern.startswith('http'):
                if hostname_normalized == pattern or hostname_normalized.endswith('.' + pattern):
                    return item
            else:
                # 完整URL匹配
                block_hostname = urlparse(pattern).netloc.lower()
                if hostname_normalized == block_hostname:
                    return item
        return None

    def skip_already_processed(self, urls):
        """过滤已成功处理的URL，避免重复转换"""
        # 从处理记录中读取已成功的URL
        succeeded = set()
        record_path = Path(self.config.get('路径配置', '处理记录路径'))
        if record_path.exists():
            try:
                with open(record_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        if '| 成功 |' in line:
                            parts = line.split('|')
                            if len(parts) >= 2:
                                succeeded.add(parts[1].strip())
            except Exception:
                pass

        # 同时检查PDF输出目录中已存在的文件
        pdf_dir = Path(self.config.get('路径配置', 'PDF输出路径'))
        if pdf_dir.exists():
            for pdf_file in pdf_dir.glob("*.pdf"):
                succeeded.add(str(pdf_file))

        remaining = [u for u in urls if u not in succeeded]
        skipped = len(urls) - len(remaining)
        if skipped > 0:
            self.logger.info(f"  → 跳过已处理 {skipped} 个URL，剩余 {len(remaining)} 个待处理")
        return remaining

    def generate_record(self, url, result, error_msg=None, retry_count=0, duration=0):
        """生成处理记录"""
        return {
            'url': url,
            'operation_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'result': result,  # 成功/失败/已屏蔽
            'error_reason': error_msg or '',
            'retry_count': retry_count,
            'duration': duration  # 秒
        }
