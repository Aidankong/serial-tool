"""
测试 core.py - 串口核心功能
"""

import threading
import time
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

from serial_tool.core import (
    ConnectionStatus,
    PortInfo,
    SerialConfig,
    SerialConnection,
    SerialManager,
)


class TestSerialConfig:
    """测试 SerialConfig"""

    def test_default_config(self):
        """默认配置"""
        config = SerialConfig()
        assert config.baudrate == 115200
        assert config.bytesize == 8
        assert config.parity == "N"
        assert config.stopbits == 1.0
        assert config.timeout == 1.0

    def test_custom_config(self):
        """自定义配置"""
        config = SerialConfig(
            baudrate=9600,
            bytesize=7,
            parity="E",
            stopbits=2.0,
        )
        assert config.baudrate == 9600
        assert config.bytesize == 7
        assert config.parity == "E"
        assert config.stopbits == 2.0

    def test_available_baudrates(self):
        """可用波特率列表"""
        assert 9600 in SerialConfig.BAUDRATES
        assert 115200 in SerialConfig.BAUDRATES
        assert 921600 in SerialConfig.BAUDRATES


class TestPortInfo:
    """测试 PortInfo"""

    def test_from_port(self):
        """从端口对象创建"""
        mock_port = MagicMock()
        mock_port.device = "/dev/ttyUSB0"
        mock_port.description = "USB Serial"
        mock_port.hwid = "USB VID:PID=1234:5678"

        info = PortInfo.from_port(mock_port)
        assert info.device == "/dev/ttyUSB0"
        assert info.description == "USB Serial"
        assert info.hwid == "USB VID:PID=1234:5678"


