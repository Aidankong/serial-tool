"""
测试 logger.py - 日志记录功能
"""

import os
import tempfile
from pathlib import Path

import pytest

from serial_tool.logger import LogEntry, SerialLogger


class TestLogEntry:
    """测试 LogEntry"""

    def test_from_bytes(self):
        """从字节创建"""
        entry = LogEntry.from_bytes(b"test", "TX", "COM1")
        
        assert entry.direction == "TX"
        assert entry.port == "COM1"
        assert entry.data_hex == "74657374"
        assert "test" in entry.data_ascii
        assert entry.length == 4

    def test_from_bytes_with_control_chars(self):
        """包含控制字符"""
        entry = LogEntry.from_bytes(b"\x00\x01\n\r", "RX", "COM2")
        
        assert entry.direction == "RX"
        assert "\\x00" in entry.data_ascii
        assert "\\n" in entry.data_ascii
        assert "\\r" in entry.data_ascii

    def test_to_json(self):
        """JSON 序列化"""
        entry = LogEntry.from_bytes(b"test", "TX", "COM1")
        json_str = entry.to_json()
        
        assert '"direction": "TX"' in json_str
        assert '"port": "COM1"' in json_str

    def test_metadata(self):
        """元数据"""
        entry = LogEntry.from_bytes(
            b"test", "TX", "COM1",
            metadata={"baudrate": 115200}
        )
        
        assert entry.metadata["baudrate"] == 115200


class TestSerialLogger:
    """测试 SerialLogger"""

    def test_init(self):
        """初始化"""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = SerialLogger(log_dir=tmpdir)
            assert logger.log_dir == Path(tmpdir)

    def test_start_stop(self):
        """启动和停止"""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = SerialLogger(log_dir=tmpdir)
            logger.start()
            
            assert logger._file is not None
            saved_file = logger.current_file
            assert saved_file is not None
            
            logger.stop()
            assert logger._file is None

    def test_context_manager(self):
        """上下文管理器"""
        with tempfile.TemporaryDirectory() as tmpdir:
            with SerialLogger(log_dir=tmpdir) as logger:
                assert logger._file is not None
            
            assert logger._file is None

    def test_log_entry(self):
        """记录日志"""
        with tempfile.TemporaryDirectory() as tmpdir:
            with SerialLogger(log_dir=tmpdir) as logger:
                entry = logger.log(b"test", "TX", "COM1")
                
                assert entry.direction == "TX"
                assert logger._entry_count == 1

    def test_log_file_content(self):
        """日志文件内容"""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = None
            with SerialLogger(log_dir=tmpdir, prefix="test") as logger:
                logger.log(b"Hello", "TX", "COM1")
                log_file = logger.current_file
            
            # 读取日志文件
            content = log_file.read_text()
            
            assert "TX" in content
            assert "48656c6c6f" in content  # "Hello" in hex

    def test_hex_toggle(self):
        """Hex 记录开关"""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = None
            # 不记录 Hex
            with SerialLogger(log_dir=tmpdir, include_hex=False) as logger:
                logger.log(b"test", "TX", "COM1")
                log_file = logger.current_file
            
            content = log_file.read_text()
            assert "HEX:" not in content

    def test_ascii_toggle(self):
        """ASCII 记录开关"""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = None
            # 不记录 ASCII
            with SerialLogger(log_dir=tmpdir, include_ascii=False) as logger:
                logger.log(b"test", "TX", "COM1")
                log_file = logger.current_file
            
            content = log_file.read_text()
            assert "ASCII:" not in content

    def test_rotation(self):
        """日志轮转"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 设置很小的最大大小
            logger = SerialLogger(
                log_dir=tmpdir,
                max_size_mb=0.00001,  # ~10 bytes
            )
            logger.start()
            
            # 写入足够触发轮转的数据
            for i in range(10):
                logger.log(b"x" * 100, "TX", "COM1")
            
            logger.stop()
            
            # 检查日志目录中的文件数
            log_files = list(Path(tmpdir).glob("*.log"))
            assert len(log_files) >= 2  # 至少轮转一次
