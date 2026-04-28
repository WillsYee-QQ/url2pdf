#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置加载模块
负责读取和管理项目配置文件
"""

import os
import configparser
from pathlib import Path

class ConfigLoader:
    """配置加载器"""

    def __init__(self):
        self.config_dir = (Path(__file__).resolve().parent.parent / "config")
        self.base_dir = self.config_dir.parent
        self.config = configparser.ConfigParser()
        self._load_config()

    def _load_config(self):
        """加载配置文件"""
        project_config = self.config_dir / "项目配置.txt"
        if project_config.exists():
            self.config.read(project_config, encoding='utf-8')
        else:
            raise FileNotFoundError(f"配置文件不存在: {project_config}")

    def get(self, section, key, fallback=None):
        """获取配置项"""
        return self.config.get(section, key, fallback=fallback)

    def get_int(self, section, key, fallback=0):
        """获取整数配置项"""
        return self.config.getint(section, key, fallback=fallback)

    def get_paths(self):
        """获取所有路径配置"""
        return {
            'pdf_output': self.get('路径配置', 'PDF输出路径'),
            'edge_bookmark_dir': self.get('路径配置', 'Edge书签目录'),
            'safari_bookmark_dir': self.get('路径配置', 'Safari书签目录'),
            'process_record': self.get('路径配置', '处理记录路径'),
            'history_dir': self.get('路径配置', '历史书签目录'),
        }

    def get_process_config(self):
        """获取处理配置"""
        return {
            'timeout': self.get_int('处理配置', '单URL超时秒数'),
            'max_workers': self.get_int('处理配置', '最大并发数'),
            'retry_count': self.get_int('处理配置', '重试次数'),
        }

    def get_blocklist(self):
        """获取屏蔽名单"""
        blocklist = []
        blocklist_file = self.config_dir / "屏蔽名单.txt"
        if blocklist_file.exists():
            with open(blocklist_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        parts = line.split('|')
                        if len(parts) >= 3:
                            blocklist.append({
                                'url': parts[0],
                                'reason': parts[1],
                                'max_retries': int(parts[2])
                            })
        return blocklist

    def ensure_dirs(self):
        """确保必要目录存在"""
        paths = self.get_paths()
        for key, path in paths.items():
            if path:
                Path(path).mkdir(parents=True, exist_ok=True)
