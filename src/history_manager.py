#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
历史归档模块
负责处理记录和历史书签管理
"""

import os
import shutil
import tempfile
from pathlib import Path
from datetime import datetime
from logger import get_logger

class HistoryManager:
    """历史归档管理器"""

    def __init__(self, config):
        self.config = config
        self.logger = get_logger()
        self.paths = config.get_paths()

    def archive(self, results):
        """归档处理结果"""
        # 更新处理记录
        self._update_process_record(results)

        # 移动历史书签
        self._move_to_history(results)

    def _update_process_record(self, results):
        """更新处理记录文件"""
        record_path = Path(self.paths['process_record'])
        record_path.parent.mkdir(parents=True, exist_ok=True)

        # 读取现有记录（如果存在）
        existing_records = []
        if record_path.exists():
            with open(record_path, 'r', encoding='utf-8') as f:
                content = f.read()
                # 解析现有记录（跳过表头和分隔行）
                lines = content.split('\n')
                for line in lines:
                    stripped = line.strip()
                    # 跳过表头、分隔行和空行
                    if stripped and not stripped.startswith('#') and not stripped.startswith('---') and not stripped.startswith('格式'):
                        existing_records.append(line)

        # 构建新记录（F8：记录所有URL处理详情，包括成功/失败/已屏蔽）
        new_records = []
        for record in results.get('records', []):
            new_records.append(self._format_record_line(record))

        for blocked in results.get('blocked', []):
            new_records.append(self._format_blocked_line(blocked))

        # 原子写入：先写临时文件，再替换
        record_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            suffix='.md', prefix='.tmp_',
            dir=str(record_path.parent)
        )
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                f.write("# URL2PDF 处理记录\n")
                f.write("# 生成时间: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\n")
                f.write("# 格式：URL | 操作时间 | 处理结果 | 失败原因 | 失败次数 | 处理时长(秒)\n")
                f.write("-" * 120 + "\n")
                for line in existing_records:
                    f.write(line + "\n")
                for line in new_records:
                    f.write(line + "\n")
            os.replace(tmp_path, str(record_path))
        except Exception:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def _format_record_line(self, record):
        """格式化成功记录行"""
        return f"| {record.get('url', '')} | {record.get('operation_time', '')} | {record.get('result', '')} | {record.get('error_reason', '')} | {record.get('retry_count', 0)} | {record.get('duration', 0)} |"

    def _format_blocked_line(self, blocked):
        """格式化屏蔽记录行"""
        return f"| {blocked.get('url', '')} | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 已屏蔽 | {blocked.get('reason', '')} | 0 | 0 |"

    def _move_to_history(self, results):
        """移动已处理的书签文件到历史目录"""
        history_dir = Path(self.paths['history_dir'])
        history_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # 移动Edge书签存档文件（同一批次放入同一子目录）
        edge_dir = Path(self.paths['edge_bookmark_dir'])
        if edge_dir.exists():
            files = list(edge_dir.glob("*.txt"))
            if files:
                dst_dir = history_dir / f"Edge_{timestamp}"
                dst_dir.mkdir(parents=True, exist_ok=True)
                for file in files:
                    shutil.move(str(file), str(dst_dir / file.name))
                self.logger.info(f"  → Edge书签已归档: {dst_dir}")

        # 移动Safari书签文件
        safari_dir = Path(self.paths['safari_bookmark_dir'])
        if safari_dir.exists():
            files = list(safari_dir.glob("*.html"))
            if files:
                dst_dir = history_dir / f"Safari_{timestamp}"
                dst_dir.mkdir(parents=True, exist_ok=True)
                for file in files:
                    shutil.move(str(file), str(dst_dir / file.name))
                self.logger.info(f"  → Safari书签已归档: {dst_dir}")

    def generate_report(self, results):
        """生成处理报告"""
        report = []
        report.append("=" * 60)
        report.append("URL2PDF 处理报告")
        report.append("=" * 60)
        report.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        report.append(f"总URL数: {len(results.get('records', []))}")
        report.append(f"成功: {results.get('success', 0)}")
        report.append(f"失败: {results.get('failed', 0)}")
        report.append(f"屏蔽: {len(results.get('blocked', []))}")
        report.append("")

        if results.get('failed', 0) > 0:
            report.append("失败详情:")
            for record in results.get('records', []):
                if record.get('result') == '失败':
                    report.append(f"  - {record.get('url')}: {record.get('error_reason')}")

        return '\n'.join(report)
