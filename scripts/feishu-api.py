"""使用本机飞书用户 OAuth 状态调用官方 OpenAPI。"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

from importlib.util import module_from_spec, spec_from_file_location


MODULE_PATH = Path(__file__).with_name("feishu-oauth.py")
SPEC = spec_from_file_location("sophieos_feishu_oauth", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("无法加载飞书 OAuth 模块。")
OAUTH = module_from_spec(SPEC)
SPEC.loader.exec_module(OAUTH)


ORIGIN = "https://open.feishu.cn"


def token_state() -> dict:
    state = OAUTH.load_state()
    if not state.get("access_token"):
        raise RuntimeError("本机没有有效的飞书用户令牌，请先执行 feishu-oauth.py login。")
    expires_at = state.get("expires_at")
    if isinstance(expires_at, int) and expires_at <= int(time.time()) + 60:
        state = refresh(state)
    return state


def refresh(state: dict) -> dict:
    refresh_token = state.get("refresh_token")
    if not refresh_token:
        raise RuntimeError("飞书用户令牌已过期，且本机没有刷新令牌，请重新登录。")
    app_token = OAUTH.post_json(
        OAUTH.APP_TOKEN_ENDPOINT,
        {"app_id": OAUTH.require_env("FEISHU_APP_ID"), "app_secret": OAUTH.require_env("FEISHU_APP_SECRET")},
    ).get("app_access_token")
    if not app_token:
        raise RuntimeError("飞书没有返回刷新所需的 app_access_token。")
    renewed = OAUTH.post_json(
        OAUTH.REFRESH_TOKEN_ENDPOINT,
        {"grant_type": "refresh_token", "refresh_token": refresh_token},
        {"Authorization": f"Bearer {app_token}"},
    )
    renewed["saved_at"] = int(time.time())
    if isinstance(renewed.get("expires_in"), int):
        renewed["expires_at"] = renewed["saved_at"] + renewed["expires_in"]
    renewed["callback_url"] = state.get("callback_url")
    OAUTH.save_state(renewed)
    return renewed


def request(method: str, path: str, payload: object | None) -> dict:
    if not path.startswith("/open-apis/") or ".." in path.split("/"):
        raise RuntimeError("飞书 API 路径必须是 /open-apis/ 下的相对路径。")
    state = token_state()
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": f"Bearer {state['access_token']}"}
    if body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    request_obj = urllib.request.Request(f"{ORIGIN}{path}", data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request_obj, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"飞书 API HTTP {error.code}：{detail[:1000]}") from error
    except (OSError, ValueError) as error:
        raise RuntimeError(f"飞书 API 请求失败：{error}") from error
    if result.get("code", 0) != 0:
        raise RuntimeError(f"飞书 API 返回错误：code={result.get('code')} msg={result.get('msg')}")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=["GET", "POST", "PATCH", "DELETE"])
    parser.add_argument("path", help="/open-apis/ 下的官方 API 路径")
    parser.add_argument("--json", dest="json_body", help="JSON 请求体。写操作前需由调用方确认目标和内容。")
    args = parser.parse_args()
    try:
        payload = json.loads(args.json_body) if args.json_body else None
        print(json.dumps(request(args.method, args.path, payload), ensure_ascii=False))
    except (RuntimeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
