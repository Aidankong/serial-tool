"""
测试 CLI 命令
"""

from click.testing import CliRunner

from serial_tool.cli import cli


class TestCLI:
    """测试 CLI"""

    def test_version(self):
        """版本"""
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0

    def test_help(self):
        """帮助"""
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Serial Tool" in result.output

    def test_ports_command(self):
        """列出串口"""
        runner = CliRunner()
        result = runner.invoke(cli, ["ports"])
        assert result.exit_code == 0

    def test_send_missing_port(self):
        """发送缺少端口参数"""
        runner = CliRunner()
        result = runner.invoke(cli, ["send", "-d", "test"])
        assert result.exit_code != 0  # 应该失败，缺少必需参数

    def test_sendfile_missing_file(self):
        """发送文件缺少文件参数"""
        runner = CliRunner()
        result = runner.invoke(cli, ["sendfile", "-p", "/dev/ttyUSB0"])
        assert result.exit_code != 0

    def test_monitor_invalid_port(self):
        """监控无效端口"""
        runner = CliRunner()
        result = runner.invoke(cli, [
            "monitor",
            "-p", "/dev/invalid_port_12345",
            "-b", "115200",
        ])
        # 连接应该失败
        assert result.exit_code != 0 or "失败" in result.output
