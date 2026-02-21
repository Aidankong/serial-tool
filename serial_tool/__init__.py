"""
Serial Tool - 跨平台串口调试工具

功能：
- 多端口同时连接
- Hex/ASCII 双模式显示
- 发送/接收日志记录
- 命令行界面
"""

__version__ = "0.1.0"
__author__ = "OpenClaw Team"

from .core import SerialConnection, SerialManager
from .display import DisplayMode, format_data
from .logger import SerialLogger

__all__ = [
    "SerialConnection",
    "SerialManager",
    "DisplayMode",
    "format_data",
    "SerialLogger",
]
