"""
测试 display.py - 显示格式化功能
"""

import pytest

from serial_tool.display import (
    DisplayMode,
    DataFormatter,
    bytes_to_hex,
    bytes_to_ascii,
    format_data,
    format_hex_dump,
)


class TestBytesToHex:
    """测试 bytes_to_hex"""

    def test_empty(self):
        """空数据"""
        assert bytes_to_hex(b"") == ""

    def test_single_byte(self):
        """单字节"""
        assert bytes_to_hex(b"\x00") == "00"
        assert bytes_to_hex(b"\xFF") == "FF"
        assert bytes_to_hex(b"\xAB") == "AB"

    def test_multiple_bytes(self):
        """多字节"""
        assert bytes_to_hex(b"\x01\x02\x03") == "01 02 03"

    def test_custom_separator(self):
        """自定义分隔符"""
        assert bytes_to_hex(b"\x01\x02", "-") == "01-02"
        assert bytes_to_hex(b"\x01\x02\x03", "") == "010203"


class TestBytesToAscii:
    """测试 bytes_to_ascii"""

    def test_printable(self):
        """可打印字符"""
        assert bytes_to_ascii(b"Hello") == "Hello"

    def test_non_printable(self):
        """不可打印字符"""
        assert bytes_to_ascii(b"\x00\x01\x02") == "..."

    def test_mixed(self):
        """混合字符"""
        assert bytes_to_ascii(b"A\x00B") == "A.B"

    def test_custom_replacement(self):
        """自定义替换字符"""
        assert bytes_to_ascii(b"\x00", "*") == "*"


class TestFormatData:
    """测试 format_data"""

    def test_hex_mode(self):
        """Hex 模式"""
        result = format_data(b"\x48\x65", DisplayMode.HEX, timestamp=False)
        assert "48 65" in result

    def test_ascii_mode(self):
        """ASCII 模式"""
        result = format_data(b"Hi", DisplayMode.ASCII, timestamp=False)
        assert "Hi" in result

    def test_both_mode(self):
        """双模式"""
        result = format_data(b"AB", DisplayMode.BOTH, timestamp=False)
        assert "41 42" in result
        assert "AB" in result

    def test_with_prefix(self):
        """带前缀"""
        result = format_data(b"test", DisplayMode.ASCII, timestamp=False, prefix="TX")
        assert "TX:" in result

    def test_with_timestamp(self):
        """带时间戳"""
        result = format_data(b"test", DisplayMode.ASCII, timestamp=True)
        assert "[" in result  # 时间戳格式 [HH:MM:SS.mmm]


class TestFormatHexDump:
    """测试 format_hex_dump"""

    def test_empty(self):
        """空数据"""
        assert format_hex_dump(b"") == ""

    def test_single_line(self):
        """单行"""
        result = format_hex_dump(b"Hello World!!!")
        assert "00000000" in result  # 地址
        assert "48 65 6C 6C 6F" in result  # Hex
        assert "Hello World!!!" in result  # ASCII

    def test_multiple_lines(self):
        """多行"""
        data = b"A" * 32
        result = format_hex_dump(data, bytes_per_line=16)
        lines = result.split("\n")
        assert len(lines) == 2
        assert "00000000" in lines[0]
        assert "00000010" in lines[1]


class TestDataFormatter:
    """测试 DataFormatter"""

    def test_init(self):
        """初始化"""
        formatter = DataFormatter()
        assert formatter.mode == DisplayMode.HEX
        assert formatter.timestamp is True
        assert formatter.show_direction is True

    def test_format(self):
        """格式化"""
        formatter = DataFormatter(mode=DisplayMode.ASCII, timestamp=False)
        result = formatter.format(b"test", "TX")
        assert "test" in result

    def test_set_mode(self):
        """设置模式"""
        formatter = DataFormatter()
        formatter.set_mode(DisplayMode.BOTH)
        assert formatter.mode == DisplayMode.BOTH

    def test_toggle_hex_ascii(self):
        """切换模式"""
        formatter = DataFormatter(mode=DisplayMode.HEX)
        
        # HEX -> ASCII
        mode = formatter.toggle_hex_ascii()
        assert mode == DisplayMode.ASCII
        
        # ASCII -> BOTH
        mode = formatter.toggle_hex_ascii()
        assert mode == DisplayMode.BOTH
        
        # BOTH -> HEX
        mode = formatter.toggle_hex_ascii()
        assert mode == DisplayMode.HEX
