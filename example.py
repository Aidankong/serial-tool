#!/usr/bin/env python3
"""
Serial Tool 使用示例

演示如何使用 serial_tool 库
"""

from serial_tool import SerialConnection, SerialManager, SerialConfig
from serial_tool import DisplayMode, format_data, format_hex_dump
from serial_tool import SerialLogger


def example_list_ports():
    """示例：列出可用串口"""
    print("=== 列出可用串口 ===")
    ports = SerialConnection.list_ports()
    
    for port in ports:
        print(f"  {port.device}: {port.description}")
    
    if not ports:
        print("  未找到串口")
    print()


def example_single_connection():
    """示例：单个串口连接"""
    print("=== 单个串口连接示例 ===")
    
    # 创建配置
    config = SerialConfig(
        baudrate=115200,
        timeout=0.5,
    )
    
    # 数据回调
    def on_data(data: bytes, direction: str):
        formatted = format_data(data, DisplayMode.BOTH, prefix=direction)
        print(formatted)
    
    # 查找可用端口
    ports = SerialConnection.list_ports()
    if not ports:
        print("没有可用串口，跳过连接示例")
        return
    
    port = ports[0].device
    print(f"尝试连接: {port}")
    
    # 创建连接
    conn = SerialConnection(port, config, on_data)
    
    if conn.connect():
        print("连接成功!")
        
        # 发送数据
        conn.send(b"Hello Serial!\n")
        print("已发送测试数据")
        
        # 等待接收
        import time
        print("等待接收数据 (2秒)...")
        time.sleep(2)
        
        # 断开
        conn.disconnect()
        print("已断开")
    else:
        print(f"连接失败: {conn.error}")
    
    print()


def example_multi_port():
    """示例：多端口管理"""
    print("=== 多端口管理示例 ===")
    
    # 创建管理器
    manager = SerialManager(
        on_data=lambda port, data, direction: print(f"[{port}] {direction}: {data.hex()}")
    )
    
    # 添加多个串口
    ports = SerialConnection.list_ports()
    for port_info in ports[:2]:  # 最多添加 2 个
        manager.add_port(port_info.device)
        print(f"添加端口: {port_info.device}")
    
    # 连接所有
    results = manager.connect_all()
    print(f"连接结果: {results}")
    
    # 广播数据
    if all(results.values()):
        manager.broadcast(b"Broadcast test\n")
        print("已广播测试数据")
    
    # 清理
    manager.disconnect_all()
    print("已断开所有连接")
    print()


def example_logger():
    """示例：日志记录"""
    print("=== 日志记录示例 ===")
    
    with SerialLogger(log_dir="./logs", prefix="demo") as logger:
        # 模拟记录一些数据
        logger.log(b"\x01\x02\x03Hello\x04\x05", "TX", "COM1")
        logger.log(b"Response: OK\n", "RX", "COM1")
        logger.log(b"\x00\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0A\x0B\x0C\x0D\x0E\x0F", "TX", "COM1")
        
        print(f"日志文件: {logger.current_file}")
        print(f"记录条数: {logger._entry_count}")
    
    print()


def example_display_modes():
    """示例：显示模式"""
    print("=== 显示模式示例 ===")
    
    test_data = b"\x48\x65\x6C\x6C\x6F\x20\x53\x65\x72\x69\x61\x6C\x21\x0D\x0A"
    
    print("原始数据:", test_data)
    print()
    
    print("HEX 模式:")
    print("  " + format_data(test_data, DisplayMode.HEX, timestamp=False, prefix="TX"))
    print()
    
    print("ASCII 模式:")
    print("  " + format_data(test_data, DisplayMode.ASCII, timestamp=False, prefix="TX"))
    print()
    
    print("双模式:")
    print("  " + format_data(test_data, DisplayMode.BOTH, timestamp=False, prefix="TX"))
    print()
    
    print("Hex Dump 格式:")
    print(format_hex_dump(test_data * 4))
    print()


if __name__ == "__main__":
    print("Serial Tool 使用示例")
    print("=" * 50)
    print()
    
    example_display_modes()
    example_list_ports()
    example_logger()
    
    # 以下需要实际硬件
    # example_single_connection()
    # example_multi_port()
