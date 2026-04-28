#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF转换模块
负责网页元素提取和PDF转换
"""

import os
import re
import subprocess
import time
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse
from logger import get_logger

class PDFConverter:
    """PDF转换器"""

    def __init__(self, config):
        self.config = config
        self.logger = get_logger()
        self.process_config = config.get_process_config()
        self.edge_path = "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"

    def process_batch(self, urls):
        """批量处理URL"""
        results = {
            'success': 0,
            'failed': 0,
            'records': []
        }

        total = len(urls)
        max_workers = self.process_config.get('max_workers', 1)

        if max_workers > 1:
            from concurrent.futures import ThreadPoolExecutor, as_completed
            futures = {}
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                for url in urls:
                    future = executor.submit(self.process_single, url)
                    futures[future] = url

                for i, future in enumerate(as_completed(futures), 1):
                    url = futures[future]
                    record = future.result()
                    results['records'].append(record)
                    if record['result'] == '成功':
                        results['success'] += 1
                        self.logger.info(f"  [{i}/{total}] {url[:80]}... ✅ {record['duration']}s")
                    else:
                        results['failed'] += 1
                        self.logger.info(f"  [{i}/{total}] {url[:80]}... ❌ {record['error_reason'][:40]}")
        else:
            for i, url in enumerate(urls, 1):
                status_line = f"  [{i}/{total}] {url[:80]}..."
                record = self.process_single(url)
                results['records'].append(record)
                if record['result'] == '成功':
                    results['success'] += 1
                    self.logger.info(f"{status_line} ✅ {record['duration']}s")
                else:
                    results['failed'] += 1
                    self.logger.info(f"{status_line} ❌ {record['error_reason'][:40]}")

        return results

    def process_single(self, url):
        """处理单个URL（含重试，记录每次尝试的错误详情）"""
        start_time = time.time()
        record = {
            'url': url,
            'operation_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'result': '失败',
            'error_reason': '',
            'retry_count': 0,
            'duration': 0
        }

        last_error = ''
        for attempt in range(self.process_config['retry_count'] + 1):
            try:
                meta = self.extract_page_meta(url)
                pdf_path = self.convert_to_pdf(url, meta)

                if pdf_path:
                    record['result'] = '成功'
                    record['retry_count'] = attempt
                    record['duration'] = round(time.time() - start_time, 2)
                    return record
                else:
                    last_error = 'PDF生成失败'
                    record['retry_count'] = attempt + 1

            except Exception as e:
                # 根据错误类型生成更精确的描述
                err_msg = str(e)
                if '超时' in err_msg or 'Timeout' in err_msg:
                    last_error = f'处理超时(>{self.process_config["timeout"]}s)'
                elif 'Connection' in err_msg or 'connect' in err_msg.lower():
                    last_error = f'网络连接失败: {err_msg[:80]}'
                elif 'SSLError' in err_msg or 'ssl' in err_msg.lower():
                    last_error = f'SSL证书错误: {err_msg[:80]}'
                else:
                    last_error = err_msg[:100]
                record['retry_count'] = attempt + 1
                time.sleep(1)

        record['error_reason'] = last_error
        record['duration'] = round(time.time() - start_time, 2)
        return record

    def extract_page_meta(self, url):
        """提取网页元信息：标题、作者、出版单位、发表时间"""
        meta = {
            'url': url,
            'title': '',
            'author': '',
            'publisher': '',
            'publish_date': '',
            'domain': urlparse(url).netloc
        }

        try:
            import requests
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry
            from bs4 import BeautifulSoup

            session = requests.Session()
            retry_strategy = Retry(
                total=3,
                backoff_factor=0.5,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=['GET']
            )
            adapter = HTTPAdapter(max_retries=retry_strategy)
            session.mount('http://', adapter)
            session.mount('https://', adapter)

            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            }

            response = session.get(url, headers=headers, timeout=30)
            if response.encoding == 'ISO-8859-1':
                if response.apparent_encoding:
                    response.encoding = response.apparent_encoding
                else:
                    response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, 'html.parser')

            # 提取标题
            title_tag = soup.find('meta', property='og:title') or soup.find('meta', attrs={'name': 'title'})
            if title_tag:
                meta['title'] = title_tag.get('content', '')
            if not meta['title']:
                title_tag = soup.find('title')
                if title_tag:
                    meta['title'] = title_tag.string or ''

            # 提取作者
            author_tag = soup.find('meta', property='article:author') or \
                        soup.find('meta', attrs={'name': 'author'}) or \
                        soup.find('meta', attrs={'name': 'Author'})
            if author_tag:
                meta['author'] = author_tag.get('content', '')

            # 提取出版单位
            publisher_tag = soup.find('meta', property='og:site_name') or \
                           soup.find('meta', attrs={'name': 'publisher'})
            if publisher_tag:
                meta['publisher'] = publisher_tag.get('content', '')

            # 提取发表时间
            date_tag = soup.find('meta', property='article:published_time') or \
                      soup.find('meta', attrs={'name': 'publishdate'}) or \
                      soup.find('meta', attrs={'name': 'date'})
            if date_tag:
                meta['publish_date'] = date_tag.get('content', '')[:10]  # 取日期部分

        except Exception as e:
            self.logger.warning(f"  提取元信息失败 {url}: {e}")

        return meta

    def convert_to_pdf(self, url, meta):
        """调用Edge headless转换为PDF"""
        try:
            output_dir = Path(self.config.get('路径配置', 'PDF输出路径'))
            output_dir.mkdir(parents=True, exist_ok=True)

            # 生成文件名
            filename = self._generate_filename(url, meta)
            pdf_path = output_dir / filename

            # Edge headless命令
            cmd = [
                self.edge_path,
                '--headless',
                '--disable-gpu',
                '--print-to-pdf=' + str(pdf_path),
                '--run-all-compositor-stages-before-draw',
                url
            ]

            result = subprocess.run(
                cmd,
                timeout=self.process_config['timeout'],
                capture_output=True
            )

            if pdf_path.exists():
                # 在PDF首页前添加元信息（使用pypdf2或直接追加）
                self._add_meta_to_pdf(pdf_path, meta)
                return str(pdf_path)

        except subprocess.TimeoutExpired:
            raise Exception("超时")
        except Exception as e:
            raise Exception(f"Edge转换失败: {e}")

        return None

    def _generate_filename(self, url, meta):
        """生成PDF文件名：8位日期 + 网页标题（限32字符）"""
        date_str = datetime.now().strftime("%Y%m%d")
        # 获取标题，移除文件名非法字符，截取前32字符
        raw_title = meta.get('title', '').strip()
        if not raw_title:
            # 无标题时使用域名
            raw_title = urlparse(url).netloc
        # 替换非法字符
        safe_title = re.sub(r'[\\/:*?"<>|]', '_', raw_title)[:32]
        return f"{date_str}_{safe_title}.pdf"

    def _format_meta_for_pdf(self, meta):
        """格式化元信息为文本"""
        lines = [
            "=" * 60,
            "网页元信息",
            "=" * 60,
            f"URL: {meta.get('url', '')}",
            f"标题: {meta.get('title', '')}",
            f"作者: {meta.get('author', '')}",
            f"出版单位: {meta.get('publisher', '')}",
            f"发表时间: {meta.get('publish_date', '')}",
            f"抓取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 60,
            ""
        ]
        return '\n'.join(lines)

    def _add_meta_to_pdf(self, pdf_path, meta):
        """在PDF中添加元信息（通过创建覆盖页实现）"""
        try:
            from PyPDF2 import PdfReader, PdfWriter
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            import io

            # 注册中文字体（按优先级尝试）
            font_candidates = [
                ('/System/Library/Fonts/STHeiti Light.ttc', 'Heiti Light'),
                ('/System/Library/Fonts/Supplemental/Arial Unicode.ttf', 'Arial Unicode'),
                ('/Library/Fonts/Arial Unicode.ttf', 'Arial Unicode'),
                ('/System/Library/Fonts/PingFang.ttc', 'PingFang'),
            ]
            font_name = 'Helvetica'  # 默认
            for font_path, font_display_name in font_candidates:
                if os.path.exists(font_path):
                    try:
                        pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                        font_name = 'ChineseFont'
                        self.logger.debug(f"  → 已加载中文字体: {font_display_name}")
                        break
                    except Exception as e:
                        self.logger.debug(f"  字体 {font_path} 加载失败: {e}")
                        continue

            # 读取原PDF
            reader = PdfReader(str(pdf_path))
            writer = PdfWriter()

            # 创建元信息页
            packet = io.BytesIO()
            can = canvas.Canvas(packet)
            can.setFont(font_name, 10)

            y = 750
            for line in self._format_meta_for_pdf(meta).split('\n'):
                can.drawString(50, y, line)
                y -= 15

            can.save()
            packet.seek(0)

            meta_reader = PdfReader(packet)

            # 添加元信息页
            writer.add_page(meta_reader.pages[0])

            # 添加原PDF内容
            for page in reader.pages:
                writer.add_page(page)

            # 原子写入：先写临时文件再替换
            import tempfile
            fd, tmp_path = tempfile.mkstemp(suffix='.pdf', dir=str(pdf_path.parent))
            try:
                with os.fdopen(fd, 'wb') as f:
                    writer.write(f)
                os.replace(tmp_path, str(pdf_path))
            except Exception:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                raise

        except ImportError as e:
            # 如果缺少库，只记录日志
            self.logger.warning(f"  PDF元信息添加失败（缺少库: {e}），PDF已生成: {pdf_path}")
        except Exception as e:
            self.logger.warning(f"  PDF元信息添加失败（{e}），PDF已生成: {pdf_path}")
