"""从本机凭据管理器读取团队终端令牌，并输出 MCP 客户端请求头。"""

import argparse
import ctypes
import json
import os
import subprocess
import sys
from ctypes import wintypes


KEYCHAIN_SERVICE = "sophieos-team-terminal"
DEFAULT_MEMBER_ID = "sophie"


def read_windows_credential(member_id: str) -> str:
    """从 Windows Credential Manager 读取该成员的通用凭据。"""
    class Credential(ctypes.Structure):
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

    credential_pointer = ctypes.POINTER(Credential)()
    credential_api = ctypes.WinDLL("Advapi32.dll")
    credential_api.CredReadW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.POINTER(Credential)),
    ]
    credential_api.CredReadW.restype = wintypes.BOOL
    credential_api.CredFree.argtypes = [ctypes.c_void_p]
    credential_api.CredFree.restype = None

    # Credential Manager 的目标名必须按成员区分，避免不同成员的令牌互相覆盖。
    target_name = f"{KEYCHAIN_SERVICE}:{member_id}"
    if not credential_api.CredReadW(target_name, 1, 0, ctypes.byref(credential_pointer)):
        raise OSError("Windows Credential Manager 中没有对应的通用凭据。")
    try:
        credential = credential_pointer.contents
        if credential.UserName != member_id:
            raise ValueError("Windows 凭据的用户名与请求的团队成员 ID 不一致。")
        raw_token = ctypes.string_at(credential.CredentialBlob, credential.CredentialBlobSize)
        return raw_token.decode("utf-16-le").rstrip("\x00")
    finally:
        credential_api.CredFree(credential_pointer)


def read_macos_credential(member_id: str) -> str:
    """从 macOS 钥匙串读取该成员的通用密码。"""
    result = subprocess.run(
        [
            "/usr/bin/security",
            "find-generic-password",
            "-s",
            KEYCHAIN_SERVICE,
            "-a",
            member_id,
            "-w",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    )
    return result.stdout.strip()


def main() -> int:
    """令牌只经系统凭据存储和本机 MCP 主机进程传递，不写入仓库文件。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--member-id",
        default=DEFAULT_MEMBER_ID,
        help="凭据管理器账户，也是管理员为该令牌配置的团队成员 ID。",
    )
    member_id = parser.parse_args().member_id.strip()
    if not member_id:
        print("团队终端成员 ID 不能为空。", file=sys.stderr)
        return 2

    try:
        if os.name == "nt":
            token = read_windows_credential(member_id)
        elif sys.platform == "darwin":
            token = read_macos_credential(member_id)
        else:
            raise OSError("凭据助手仅支持 Windows Credential Manager 和 macOS 钥匙串。")
    except (OSError, ValueError, subprocess.SubprocessError):
        print("无法从本机凭据管理器读取该成员的团队终端令牌。", file=sys.stderr)
        return 1

    if not token:
        print("本机凭据管理器中的团队终端令牌为空。", file=sys.stderr)
        return 1

    # Codex 主机会把这个 JSON 用作本次 HTTP 连接的请求头；不要打印到终端或日志。
    print(json.dumps({"Authorization": f"Bearer {token}"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
