# Serial Tool 🛠️

**跨平台串口调试工具** — 简洁高效的命令行串口通信工具，支持多端口、Hex/ASCII 显示、日志记录等功能。

## ✨ 功能特性

- 🔌 **多端口连接** — 同时管理多个串口设备
- 📊 **双模式显示** — Hex、ASCII、或混合模式显示数据
- 📝 **日志记录** — 结构化 JSON 日志，支持文件轮转
- 💻 **友好 CLI** — 基于 Click 的命令行界面
- 📁 **文件传输** — 支持发送文件到串口
- ⚙️ **灵活配置** — 支持常见波特率（9600~921600）
- 🔍 **端口扫描** — 快速列出系统可用串口
- 🧪 **完整测试** — 60+ 单元测试覆盖核心功能

## 📋 系统要求

- Python 3.8+
- 支持的操作系统：
  - Linux (Ubuntu/Debian, CentOS/RHEL, Arch Linux)
  - macOS
  - Windows 10+

## 🚀 快速安装

### 1. 克隆或下载项目

```bash
cd serial-tool
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 验证安装

```bash
python -m serial_tool --version
# 输出: serial_tool, version 0.1.0
```

### 4. （可选）安装测试依赖

```bash
pip install -r requirements-test.txt
python -m pytest  # 运行测试
```

## 📖 使用指南

### 列出可用串口

扫描并列出系统上所有可用的串口设备：

```bash
python -m serial_tool ports
```

**示例输出：**
```
可用串口:
  1. /dev/ttyUSB0
     描述: USB-Serial Controller
     HWID: USB VID:PID=1A86:7523
  2. /dev/ttyACM0
     描述: Arduino Uno
     HWID: USB VID:PID=2341:0043
```

### 监控串口数据

实时监控串口数据收发，支持多种显示模式：

**基本用法：**
```bash
python -m serial_tool monitor -p /dev/ttyUSB0 -b 115200
```

**ASCII 模式 + 日志记录：**
```bash
python -m serial_tool monitor -p COM3 -b 9600 --ascii -l ./logs
```

**Hex + ASCII 混合模式：**
```bash
python -m serial_tool monitor -p /dev/ttyUSB0 --both
```

**参数说明：**
- `-p, --port` — 串口设备路径（必需）
- `-b, --baudrate` — 波特率，默认 115200
- `--hex` — Hex 显示模式（默认）
- `--ascii` — ASCII 显示模式
- `--both` — Hex + ASCII 混合模式
- `-l, --log` — 日志保存目录
- `--log-size` — 日志文件最大大小（MB），默认 10MB

**显示示例：**
```
[RX] 48 65 6C 6C 6F 20 57 6F 72 6C 64 21    Hello World!
[TX] 41 54                                  AT
```

### 发送数据到串口

快速发送单条数据到串口：

**发送文本：**
```bash
python -m serial_tool send -p /dev/ttyUSB0 -d "Hello World"
```

**发送 Hex 数据：**
```bash
python -m serial_tool send -p /dev/ttyUSB0 -d "48656C6C6F" --hex
```

**发送 AT 命令：**
```bash
python -m serial_tool send -p COM3 -d "AT+GMR\r\n"
```

**参数说明：**
- `-p, --port` — 串口设备路径（必需）
- `-b, --baudrate` — 波特率，默认 115200
- `-d, --data` — 要发送的数据（必需）
- `--hex` — 以 Hex 格式发送数据

### 发送文件到串口

将整个文件发送到串口，支持进度显示：

```bash
python -m serial_tool sendfile -p /dev/ttyUSB0 -f firmware.bin
```

**带字节延迟：**
```bash
python -m serial_tool sendfile -p COM3 -f data.txt --delay 0.005
```

**参数说明：**
- `-p, --port` — 串口设备路径（必需）
- `-b, --baudrate` — 波特率，默认 115200
- `-f, --file` — 要发送的文件路径（必需）
- `--delay` — 字节间延迟（秒），默认 0.01s

## 🔧 Python API 使用

在 Python 代码中使用串口功能：

```python
from serial_tool import SerialConnection, SerialConfig, DisplayMode, format_data

# 定义数据回调
def on_data(data: bytes, direction: str):
    """
    data: 接收/发送的字节数据
    direction: 'RX' 接收 或 'TX' 发送
    """
    formatted = format_data(data, DisplayMode.BOTH, prefix=direction)
    print(formatted)

# 创建配置
config = SerialConfig(
    baudrate=115200,
    bytesize=8,
    parity='N',
    stopbits=1.0,
    timeout=1.0
)

# 创建连接
conn = SerialConnection("/dev/ttyUSB0", config, on_data=on_data)

# 连接
if conn.connect():
    print(f"已连接: {conn.port}")
    
    # 发送数据
    conn.send(b"AT\r\n")
    
    # 保持连接
    import time
    time.sleep(5)
    
    # 断开
    conn.disconnect()
else:
    print(f"连接失败: {conn.error}")
