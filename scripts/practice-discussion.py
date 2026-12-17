#!/usr/bin/env python3
"""保存本地讨论接续记录；不解释材料、不改主题认知、不连接外部服务。"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
REVISION = re.compile(r"[a-f0-9]{64}\Z")
MAX_BODY_BYTES = 256 * 1024


class RecordError(Exception):
    """错误仅表达执行结果，不把保存失败误报成讨论或认知失败。"""

    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def git(root, *args):
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True,
            encoding="utf-8", timeout=15, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RecordError("git-unavailable", "Git 检查未完成，没有保存记录。") from error


def safe_path(root, relative):
    """每个层级拒绝链接/连接点；忽略目录仍不能成为写到仓库外的跳板。"""
    target = root / relative
    for part in [target, *target.parents]:
        if part == root:
            break
        if part.is_symlink() or (hasattr(part, "is_junction") and part.is_junction()):
            raise RecordError("unsafe-path", "记录路径包含链接或连接点，已停止。")
    if not target.resolve().is_relative_to(root):
        raise RecordError("unsafe-path", "记录路径超出当前仓库，已停止。")
    return target


def locate(root, topic, discussion=None):
    requested = Path(root).resolve()
    result = git(requested, "rev-parse", "--show-toplevel")
    if result.returncode:
        raise RecordError("not-repository", "当前位置不是可读取的 Git 仓库。")
    repository = Path(result.stdout.strip()).resolve()
    for value in [topic, *([discussion] if discussion is not None else [])]:
        if not SLUG.fullmatch(value) or len(value) > 80:
            raise RecordError("invalid-id", "主题和讨论标识须为至多 80 位的英文小写 slug。")
    topic_path = safe_path(repository, Path("practice/topics") / topic / "README.md")
    if not topic_path.is_file():
        raise RecordError("unknown-topic", "指定主题入口不存在，不自动创建主题。")
    ignored = git(repository, "check-ignore", "--no-index", "--quiet", "--", ".practice-state/probe")
    tracked = git(repository, "ls-files", "--", ".practice-state")
    if ignored.returncode != 0 or tracked.returncode or tracked.stdout.strip():
        raise RecordError("not-private-worktree", "记录目录须被 Git 忽略且没有已跟踪记录。")
    relative = Path(".practice-state") / topic
    if discussion is not None:
        relative /= discussion
    # 仓库可以对某个子路径写 ! 例外；不能只检查根目录的 probe 就宣称实际记录被忽略。
    checks = (relative / "record.json", relative / "history/probe.json") if discussion else (relative / "probe/record.json",)
    for path in checks:
        result = git(repository, "check-ignore", "--no-index", "--quiet", "--", path.as_posix())
        if result.returncode:
            raise RecordError("not-private-worktree", "当前记录或归档路径未被 Git 忽略，已停止。")
    return safe_path(repository, relative)


def encoded(record):
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(record):
    return hashlib.sha256(encoded({k: v for k, v in record.items() if k != "revision"})).hexdigest()


def load(path, topic, discussion):
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        keys = {"format", "topic", "discussion", "revision", "previous_revision", "updated_at", "body"}
        valid = (
            isinstance(record, dict) and set(record) == keys and record["format"] == 1
            and record["topic"] == topic and record["discussion"] == discussion
            and isinstance(record["body"], str) and isinstance(record["updated_at"], str)
            and isinstance(record["revision"], str) and REVISION.fullmatch(record["revision"])
            and (record["previous_revision"] is None or (
                isinstance(record["previous_revision"], str)
                and REVISION.fullmatch(record["previous_revision"])))
            and record["revision"] == digest(record)
        )
        if not valid:
            raise ValueError("invalid record")
        return record
    except (OSError, ValueError, TypeError) as error:
        raise RecordError("invalid-record", "记录无法核验，请保留现场并检查当前文件及归档。") from error


def atomic_write(path, data):
    """同目录临时文件替换，读者只会看到完整旧版或完整新版。"""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".writing-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def read_record(root, topic, discussion, revision=None):
    directory = locate(root, topic, discussion)
    if revision is not None and not REVISION.fullmatch(revision):
        raise RecordError("invalid-revision", "历史版本标识无效。")
    current_path = safe_path(directory, Path("record.json"))
    if revision is not None:
        # 即使当前文件损坏，也允许显式读取已知归档；不自动挑选较旧版冒充最新。
        history = safe_path(directory, Path("history") / (revision + ".json"))
        if history.is_file():
            record = load(history, topic, discussion)
            if record["revision"] != revision:
                raise RecordError("invalid-record", "归档内容与版本标识不一致。")
            return record
    if not current_path.exists():
        raise RecordError("not-found", "没有找到该讨论记录，不推断它已保存。")
    record = load(current_path, topic, discussion)
    if revision is not None and record["revision"] != revision:
        raise RecordError("not-found", "没有找到指定历史版本。")
    return record


def save_record(root, topic, discussion, expected, body):
    if expected != "missing" and not REVISION.fullmatch(expected):
        raise RecordError("invalid-revision", "首次使用 missing，更新使用 read 返回的原 revision。")
    if not body.strip() or len(body.encode("utf-8")) > MAX_BODY_BYTES:
        raise RecordError("invalid-body", "接续记录须非空且不超过 256 KiB，不用于存放附件全文。")
    directory = locate(root, topic, discussion)
    directory.mkdir(parents=True, exist_ok=True)
    lock = safe_path(directory, Path(".lock"))
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise RecordError("locked", "另有保存正在进行或遗留锁，先核验进程和文件，不自动抢锁。") from error
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(str(os.getpid()))
        current_path = safe_path(directory, Path("record.json"))
        current = load(current_path, topic, discussion) if current_path.exists() else None
        actual = current["revision"] if current else "missing"
        if expected != actual:
            raise RecordError("conflict", "记录已变化，请重新读取并比较；本次没有覆盖。")
        if current is not None and current["body"] == body:
            return {"saved": True, "unchanged": True, "revision": actual}
        record = {
            "format": 1, "topic": topic, "discussion": discussion, "body": body,
            "previous_revision": current["revision"] if current else None,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        record["revision"] = digest(record)
        if current is not None:
            history = safe_path(directory, Path("history"))
            history.mkdir(exist_ok=True)
            previous = safe_path(directory, Path("history") / (actual + ".json"))
            ignored = git(directory, "check-ignore", "--no-index", "--quiet", "--", previous.as_posix())
            if ignored.returncode:
                raise RecordError("not-private-worktree", "实际归档文件未被 Git 忽略，已停止。")
            if previous.exists():
                if load(previous, topic, discussion) != current:
                    raise RecordError("invalid-record", "旧版归档与当前记录不一致，已停止保存。")
            else:
                atomic_write(previous, encoded(current))
        atomic_write(current_path, encoded(record))
        verified = load(current_path, topic, discussion)
        return {"saved": True, "unchanged": False, "revision": verified["revision"], "path": str(current_path)}
    finally:
        lock.unlink()


def list_records(root, topic):
    directory = locate(root, topic)
    records, problems = [], []
    if directory.exists():
        for item in sorted(directory.iterdir()):
            if not SLUG.fullmatch(item.name):
                continue
            try:
                record = read_record(root, topic, item.name)
                records.append({k: record[k] for k in ("discussion", "revision", "updated_at")})
            except RecordError as error:
                problems.append({"discussion": item.name, "code": error.code})
    return {"topic": topic, "records": records, "problems": problems}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=str(Path.cwd()))
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("list", "read", "save"):
        sub = subparsers.add_parser(command)
        sub.add_argument("--topic", required=True)
        if command != "list":
            sub.add_argument("--discussion", required=True)
        if command == "read":
            sub.add_argument("--revision")
        if command == "save":
            sub.add_argument("--expect", required=True)
            sub.add_argument("--body-file", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            result = list_records(args.repo, args.topic)
        elif args.command == "read":
            result = read_record(args.repo, args.topic, args.discussion, args.revision)
        else:
            if args.body_file.stat().st_size > MAX_BODY_BYTES:
                raise RecordError("invalid-body", "记录超过 256 KiB，不用于存放附件全文。")
            body = args.body_file.read_text(encoding="utf-8")
            result = save_record(args.repo, args.topic, args.discussion, args.expect, body)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except RecordError as error:
        print(json.dumps({"error": error.code, "message": str(error)}, ensure_ascii=False))
        return 1
    except (OSError, UnicodeError):
        print(json.dumps({"error": "io-error", "message": "文件操作未完成，请重新读取核验实际保存结果。"}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
