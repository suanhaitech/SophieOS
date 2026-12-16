"""从 macOS 钥匙串读取 Sophie 的团队终端令牌，并输出 MCP 客户端请求头。"""

import json
import subprocess
import sys


KEYCHAIN_SERVICE = "sophieos-team-terminal"
KEYCHAIN_ACCOUNT = "sophie"


def main() -> int:
    """令牌只经钥匙串和本机 MCP 主机进程传递，不写入配置或日志。"""
    try:
        result = subprocess.run(
            [
                "/usr/bin/security",
                "find-generic-password",
                "-s",
                KEYCHAIN_SERVICE,
                "-a",
                KEYCHAIN_ACCOUNT,
                "-w",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        print("无法从 macOS 钥匙串读取团队终端凭据。", file=sys.stderr)
        return 1

    token = result.stdout.strip()
    if not token:
        print("macOS 钥匙串中的团队终端凭据为空。", file=sys.stderr)
        return 1

    # Codex 主机会把这个 JSON 作为本次 HTTP 连接的请求头；不要打印到终端或日志。
    print(json.dumps({"Authorization": f"Bearer {token}"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
