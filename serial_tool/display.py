"""
数据显示模块

提供 Hex/ASCII 双模式显示
"""

from datetime import datetime
from enum import Enum
from typing import Optional


class DisplayMode(Enum):
    """显示模式"""
    HEX = "hex"
    ASCII = "ascii"
    BOTH = "both"


def bytes_to_hex(data: bytes, separator: str = " ") -> str:
    """字节转十六进制字符串"""
    return separator.join(f"{b:02X}" for b in data)


def bytes_to_ascii(data: bytes, replace_non_printable: str = ".") -> str:
    """字节转 ASCII 字符串"""
    result = []
    for b in data:
        if 32 <= b < 127:  # 可打印 ASCII
            result.append(chr(b))
        else:
            result.append(replace_non_printable)
    return "".join(result)


def format_data(
    data: bytes,
    mode: DisplayMode = DisplayMode.HEX,
    timestamp: bool = True,
    prefix: str = "",
) -> str:
    """
    格式化数据输出
    
    Args:
        data: 原始字节数据
        mode: 显示模式
        timestamp: 是否添加时间戳
        prefix: 行前缀 (如 "TX" 或 "RX")
    
    Returns:
        格式化的字符串
    """
    parts = []
    
    if timestamp:
        parts.append(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}]")
    
    if prefix:
        parts.append(f"{prefix}:")
    
    if mode == DisplayMode.HEX:
        parts.append(bytes_to_hex(data))
    elif mode == DisplayMode.ASCII:
        parts.append(bytes_to_ascii(data))
    else:  # BOTH
        parts.append(f"{bytes_to_hex(data)}  |{bytes_to_ascii(data)}|")
    
    return " ".join(parts)


def format_hex_dump(data: bytes, bytes_per_line: int = 16) -> str:
    """
    生成 Hex Dump 格式输出
    
    类似于 xxd 或 hexdump -C 的输出格式
    """
    lines = []
    length = len(data)
    
    for offset in range(0, length, bytes_per_line):
        chunk = data[offset:offset + bytes_per_line]
        
        # 地址
        addr = f"{offset:08X}"
        
        # Hex 部分
        hex_parts = []
        for i, b in enumerate(chunk):
            hex_parts.append(f"{b:02X}")
            if i == bytes_per_line // 2 - 1:
                hex_parts.append("")
        hex_str = " ".join(hex_parts)
        
        # ASCII 部分
        ascii_str = bytes_to_ascii(chunk)
        
        lines.append(f"{addr}  {hex_str:<{bytes_per_line * 3}}  |{ascii_str}|")
    
    return "\n".join(lines)


class DataFormatter:
    """数据格式化器"""

    def __init__(
        self,
        mode: DisplayMode = DisplayMode.HEX,
        timestamp: bool = True,
        show_direction: bool = True,
    ):
        self.mode = mode
        self.timestamp = timestamp
        self.show_direction = show_direction

    def format(self, data: bytes, direction: str = "") -> str:
        """格式化数据"""
        prefix = direction if self.show_direction else ""
        return format_data(
            data,
            mode=self.mode,
            timestamp=self.timestamp,
            prefix=prefix,
        )

    def set_mode(self, mode: DisplayMode) -> None:
        """设置显示模式"""
        self.mode = mode

    def toggle_hex_ascii(self) -> DisplayMode:
        """在 HEX 和 ASCII 之间切换"""
        if self.mode == DisplayMode.HEX:
            self.mode = DisplayMode.ASCII
        elif self.mode == DisplayMode.ASCII:
            self.mode = DisplayMode.BOTH
        else:
            self.mode = DisplayMode.HEX
        return self.mode