```

### 使用 SerialManager 管理多端口

```python
from serial_tool import SerialManager, SerialConfig

# 创建管理器
manager = SerialManager()

# 添加多个串口
config1 = SerialConfig(baudrate=115200)
config2 = SerialConfig(baudrate=9600)

manager.add_port("sensor", "/dev/ttyUSB0", config1)
manager.add_port("gps", "/dev/ttyACM0", config2)

# 启动所有端口
manager.start_all()

# 发送数据到特定端口
manager.send("sensor", b"READ\n")

# 获取连接状态
status = manager.get_status()
print(status)

# 关闭所有连接
manager.stop_all()
```

### 日志记录

```python
from serial_tool import SerialLogger

# 创建日志记录器
logger = SerialLogger(
    log_dir="./logs",
    max_size_mb=10,  # 单文件最大 10MB
)

# 启动
logger.start()

# 记录数据
logger.log(b"Hello", "TX", "/dev/ttyUSB0")
logger.log(b"World", "RX", "/dev/ttyUSB0")

# 停止
logger.stop()
```

## 📁 项目结构

```
serial-tool/
├── serial_tool/           # 核心模块
│   ├── __init__.py       # 模块入口，导出公共 API
│   ├── core.py           # 核心串口类（SerialConnection, SerialManager）
│   ├── display.py        # 数据显示格式化（Hex/ASCII）
│   ├── logger.py         # 日志记录（JSON 格式 + 文件轮转）
│   └── cli.py            # 命令行界面（Click）
│
├── tests/                # 测试套件
│   ├── test_core.py      # 核心功能测试
│   ├── test_display.py   # 显示格式化测试
│   ├── test_logger.py    # 日志记录测试
│   └── test_cli.py       # CLI 测试
│
├── example.py            # 使用示例
├── README.md             # 项目文档
├── requirements.txt      # 运行时依赖
├── requirements-test.txt # 测试依赖
└── setup.cfg             # 项目配置
```

## 🧪 运行测试

项目包含完整的单元测试（60+ 测试用例）：

```bash
# 安装测试依赖
pip install -r requirements-test.txt

# 运行所有测试
python -m pytest

# 运行特定测试文件
python -m pytest tests/test_core.py -v

# 运行带覆盖率报告
python -m pytest --cov=serial_tool --cov-report=html
```

## ⚙️ 配置说明

### SerialConfig 参数

```python
SerialConfig(
    baudrate=115200,   # 波特率: 9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600
    bytesize=8,        # 数据位: 5, 6, 7, 8
    parity='N',        # 校验位: 'N' (None), 'E' (Even), 'O' (Odd)
    stopbits=1.0,      # 停止位: 1.0, 1.5, 2.0
    timeout=1.0,       # 读超时（秒）
    write_timeout=1.0, # 写超时（秒）
)
```

### 支持的波特率

```
9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600
```

### DisplayMode 模式

```python
DisplayMode.HEX    # 仅显示 Hex: 48 65 6C 6C 6F
DisplayMode.ASCII  # 仅显示 ASCII: Hello
DisplayMode.BOTH   # 混合显示: 48 65 6C 6C 6F    Hello
```

## 🐛 常见问题

### 1. 权限被拒绝 (Linux)

```bash
# 添加当前用户到 dialout 组
sudo usermod -a -G dialout $USER

# 重新登录或执行
newgrp dialout
```

### 2. 找不到串口设备

- **Linux**: 检查 `/dev/ttyUSB*` 或 `/dev/ttyACM*`
- **macOS**: 检查 `/dev/cu.*` 或 `/dev/tty.*`
- **Windows**: 检查设备管理器中的 COM 端口

### 3. 串口被占用

```bash
# 查看哪个进程占用了串口
lsof /dev/ttyUSB0

# 终止进程
kill -9 <PID>
```

### 4. 数据乱码

- 检查波特率是否匹配
- 检查数据位、校验位、停止位配置
- 尝试使用不同的显示模式（hex/ascii）

## 📝 日志文件格式

日志以 JSON Lines 格式存储，便于解析和分析：

```json
{"timestamp": "2024-02-21T10:30:45.123456", "direction": "TX", "data_hex": "48656C6C6F", "data_ascii": "Hello", "port": "/dev/ttyUSB0"}
{"timestamp": "2024-02-21T10:30:45.234567", "direction": "RX", "data_hex": "576F726C64", "data_ascii": "World", "port": "/dev/ttyUSB0"}
```

## 🎯 设计决策

1. **pyserial** — 行业标准，稳定可靠
2. **多线程读取** — 非阻塞 I/O，不丢失数据
3. **回调模式** — 灵活处理接收数据，易于集成
4. **Click CLI** — 友好的命令行体验，支持自动补全
5. **JSON 日志** — 结构化数据，便于后期分析
6. **类型提示** — 完整的类型注解，IDE 友好

## 📄 License

MIT License - 自由使用，欢迎贡献！

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

**Made with ❤️ by OpenClaw Team**
