"""
串口日志记录模块

提供发送/接收数据的日志记录功能
"""

import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional, TextIO


@dataclass
class LogEntry:
    """日志条目"""
    timestamp: str
    direction: str  # "TX" or "RX"
    port: str
    data_hex: str
    data_ascii: str
    length: int
    metadata: dict = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_bytes(
        cls,
        data: bytes,
        direction: str,
        port: str,
        metadata: dict = None,
    ) -> "LogEntry":
        """从字节数据创建日志条目"""
        return cls(
            timestamp=datetime.now().isoformat(),
            direction=direction,
            port=port,
            data_hex=data.hex(),
            data_ascii=_bytes_to_ascii(data),
            length=len(data),
            metadata=metadata or {},
        )


def _bytes_to_ascii(data: bytes) -> str:
    """字节转 ASCII（替换不可打印字符）"""
    result = []
    for b in data:
        if 32 <= b < 127:
            result.append(chr(b))
        elif b == 10:
            result.append("\\n")
        elif b == 13:
            result.append("\\r")
        elif b == 9:
            result.append("\\t")
        else:
            result.append(f"\\x{b:02x}")
    return "".join(result)


class SerialLogger:
    """串口日志记录器"""

    def __init__(
        self,
        log_dir: str = None,
        prefix: str = "serial",
        max_size_mb: float = 10.0,
        include_hex: bool = True,
        include_ascii: bool = True,
    ):
        """
        Args:
            log_dir: 日志目录，默认为当前目录下的 logs/
            prefix: 日志文件前缀
            max_size_mb: 单个日志文件最大大小 (MB)
            include_hex: 是否记录 Hex 格式
            include_ascii: 是否记录 ASCII 格式
        """
        self.log_dir = Path(log_dir or "logs")
        self.prefix = prefix
        self.max_size_bytes = int(max_size_mb * 1024 * 1024)
        self.include_hex = include_hex
        self.include_ascii = include_ascii

        self._file: Optional[TextIO] = None
        self._current_size = 0
        self._entry_count = 0

        # 创建日志目录
        self.log_dir.mkdir(parents=True, exist_ok=True)

    @property
    def current_file(self) -> Optional[Path]:
        """当前日志文件路径"""
        if self._file:
            return Path(self._file.name)
        return None

    def start(self) -> None:
        """开始记录"""
        if self._file is None:
            self._open_new_file()

    def stop(self) -> None:
        """停止记录"""
        if self._file:
            self._file.close()
            self._file = None

    def log(
        self,
        data: bytes,
        direction: str,
        port: str = "",
        metadata: dict = None,
    ) -> LogEntry:
        """
        记录数据
        
        Args:
            data: 字节数据
            direction: 方向 ("TX" 或 "RX")
            port: 端口名称
            metadata: 额外元数据
        
        Returns:
            LogEntry 日志条目
        """
        entry = LogEntry.from_bytes(data, direction, port, metadata)
        
        if self._file:
            self._write_entry(entry)
        
        self._entry_count += 1
        return entry

    def _open_new_file(self) -> None:
        """打开新日志文件"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.prefix}_{timestamp}.log"
        filepath = self.log_dir / filename
        
        self._file = open(filepath, "a", encoding="utf-8")
        self._current_size = 0
        
        # 写入文件头
        header = f"# Serial Log - {datetime.now().isoformat()}\n"
        self._file.write(header)
        self._current_size += len(header.encode())

    def _write_entry(self, entry: LogEntry) -> None:
        """写入日志条目"""
        if self._file is None:
            return

        # 检查文件大小
        if self._current_size >= self.max_size_bytes:
            self._rotate()

        # 格式化日志行
        parts = [f"[{entry.timestamp}]", entry.direction]
        if entry.port:
            parts.append(f"[{entry.port}]")
        
        if self.include_hex:
            parts.append(f"HEX:{entry.data_hex}")
        if self.include_ascii:
            parts.append(f"ASCII:{entry.data_ascii}")
        
        parts.append(f"({entry.length} bytes)")
        
        line = " ".join(parts) + "\n"
        
        self._file.write(line)
        self._file.flush()
        self._current_size += len(line.encode())

    def _rotate(self) -> None:
        """日志轮转"""
        if self._file:
            self._file.write(f"# Log rotated at {datetime.now().isoformat()}\n")
            self._file.close()
        self._open_new_file()

    def export_json(self, output_path: str = None) -> str:
        """
        导出为 JSON 格式
        
        Note: 这个方法返回提示，实际 JSON 导出需要读取日志文件
        """
        if output_path is None:
            output_path = str(self.log_dir / f"{self.prefix}_export.json")
        return f"JSON export path: {output_path}"

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
        return False
