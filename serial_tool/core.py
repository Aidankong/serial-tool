"""
串口核心功能模块

提供：
- SerialConnection: 单个串口连接
- SerialManager: 多串口管理器
"""

import threading
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Callable, Optional

import serial
from serial.tools import list_ports


class ConnectionStatus(Enum):
    """连接状态"""
    DISCONNECTED = "disconnected"
    CONNECTED = "connected"
    ERROR = "error"


@dataclass
class PortInfo:
    """端口信息"""
    device: str
    description: str = ""
    hwid: str = ""

    @classmethod
    def from_port(cls, port) -> "PortInfo":
        return cls(
            device=port.device,
            description=port.description,
            hwid=port.hwid or "",
        )


@dataclass
class SerialConfig:
    """串口配置"""
    baudrate: int = 115200
    bytesize: int = 8
    parity: str = "N"
    stopbits: float = 1.0
    timeout: float = 1.0
    xonxoff: bool = False
    rtscts: bool = False

    # 常用波特率
    BAUDRATES = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]


class SerialConnection:
    """单个串口连接"""

    def __init__(
        self,
        port: str,
        config: SerialConfig = None,
        on_data: Callable[[bytes, str], None] = None,
    ):
        self.port = port
        self.config = config or SerialConfig()
        self.on_data = on_data  # 回调: (data, direction)
        
        self._serial: Optional[serial.Serial] = None
        self._status = ConnectionStatus.DISCONNECTED
        self._reader_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._error: Optional[str] = None

    @property
    def status(self) -> ConnectionStatus:
        return self._status

    @property
    def is_connected(self) -> bool:
        return self._status == ConnectionStatus.CONNECTED and self._serial is not None

    @property
    def error(self) -> Optional[str]:
        return self._error

    def connect(self) -> bool:
        """连接串口"""
        try:
            self._serial = serial.Serial(
                port=self.port,
                baudrate=self.config.baudrate,
                bytesize=self.config.bytesize,
                parity=self.config.parity,
                stopbits=self.config.stopbits,
                timeout=self.config.timeout,
                xonxoff=self.config.xonxoff,
                rtscts=self.config.rtscts,
            )
            self._status = ConnectionStatus.CONNECTED
            self._error = None
            
            # 启动读取线程
            self._stop_event.clear()
            self._reader_thread = threading.Thread(
                target=self._reader_loop,
                daemon=True,
                name=f"SerialReader-{self.port}",
            )
            self._reader_thread.start()
            
            return True
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            self._error = str(e)
            return False

    def disconnect(self) -> None:
        """断开连接"""
        self._stop_event.set()
        
        if self._reader_thread and self._reader_thread.is_alive():
            self._reader_thread.join(timeout=2.0)
        
        if self._serial and self._serial.is_open:
            self._serial.close()
        
        self._serial = None
        self._status = ConnectionStatus.DISCONNECTED

    def send(self, data: bytes) -> bool:
        """发送数据"""
        with self._lock:
            if not self.is_connected:
                return False
            try:
                self._serial.write(data)
                if self.on_data:
                    self.on_data(data, "TX")
                return True
            except Exception as e:
                self._error = str(e)
                self._status = ConnectionStatus.ERROR
                return False

    def _reader_loop(self) -> None:
        """读取线程循环"""
        while not self._stop_event.is_set() and self._serial:
            try:
                if self._serial.in_waiting > 0:
                    data = self._serial.read(self._serial.in_waiting)
                    if data and self.on_data:
                        self.on_data(data, "RX")
            except Exception:
                break

    @staticmethod
    def list_ports() -> list[PortInfo]:
        """列出可用串口"""
        return [PortInfo.from_port(p) for p in list_ports.comports()]


class SerialManager:
    """多串口管理器"""

    def __init__(self, on_data: Callable[[str, bytes, str], None] = None):
        """
        Args:
            on_data: 回调 (port, data, direction)
        """
        self._connections: dict[str, SerialConnection] = {}
        self._on_data = on_data

    @property
    def connections(self) -> dict[str, SerialConnection]:
        return self._connections

    def add_port(
        self,
        port: str,
        config: SerialConfig = None,
    ) -> SerialConnection:
        """添加串口"""
        if port in self._connections:
            raise ValueError(f"Port {port} already exists")

        def on_data_wrapper(data: bytes, direction: str):
            if self._on_data:
                self._on_data(port, data, direction)

        conn = SerialConnection(port, config, on_data_wrapper)
        self._connections[port] = conn
        return conn

    def remove_port(self, port: str) -> None:
        """移除串口"""
        if port in self._connections:
            self._connections[port].disconnect()
            del self._connections[port]

    def connect_all(self) -> dict[str, bool]:
        """连接所有串口"""
        results = {}
        for port, conn in self._connections.items():
            results[port] = conn.connect()
        return results

    def disconnect_all(self) -> None:
        """断开所有连接"""
        for conn in self._connections.values():
            conn.disconnect()

    def send(self, port: str, data: bytes) -> bool:
        """向指定端口发送数据"""
        if port not in self._connections:
            return False
        return self._connections[port].send(data)

    def broadcast(self, data: bytes) -> dict[str, bool]:
        """向所有端口广播数据"""
        return {port: conn.send(data) for port, conn in self._connections.items()}

    @staticmethod
    def list_ports() -> list[PortInfo]:
        """列出可用串口"""
        return SerialConnection.list_ports()