class TestSerialConnection:
    """测试 SerialConnection"""

    def test_init(self):
        """初始化"""
        conn = SerialConnection("/dev/ttyUSB0")
        assert conn.port == "/dev/ttyUSB0"
        assert conn.status == ConnectionStatus.DISCONNECTED
        assert not conn.is_connected
        assert conn.error is None

    def test_init_with_config(self):
        """带配置初始化"""
        config = SerialConfig(baudrate=9600)
        conn = SerialConnection("/dev/ttyUSB0", config=config)
        assert conn.config.baudrate == 9600

    def test_connect_success(self):
        """连接成功"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_instance = MagicMock()
            mock_instance.is_open = True
            mock_serial.return_value = mock_instance

            conn = SerialConnection("/dev/ttyUSB0")
            result = conn.connect()

            assert result is True
            assert conn.is_connected
            assert conn.status == ConnectionStatus.CONNECTED

    def test_connect_failure(self):
        """连接失败"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_serial.side_effect = Exception("Port not found")

            conn = SerialConnection("/dev/ttyUSB0")
            result = conn.connect()

            assert result is False
            assert conn.status == ConnectionStatus.ERROR
            assert "Port not found" in conn.error

    def test_disconnect(self):
        """断开连接"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_instance = MagicMock()
            mock_instance.is_open = True
            mock_serial.return_value = mock_instance

            conn = SerialConnection("/dev/ttyUSB0")
            conn.connect()
            conn.disconnect()

            assert not conn.is_connected
            assert conn.status == ConnectionStatus.DISCONNECTED
            mock_instance.close.assert_called_once()

    def test_send_success(self):
        """发送成功"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_instance = MagicMock()
            mock_instance.is_open = True
            mock_instance.in_waiting = 0
            mock_serial.return_value = mock_instance

            received = []

            def on_data(data, direction):
                received.append((data, direction))

            conn = SerialConnection("/dev/ttyUSB0", on_data=on_data)
            conn.connect()
            result = conn.send(b"test")

            assert result is True
            mock_instance.write.assert_called_once_with(b"test")
            assert received == [(b"test", "TX")]

    def test_send_disconnected(self):
        """断开状态发送"""
        conn = SerialConnection("/dev/ttyUSB0")
        result = conn.send(b"test")
        assert result is False

    def test_send_failure(self):
        """发送失败"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_instance = MagicMock()
            mock_instance.is_open = True
            mock_instance.in_waiting = 0
            mock_instance.write.side_effect = Exception("Write error")
            mock_serial.return_value = mock_instance

            conn = SerialConnection("/dev/ttyUSB0")
            conn.connect()
            result = conn.send(b"test")

            assert result is False
            assert conn.status == ConnectionStatus.ERROR

    def test_list_ports(self):
        """列出串口"""
        with patch("serial_tool.core.list_ports.comports") as mock_comports:
            mock_port = MagicMock()
            mock_port.device = "/dev/ttyUSB0"
            mock_port.description = "Test Port"
            mock_port.hwid = "1234"
            mock_comports.return_value = [mock_port]

            ports = SerialConnection.list_ports()
            assert len(ports) == 1
            assert ports[0].device == "/dev/ttyUSB0"


class TestSerialManager:
    """测试 SerialManager"""

    def test_add_port(self):
        """添加端口"""
        manager = SerialManager()
        conn = manager.add_port("/dev/ttyUSB0")

        assert "/dev/ttyUSB0" in manager.connections
        assert conn.port == "/dev/ttyUSB0"

    def test_add_port_duplicate(self):
        """重复添加端口"""
        manager = SerialManager()
        manager.add_port("/dev/ttyUSB0")

        with pytest.raises(ValueError, match="already exists"):
            manager.add_port("/dev/ttyUSB0")

    def test_remove_port(self):
        """移除端口"""
        manager = SerialManager()
        manager.add_port("/dev/ttyUSB0")
        manager.remove_port("/dev/ttyUSB0")

        assert "/dev/ttyUSB0" not in manager.connections

    def test_connect_all(self):
        """连接所有"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_instance = MagicMock()
            mock_instance.is_open = True
            mock_serial.return_value = mock_instance

            manager = SerialManager()
            manager.add_port("/dev/ttyUSB0")
            manager.add_port("/dev/ttyUSB1")

            results = manager.connect_all()
            assert results["/dev/ttyUSB0"] is True
            assert results["/dev/ttyUSB1"] is True

    def test_disconnect_all(self):
        """断开所有"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_instance = MagicMock()
            mock_instance.is_open = True
            mock_serial.return_value = mock_instance

            manager = SerialManager()
            manager.add_port("/dev/ttyUSB0")
            manager.connect_all()
            manager.disconnect_all()

            for conn in manager.connections.values():
                assert not conn.is_connected

    def test_send(self):
        """向指定端口发送"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_instance = MagicMock()
            mock_instance.is_open = True
            mock_instance.in_waiting = 0
            mock_serial.return_value = mock_instance

            manager = SerialManager()
            manager.add_port("/dev/ttyUSB0")
            manager.connect_all()

            result = manager.send("/dev/ttyUSB0", b"test")
            assert result is True

    def test_send_unknown_port(self):
        """发送到未知端口"""
        manager = SerialManager()
        result = manager.send("/dev/ttyUSB0", b"test")
        assert result is False

    def test_broadcast(self):
        """广播到所有端口"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_instance = MagicMock()
            mock_instance.is_open = True
            mock_instance.in_waiting = 0
            mock_serial.return_value = mock_instance

            manager = SerialManager()
            manager.add_port("/dev/ttyUSB0")
            manager.add_port("/dev/ttyUSB1")
            manager.connect_all()

            results = manager.broadcast(b"test")
            assert all(results.values())

    def test_on_data_callback(self):
        """数据回调"""
        with patch("serial_tool.core.serial.Serial") as mock_serial:
            mock_instance = MagicMock()
            mock_instance.is_open = True
            mock_instance.in_waiting = 0
            mock_serial.return_value = mock_instance

            received = []

            def on_data(port, data, direction):
                received.append((port, data, direction))

            manager = SerialManager(on_data=on_data)
            manager.add_port("/dev/ttyUSB0")
            manager.connect_all()
            manager.send("/dev/ttyUSB0", b"test")

            assert received == [("/dev/ttyUSB0", b"test", "TX")]
