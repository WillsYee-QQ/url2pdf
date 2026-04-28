#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""URL2PDF 40URL快速测试脚本"""
import sys, os, json, signal
sys.path.insert(0, '/Users/wills/.hermes/workspace/url2pdf/src')

from config_loader import ConfigLoader
from pdf_converter import PDFConverter

class TimeoutError(Exception):
    pass

def handler(signum, frame):
    raise TimeoutError("URL处理超时")

config = ConfigLoader()
converter = PDFConverter(config)
output_dir = "/Users/wills/AIClaw-Output/Hermes/url2pdf/Results"
os.makedirs(output_dir, exist_ok=True)

# 读取测试URL
with open('/Users/wills/.hermes/workspace/url2pdf/input/bookmarks/Edge/test_urls.json') as f:
    data = json.load(f)

urls = [(u['category'], u['url'], u['desc']) for u in data['urls']][:40]
print(f"测试URL数量: {len(urls)}\n")

results = []
URL_TIMEOUT = 60  # 每URL超时60秒

for i, (cat, url, desc) in enumerate(urls, 1):
    print(f"[{i:02d}/{len(urls)}] {desc}", end=' ... ', flush=True)
    signal.signal(signal.SIGALRM, handler)
    signal.alarm(URL_TIMEOUT)
    try:
        meta = converter.extract_page_meta(url)
        title = meta.get('title', '(无标题)')
        fname = converter._generate_filename(url, meta)
        signal.alarm(URL_TIMEOUT)
        pdf_path = converter.convert_to_pdf(url, meta)
        signal.alarm(0)
        if pdf_path and os.path.exists(pdf_path):
            size = os.path.getsize(pdf_path) / 1024 / 1024
            results.append((cat, url, desc, title[:40], fname, size, '成功'))
            print(f"✅ {size:.1f}M | {fname}")
        else:
            results.append((cat, url, desc, title[:40], '', 0, '失败'))
            print(f"❌ PDF生成失败")
    except TimeoutError:
        signal.alarm(0)
        results.append((cat, url, desc, '', '', 0, '超时'))
        print(f"⏰ 超时({URL_TIMEOUT}s)")
    except Exception as e:
        signal.alarm(0)
        err = str(e)[:50]
        results.append((cat, url, desc, '', '', 0, f'异常:{err}'))
        print(f"❌ {err}")

print(f"\n{'='*80}")
success = sum(1 for r in results if r[-1]=='成功')
failed = sum(1 for r in results if r[-1] not in ('成功', '超时'))
timeout = sum(1 for r in results if r[-1]=='超时')
print(f"测试完成: {success}/{len(results)} 成功 | {timeout} 超时 | {failed} 失败\n")

# 列出所有生成的PDF
pdfs = [r for r in results if r[-1]=='成功']
print(f"生成的PDF文件 ({len(pdfs)}个):")
for r in pdfs:
    print(f"  {r[5]:6.1f}M  {r[4]}")
print(f"\n总计: {sum(r[5] for r in pdfs):.1f} MB")
