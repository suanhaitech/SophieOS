"""安全启动得到官方 MCP Server，从系统凭据库注入 API Key 和 Client ID。"""

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
from ctypes import wintypes


KEYCHAIN_SERVICE = "sophieos-getnote"
OFFICIAL_MCP_PACKAGE = "@getnote/mcp@1.18.0"


class WindowsCredential(ctypes.Structure):
    """Windows Credential Manager 的通用凭据结构，用于只在进程内读取密钥。"""

    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


def read_windows_secret(member_id: str, name: str) -> str:
    """从按成员和字段隔离的 Windows 凭据项读取密钥，避免条目互相覆盖。"""
    target = f"{KEYCHAIN_SERVICE}:{member_id}:{name.lower()}"
    credential_api = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
    credential_api.CredReadW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.POINTER(WindowsCredential)),
    ]
    credential_api.CredReadW.restype = wintypes.BOOL
    credential_api.CredFree.argtypes = [ctypes.c_void_p]
    credential_api.CredFree.restype = None

    credential_pointer = ctypes.POINTER(WindowsCredential)()
    if not credential_api.CredReadW(target, 1, 0, ctypes.byref(credential_pointer)):
        raise OSError("Windows Credential Manager 中缺少得到凭据。")
    try:
        credential = credential_pointer.contents
        if credential.UserName != member_id:
            raise ValueError("凭据账户与请求成员不一致。")
        raw_value = ctypes.string_at(
            credential.CredentialBlob,
            credential.CredentialBlobSize,
        )
        return raw_value.decode("utf-16-le").rstrip("\x00")
    finally:
        credential_api.CredFree(credential_pointer)


def read_macos_secret(member_id: str, name: str) -> str:
    """从 macOS 钥匙串读取密钥；只把结果保留在当前启动进程中。"""
    account = f"{member_id}:{name}"
    result = subprocess.run(
        [
            "/usr/bin/security",
            "find-generic-password",
            "-s",
            KEYCHAIN_SERVICE,
            "-a",
            account,
            "-w",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    )
    return result.stdout.strip()


def read_secret(member_id: str, name: str) -> str:
    if os.name == "nt":
        return read_windows_secret(member_id, name)
    if sys.platform == "darwin":
        return read_macos_secret(member_id, name)
    raise OSError("凭据启动器目前支持 Windows 和 macOS。")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--member-id",
        default="sophie",
        help="系统凭据库账户名；SophieOS 默认使用 sophie。",
    )
    member_id = parser.parse_args().member_id.strip()
    if not member_id:
        print("得到账号标识不能为空。", file=sys.stderr)
        return 2

    try:
        api_key = read_secret(member_id, "GETNOTE_API_KEY")
        client_id = read_secret(member_id, "GETNOTE_CLIENT_ID")
        if not api_key or not client_id:
            raise ValueError("得到凭据为空。")
    except (OSError, ValueError, subprocess.SubprocessError):
        print(
            "无法从本机凭据库读取得到 API Key 和 Client ID；请检查对应条目。",
            file=sys.stderr,
        )
        return 1

    npx = shutil.which("npx")
    if not npx:
        print("未找到 npx；请安装 Node.js 20 或更新版本。", file=sys.stderr)
        return 1

    # 不继承可能指向测试或第三方服务的 API 地址；只连得到官方 API。
    environment = os.environ.copy()
    environment.pop("GETNOTE_API_URL", None)
    environment["GETNOTE_API_KEY"] = api_key
    environment["GETNOTE_CLIENT_ID"] = client_id

    # 密钥通过子进程环境传递，不进入命令行参数、ChatGPT 配置或日志。
    try:
        process = subprocess.run(
            [npx, "-y", OFFICIAL_MCP_PACKAGE],
            env=environment,
            check=False,
        )
    except OSError:
        print("无法启动得到官方 MCP Server。", file=sys.stderr)
        return 1
    return process.returncode


if __name__ == "__main__":
    sys.exit(main())
