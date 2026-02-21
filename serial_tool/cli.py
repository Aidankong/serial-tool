"""
串口工具命令行入口

使用 Click 提供命令行界面
"""

import sys
from pathlib import Path

import click

from . import __version__
from .core import SerialConnection, SerialManager, SerialConfig
from .display import DisplayMode, DataFormatter, format_hex_dump
from .logger import SerialLogger


@click.group()
@click.version_option(version=__version__, prog_name="serial_tool")
def cli():
    """Serial Tool - 跨平台串口调试工具"""
    pass


@cli.command()
def ports():
    """列出可用串口"""
    available = SerialConnection.list_ports()
    
    if not available:
        click.echo("未找到可用串口")
        return
    
    click.echo("可用串口:")
    for i, port in enumerate(available, 1):
        click.echo(f"  {i}. {port.device}")
        if port.description:
            click.echo(f"     描述: {port.description}")
        if port.hwid:
            click.echo(f"     HWID: {port.hwid}")


@cli.command()
@click.option("-p", "--port", required=True, help="串口设备路径")
@click.option("-b", "--baudrate", default=115200, help="波特率 (默认: 115200)")
@click.option("--hex", "display_mode", flag_value="hex", default=True, help="Hex 显示模式")
@click.option("--ascii", "display_mode", flag_value="ascii", help="ASCII 显示模式")
@click.option("--both", "display_mode", flag_value="both", help="Hex + ASCII 显示模式")
@click.option("-l", "--log", "log_dir", help="日志目录")
@click.option("--log-size", default=10, help="日志文件最大大小 (MB)")
def monitor(port, baudrate, display_mode, log_dir, log_size):
    """
    监控串口数据
    
    示例:
        serial-tool monitor -p /dev/ttyUSB0 -b 115200
        serial-tool monitor -p COM3 --ascii -l ./logs
    """
    mode = DisplayMode(display_mode)
    formatter = DataFormatter(mode=mode)
    
    # 配置
    config = SerialConfig(baudrate=baudrate)
    
    # 日志
    logger = None
    if log_dir:
        logger = SerialLogger(
            log_dir=log_dir,
            max_size_mb=log_size,
        )
        logger.start()
        click.echo(f"日志记录到: {logger.current_file}")
    
    def on_data(data: bytes, direction: str):
        """数据回调"""
        # 显示
        click.echo(formatter.format(data, direction))
        
        # 记录日志
        if logger:
            logger.log(data, direction, port)
    
    # 连接
    conn = SerialConnection(port, config, on_data=on_data)
    
    click.echo(f"连接 {port} @ {baudrate}...")
    if not conn.connect():
        click.echo(f"连接失败: {conn.error}", err=True)
        if logger:
            logger.stop()
        sys.exit(1)
    
    click.echo("已连接。按 Ctrl+C 退出。")
    click.echo("-" * 50)
    
    try:
        # 保持运行
        import time
        while conn.is_connected:
            time.sleep(0.1)
    except KeyboardInterrupt:
        click.echo("\n正在断开...")
    finally:
        conn.disconnect()
        if logger:
            logger.stop()
        click.echo("已断开")


@cli.command()
@click.option("-p", "--port", required=True, help="串口设备路径")
@click.option("-b", "--baudrate", default=115200, help="波特率")
@click.option("-d", "--data", required=True, help="要发送的数据")
@click.option("--hex", is_flag=True, help="以 Hex 格式发送")
def send(port, baudrate, data, hex):
    """
    发送数据到串口
    
    示例:
        serial-tool send -p /dev/ttyUSB0 -d "Hello"
        serial-tool send -p COM3 -d "48656C6C6F" --hex
    """
    config = SerialConfig(baudrate=baudrate)
    conn = SerialConnection(port, config)
    
    if not conn.connect():
        click.echo(f"连接失败: {conn.error}", err=True)
        sys.exit(1)
    
    try:
        # 准备数据
        if hex:
            send_data = bytes.fromhex(data.replace(" ", ""))
        else:
            send_data = data.encode("utf-8")
        
        # 发送
        if conn.send(send_data):
            click.echo(f"已发送 {len(send_data)} 字节")
            click.echo(f"HEX: {send_data.hex()}")
        else:
            click.echo(f"发送失败: {conn.error}", err=True)
    finally:
        conn.disconnect()


@cli.command()
@click.option("-p", "--port", required=True, help="串口设备路径")
@click.option("-b", "--baudrate", default=115200, help="波特率")
@click.option("-f", "--file", required=True, type=click.Path(exists=True), help="要发送的文件")
@click.option("--delay", default=0.01, help="字节间延迟 (秒)")
def sendfile(port, baudrate, file, delay):
    """
    发送文件到串口
    
    示例:
        serial-tool sendfile -p /dev/ttyUSB0 -f firmware.bin
    """
    config = SerialConfig(baudrate=baudrate)
    conn = SerialConnection(port, config)
    
    if not conn.connect():
        click.echo(f"连接失败: {conn.error}", err=True)
        sys.exit(1)
    
    try:
        file_path = Path(file)
        file_size = file_path.stat().st_size
        
        click.echo(f"发送文件: {file_path.name} ({file_size} bytes)")
        
        with open(file_path, "rb") as f:
            sent = 0
            with click.progressbar(length=file_size, label="发送中") as bar:
                while True:
                    chunk = f.read(1024)
                    if not chunk:
                        break
                    if conn.send(chunk):
                        sent += len(chunk)
                        bar.update(len(chunk))
                    else:
                        click.echo(f"\n发送失败: {conn.error}", err=True)
                        break
        
        click.echo(f"\n完成，共发送 {sent}/{file_size} 字节")
    finally:
        conn.disconnect()


if __name__ == "__main__":
    cli()
