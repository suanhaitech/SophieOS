"""飞书用户 OAuth 本地引导工具。

应用 ID 和应用密钥从本机凭据库或受保护环境变量读取，用户访问令牌只保存在 Git 忽略的本机状态文件。
该工具只负责认证，不代替个人 OS 对飞书资源的权限判断和业务操作。
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import secrets
import sys
import time
import getpass
import ctypes
import urllib.parse
import urllib.request
import webbrowser
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, HTTPServer


FEISHU_ORIGIN = "https://open.feishu.cn"
AUTHORIZE_ENDPOINT = f"{FEISHU_ORIGIN}/open-apis/authen/v1/authorize"
APP_TOKEN_ENDPOINT = f"{FEISHU_ORIGIN}/open-apis/auth/v3/app_access_token/internal"
USER_TOKEN_ENDPOINT = f"{FEISHU_ORIGIN}/open-apis/authen/v1/oidc/access_token"
REFRESH_TOKEN_ENDPOINT = f"{FEISHU_ORIGIN}/open-apis/authen/v1/oidc/refresh_access_token"
DEFAULT_CALLBACK = os.environ.get(
    "FEISHU_OAUTH_CALLBACK_URL",
    "http://127.0.0.1:8765/feishu/oauth/callback",
)
DEFAULT_STATE_PATH = Path(".feishu-state") / "oauth.json"
CREDENTIAL_SERVICE = "sophieos-feishu"


class WindowsCredential(ctypes.Structure):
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


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"缺少环境变量 {name}。请通过本机凭据管理机制注入，不要写入仓库或聊天。")
    return value


def credential_account(name: str) -> str:
    return f"{CREDENTIAL_SERVICE}:{name}"


def windows_target(name: str) -> str:
    return credential_account(name)


def read_app_credential(name: str) -> str:
    environment_name = f"FEISHU_{name}"
    value = os.environ.get(environment_name, "").strip()
    if value:
        return value
    if sys.platform == "darwin":
        try:
            import subprocess

            completed = subprocess.run(
                ["/usr/bin/security", "find-generic-password", "-s", CREDENTIAL_SERVICE, "-a", name, "-w"],
                check=True,
                capture_output=True,
                text=True,
                timeout=10,
            )
            return completed.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""
    if os.name == "nt":
        api = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
        api.CredReadW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.POINTER(ctypes.POINTER(WindowsCredential)),
        ]
        api.CredReadW.restype = wintypes.BOOL
        api.CredFree.argtypes = [ctypes.c_void_p]
        api.CredFree.restype = None
        pointer = ctypes.POINTER(WindowsCredential)()
        if not api.CredReadW(windows_target(name), 1, 0, ctypes.byref(pointer)):
            return ""
        try:
            credential = pointer.contents
            raw = ctypes.string_at(credential.CredentialBlob, credential.CredentialBlobSize)
            return raw.decode("utf-16-le").rstrip("\x00")
        finally:
            api.CredFree(pointer)
    return ""


def save_app_credentials(app_id: str, app_secret: str) -> None:
    if sys.platform == "darwin":
        import subprocess

        for account, value in (("APP_ID", app_id), ("APP_SECRET", app_secret)):
            subprocess.run(
                ["/usr/bin/security", "add-generic-password", "-U", "-s", CREDENTIAL_SERVICE, "-a", account, "-w", value],
                check=True,
                capture_output=True,
                text=True,
                timeout=10,
            )
        return
    if os.name == "nt":
        api = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
        api.CredWriteW.argtypes = [ctypes.POINTER(WindowsCredential), wintypes.DWORD]
        api.CredWriteW.restype = wintypes.BOOL
        for name, value in (("APP_ID", app_id), ("APP_SECRET", app_secret)):
            raw = value.encode("utf-16-le")
            blob = ctypes.create_string_buffer(raw)
            credential = WindowsCredential()
            credential.Type = 1
            credential.TargetName = windows_target(name)
            credential.CredentialBlobSize = len(raw)
            credential.CredentialBlob = ctypes.cast(blob, ctypes.POINTER(ctypes.c_ubyte))
            credential.Persist = 2
            credential.UserName = "SophieOS"
            if not api.CredWriteW(ctypes.byref(credential), 0):
                raise RuntimeError(f"无法保存飞书 {name} 到 Windows 凭据管理器。")
        return
    raise RuntimeError("当前系统未实现应用凭据安全保存，请通过受保护的凭据管理机制注入。")


def app_config() -> tuple[str, str]:
    app_id = read_app_credential("APP_ID")
    app_secret = read_app_credential("APP_SECRET")
    if not app_id or not app_secret:
        raise RuntimeError(
            "缺少飞书应用配置。请执行 setup，按引导在飞书开放平台创建应用，再执行 configure 在本机保存 App ID 和 App Secret。"
        )
    return app_id, app_secret


def state_path() -> Path:
    return Path(os.environ.get("FEISHU_OAUTH_STATE_PATH", str(DEFAULT_STATE_PATH)))


def post_json(url: str, payload: dict, headers: dict[str, str] | None = None) -> dict:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8", **(headers or {})},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError) as error:
        raise RuntimeError(f"飞书认证请求失败：{error}") from error
    if result.get("code", 0) != 0:
        raise RuntimeError(f"飞书认证接口返回错误：code={result.get('code')} msg={result.get('msg')}")
    return result.get("data", result)


def save_state(data: dict) -> None:
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        os.chmod(temporary, 0o600)
    except OSError:
        pass
    temporary.replace(path)


def load_state() -> dict:
    path = state_path()
    if not path.exists():
        raise RuntimeError("本机还没有飞书授权状态，请先执行 authorize。")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RuntimeError(f"飞书本机授权状态无法读取：{error}") from error


def authorization_url(callback_url: str, scope: str | None = None) -> str:
    app_id, _ = app_config()
    nonce = secrets.token_urlsafe(32)
    save_state({"oauth_state": nonce, "callback_url": callback_url, "created_at": int(time.time())})
    parameters = {"app_id": app_id, "redirect_uri": callback_url, "state": nonce}
    if scope and scope.strip():
        parameters["scope"] = " ".join(scope.split())
    query = urllib.parse.urlencode(parameters)
    return f"{AUTHORIZE_ENDPOINT}?{query}"


def authorize(callback_url: str, scope: str | None = None) -> None:
    url = authorization_url(callback_url, scope)
    print("即将打开飞书官方授权页，请由账号持有人本人登录并确认授权。")
    print(f"授权地址：{url}")
    if not webbrowser.open(url):
        print("浏览器未自动打开，请复制上面的授权地址到浏览器。")


def exchange(code: str, returned_state: str, callback_url: str) -> None:
    current = load_state()
    expected = current.get("oauth_state")
    if not expected or not secrets.compare_digest(expected, returned_state):
        raise RuntimeError("OAuth state 校验失败，拒绝兑换授权码。")
    if current.get("callback_url") != callback_url:
        raise RuntimeError("OAuth 回调地址与发起授权时不一致。")

    app_token = post_json(
        APP_TOKEN_ENDPOINT,
        {"app_id": app_config()[0], "app_secret": app_config()[1]},
    ).get("app_access_token")
    if not app_token:
        raise RuntimeError("飞书没有返回 app_access_token。")
    user_token = post_json(
        USER_TOKEN_ENDPOINT,
        {"grant_type": "authorization_code", "code": code},
        {"Authorization": f"Bearer {app_token}"},
    )
    user_token["saved_at"] = int(time.time())
    if isinstance(user_token.get("expires_in"), int):
        user_token["expires_at"] = user_token["saved_at"] + user_token["expires_in"]
    user_token["callback_url"] = callback_url
    save_state(user_token)
    print("飞书用户授权已保存到本机私有状态文件。未输出令牌内容。")


class CallbackHandler(BaseHTTPRequestHandler):
    code: str | None = None
    returned_state: str | None = None
    error: str | None = None

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path != urllib.parse.urlsplit(self.server.callback_url).path:  # type: ignore[attr-defined]
            self.send_error(404)
            return
        query = urllib.parse.parse_qs(parsed.query)
        type(self).code = query.get("code", [None])[0]
        type(self).returned_state = query.get("state", [None])[0]
        type(self).error = query.get("error", [None])[0]
        body = "飞书授权已返回，可以关闭此页面并回到终端。"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def log_message(self, format: str, *args: object) -> None:
        return


def callback(callback_url: str) -> None:
    parsed = urllib.parse.urlsplit(callback_url)
    if parsed.hostname not in {"127.0.0.1", "localhost"}:
        raise RuntimeError("本地 OAuth 回调只允许回环地址。")
    CallbackHandler.code = None
    CallbackHandler.returned_state = None
    CallbackHandler.error = None
    server = HTTPServer((parsed.hostname, parsed.port or 80), CallbackHandler)
    server.callback_url = callback_url  # type: ignore[attr-defined]
    print("等待飞书授权回调，浏览器完成确认后会自动继续……")
    while CallbackHandler.code is None and CallbackHandler.error is None:
        server.handle_request()
    server.server_close()
    if CallbackHandler.error:
        raise RuntimeError(f"飞书授权未完成：{CallbackHandler.error}")
    if not CallbackHandler.returned_state or not CallbackHandler.code:
        raise RuntimeError("飞书回调缺少授权码或 state。")
    exchange(CallbackHandler.code, CallbackHandler.returned_state, callback_url)


def login(callback_url: str, scope: str | None = None) -> None:
    parsed = urllib.parse.urlsplit(callback_url)
    if parsed.hostname not in {"127.0.0.1", "localhost"}:
        raise RuntimeError("本地 OAuth 回调只允许回环地址。")
    CallbackHandler.code = None
    CallbackHandler.returned_state = None
    CallbackHandler.error = None
    server = HTTPServer((parsed.hostname, parsed.port or 80), CallbackHandler)
    server.callback_url = callback_url  # type: ignore[attr-defined]
    url = authorization_url(callback_url, scope)
    print("即将打开飞书官方授权页，请由账号持有人本人登录并确认授权。")
    print(f"授权地址：{url}")
    if not webbrowser.open(url):
        print("浏览器未自动打开，请复制上面的授权地址到浏览器。")
    print("等待飞书授权回调，浏览器完成确认后会自动继续……")
    while CallbackHandler.code is None and CallbackHandler.error is None:
        server.handle_request()
    server.server_close()
    if CallbackHandler.error:
        raise RuntimeError(f"飞书授权未完成：{CallbackHandler.error}")
    if not CallbackHandler.returned_state or not CallbackHandler.code:
        raise RuntimeError("飞书回调缺少授权码或 state。")
    exchange(CallbackHandler.code, CallbackHandler.returned_state, callback_url)


def status() -> None:
    path = state_path()
    if not path.exists():
        print(json.dumps({"authorized": False, "state_path": str(path)}, ensure_ascii=False))
        return
    current = load_state()
    expires_at = current.get("expires_at")
    print(
        json.dumps(
            {
                "authorized": bool(current.get("access_token")),
                "saved_at": current.get("saved_at"),
                "expires_at": expires_at,
                "state_path": str(state_path()),
            },
            ensure_ascii=False,
        )
    )


def setup(callback_url: str) -> None:
    print("飞书连接需要一个企业自建应用。个人 OS 会替你完成本地保存、浏览器授权和连接检查。")
    print("请在飞书开放平台创建应用并配置：")
    print(f"1. 回调地址：{callback_url}")
    print("2. 按任务申请云文档、知识库、云盘、表格和消息权限。")
    print("3. 发布应用版本后回到这里执行 configure。")
    print("官方入口：https://open.feishu.cn/app")
    webbrowser.open("https://open.feishu.cn/app")


def configure() -> None:
    app_id = input("请输入飞书 App ID（只在本机终端输入）：").strip()
    app_secret = getpass.getpass("请输入飞书 App Secret（不会回显）：").strip()
    if not app_id or not app_secret:
        raise RuntimeError("App ID 和 App Secret 都不能为空。")
    save_app_credentials(app_id, app_secret)
    print("飞书应用凭据已保存到本机安全存储。未输出密钥内容。")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("authorize", "callback", "login"):
        sub = subparsers.add_parser(name)
        sub.add_argument("--callback-url", default=DEFAULT_CALLBACK)
        if name != "callback":
            sub.add_argument("--scope", help="本次需要用户确认的权限，多个权限以空格分隔。")
    setup_parser = subparsers.add_parser("setup")
    setup_parser.add_argument("--callback-url", default=DEFAULT_CALLBACK)
    subparsers.add_parser("configure")
    subparsers.add_parser("status")
    subparsers.add_parser("clear")
    args = parser.parse_args()
    try:
        if args.command == "authorize":
            authorize(args.callback_url, args.scope)
        elif args.command == "callback":
            callback(args.callback_url)
        elif args.command == "login":
            login(args.callback_url, args.scope)
        elif args.command == "setup":
            setup(args.callback_url)
        elif args.command == "configure":
            configure()
        elif args.command == "status":
            status()
        else:
            path = state_path()
            if path.exists():
                path.unlink()
            print("已清除本机飞书授权状态。")
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
