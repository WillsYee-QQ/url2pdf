#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一日志模块
同时输出到控制台和文件，满足 NF3 需求
"""

import logging
import sys
from pathlib import Path
from datetime import datetime

_logger = None


def get_logger(name='url2pdf', log_dir=None):
    """获取配置好的 logger 实例（单例模式）"""
    global _logger
    if _logger is not None:
        return _logger

    _logger = logging.getLogger(name)
    _logger.setLevel(logging.DEBUG)

    # 控制台 handler（INFO 级别，进度可见 NF2）
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter('%(message)s'))
    _logger.addHandler(console)

    # 文件 handler（DEBUG 级别，详细日志 NF3）
    if log_dir is None:
        log_dir = Path(__file__).resolve().parent.parent / 'output' / 'logs'
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"url2pdf_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    file_handler = logging.FileHandler(str(log_file), encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s [%(levelname)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    ))
    _logger.addHandler(file_handler)

    return _logger
