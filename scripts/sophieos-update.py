#!/usr/bin/env python3
"""检查 SophieOS 远程版本，并在安全条件满足时接入更新。"""

import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit


EXPECTED_REPOSITORY = "suanhaitech/SophieOS"
GIT_TIMEOUT_SECONDS = 30
MAX_DISPLAYED_ITEMS = 20


class UpdateError(Exception):
    """可向使用者说明的更新检查错误。"""


def run_git(repository, *arguments):
    environment = os.environ.copy()
    environment["GIT_TERMINAL_PROMPT"] = "0"
    environment["GCM_INTERACTIVE"] = "Never"

    try:
        return subprocess.run(
            ["git", *arguments],
            cwd=str(repository),
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except FileNotFoundError as error:
        raise UpdateError("这台电脑没有可用的 Git，暂时无法检查更新。") from error
    except subprocess.TimeoutExpired as error:
        raise UpdateError("远程检查超过 30 秒，已停止本次检查。") from error


def require_success(result, description):
    if result.returncode != 0:
        raise UpdateError(description)
    return result.stdout.strip()


def locate_repository():
    result = run_git(Path.cwd(), "rev-parse", "--show-toplevel")
    root = require_success(result, "当前工作位置不在 Git 仓库中。")
    return Path(root)


def repository_path(remote_url):
    if "://" in remote_url:
        parsed = urlsplit(remote_url)
        host = parsed.hostname or ""
        path = parsed.path.lstrip("/")
    else:
        match = re.match(r"^(?:[^@]+@)?([^:]+):(.+)$", remote_url)
        if match is None:
            raise UpdateError("无法识别 SophieOS 的远程仓库地址。")
        host, path = match.groups()

    path = path.removesuffix(".git").strip("/")
    return host.casefold(), path.casefold()


def require_sophieos_remote(repository, remote):
    # Agent 可能同时操作多个仓库，先核验主源，避免把另一个仓库当成 SophieOS 更新。
    remote_url = require_success(
        run_git(repository, "config", "--get", "remote." + remote + ".url"),
        "当前分支对应的远程仓库地址无法读取。",
    )
    host, path = repository_path(remote_url)
    if host != "github.com" or path != EXPECTED_REPOSITORY.casefold():
        raise UpdateError(
            "当前分支的远程地址不是已配置的 SophieOS 主仓库，本次没有获取或接入更新。"
        )


def branch_tracking(repository):
    branch = require_success(
        run_git(repository, "branch", "--show-current"),
        "无法识别当前 Git 分支。",
    )
    if not branch:
        raise UpdateError("当前处于分离的版本状态，暂时无法自动检查分支更新。")

    remote = require_success(
        run_git(repository, "config", "--get", "branch." + branch + ".remote"),
        "当前分支没有配置远程来源，暂时无法自动检查更新。",
    )
    merge_ref = require_success(
        run_git(repository, "config", "--get", "branch." + branch + ".merge"),
        "当前分支没有配置远程跟踪分支，暂时无法自动检查更新。",
    )
    if not merge_ref.startswith("refs/heads/") or remote == ".":
        raise UpdateError("当前分支的远程跟踪设置不受支持，暂时无法自动检查更新。")

    branch_name = merge_ref[len("refs/heads/") :]
    upstream_ref = "refs/remotes/" + remote + "/" + branch_name
    upstream_name = remote + "/" + branch_name
    return branch, remote, branch_name, upstream_ref, upstream_name


def has_working_changes(repository):
    # 包含未跟踪文件，避免为了更新而遗漏尚未登记到 Git 的用户成果。
    result = run_git(repository, "status", "--porcelain=v1", "--untracked-files=all")
    return bool(require_success(result, "无法检查本地工作区状态。"))


def print_remote_change_summary(repository, local_head, remote_ref):
    """列出待接入的远程变化，方便 Agent 解释更新内容。"""
    commits = require_success(
        run_git(repository, "log", "--oneline", "--no-decorate", local_head + ".." + remote_ref),
        "无法列出远程更新包含的提交。",
    ).splitlines()
    changed_files = require_success(
        run_git(repository, "diff", "--name-status", local_head, remote_ref),
        "无法列出远程更新涉及的文件。",
    ).splitlines()

    print("远程更新摘要：")
    for commit in commits[:MAX_DISPLAYED_ITEMS]:
        print("  提交：" + commit)
    if len(commits) > MAX_DISPLAYED_ITEMS:
        print("  其余提交：" + str(len(commits) - MAX_DISPLAYED_ITEMS))
    for changed_file in changed_files[:MAX_DISPLAYED_ITEMS]:
        print("  文件：" + changed_file)
    if len(changed_files) > MAX_DISPLAYED_ITEMS:
        print("  其余文件：" + str(len(changed_files) - MAX_DISPLAYED_ITEMS))


def print_worktree_changes(repository):
    """展示本地未提交工作的路径，不读取或输出文件内容。"""
    changes = require_success(
        run_git(repository, "status", "--porcelain=v1", "--untracked-files=all"),
        "无法列出本地未提交工作的路径。",
    ).splitlines()
    print("本地未提交改动路径：")
    for change in changes[:MAX_DISPLAYED_ITEMS]:
        print("  " + change)
    if len(changes) > MAX_DISPLAYED_ITEMS:
        print("  其余路径：" + str(len(changes) - MAX_DISPLAYED_ITEMS))


def print_failure(message):
    print("更新检查未完成")
    print("原因：" + message)
    print("本次没有自动覆盖或合并本地文件。")


def print_change_summary(repository, previous_head, current_head):
    names = require_success(
        run_git(repository, "diff", "--name-status", previous_head, current_head),
        "无法列出本次更新涉及的文件。",
    ).splitlines()
    commits = require_success(
        run_git(repository, "log", "--oneline", "--no-decorate", previous_head + ".." + current_head),
        "无法列出本次更新包含的提交。",
    ).splitlines()

    print("更新提交数：" + str(len(commits)))
    for commit in commits[:MAX_DISPLAYED_ITEMS]:
        print("  提交：" + commit)
    if len(commits) > MAX_DISPLAYED_ITEMS:
        print("  其余提交：" + str(len(commits) - MAX_DISPLAYED_ITEMS))

    print("更新文件数：" + str(len(names)))
    for name in names[:MAX_DISPLAYED_ITEMS]:
        print("  文件：" + name)
    if len(names) > MAX_DISPLAYED_ITEMS:
        print("  其余文件：" + str(len(names) - MAX_DISPLAYED_ITEMS))


def main():
    try:
        repository = locate_repository()
        branch, remote, branch_name, upstream_ref, upstream_name = branch_tracking(repository)
        require_sophieos_remote(repository, remote)

        previous_head = require_success(
            run_git(repository, "rev-parse", "HEAD"),
            "无法读取当前本地版本。",
        )
        fetch_refspec = "+refs/heads/" + branch_name + ":" + upstream_ref
        # fetch 只刷新远程跟踪记录，不改写用户工作文件，供后续差异判断使用。
        fetch = run_git(
            repository,
            "-c",
            "credential.interactive=never",
            "fetch",
            "--no-tags",
            "--no-recurse-submodules",
            "--quiet",
            remote,
            fetch_refspec,
        )
        if fetch.returncode != 0:
            raise UpdateError("无法读取远程版本，请稍后检查网络或仓库访问权限。")

        remote_head = require_success(
            run_git(repository, "rev-parse", "--verify", upstream_ref),
            "远程分支未返回有效版本，请检查远程仓库设置。",
        )
        counts = require_success(
            run_git(repository, "rev-list", "--left-right", "--count", "HEAD..." + upstream_ref),
            "无法比较本地和远程版本。",
        ).split()
        if len(counts) != 2:
            raise UpdateError("无法解释本地和远程版本比较结果。")
        local_ahead, remote_behind = (int(value) for value in counts)

        print("远程更新检查已完成")
        print("本地仓库：" + str(repository))
        print("跟踪分支：" + upstream_name)
        print("检查时间：" + datetime.now().astimezone().isoformat(timespec="seconds"))

        if local_ahead == 0 and remote_behind == 0:
            print("结果：本地已是远程最新版本。")
            return 0

        if local_ahead > 0:
            if remote_behind > 0:
                print("结果：本地和远程都有新提交，尚未自动整合。")
                print_remote_change_summary(repository, previous_head, upstream_ref)
            else:
                print("结果：本地有尚未同步到远程的提交。")
            print("本地提交数：" + str(local_ahead))
            print("远程领先提交数：" + str(remote_behind))
            if has_working_changes(repository):
                print_worktree_changes(repository)
            print("请检查变更后再决定如何整合，本次没有自动改动工作区。")
            return 0

        if has_working_changes(repository):
            print("结果：远程有更新，但本地存在未提交工作，暂不自动接入。")
            print("远程领先提交数：" + str(remote_behind))
            print_remote_change_summary(repository, previous_head, upstream_ref)
            print_worktree_changes(repository)
            print("本地改动已保留。请先完成或安全保存这些工作，再重新检查更新。")
            return 0

        current_head = require_success(
            run_git(repository, "rev-parse", "HEAD"),
            "无法再次读取当前本地版本。",
        )
        if current_head != previous_head or has_working_changes(repository):
            print("结果：检查期间本地工作发生变化，暂未自动接入远程更新。")
            print("请先核对本地工作区，再重新检查。")
            return 0

        # 仅允许无分歧快进，避免更新工具自行制作合并提交或覆盖用户版本。
        merge = run_git(repository, "merge", "--ff-only", "--no-edit", upstream_ref)
        if merge.returncode != 0:
            print("结果：远程有更新，但安全快进未完成。")
            print("请检查本地分支状态后再继续，本次没有进行强制覆盖。")
            return 0

        new_head = require_success(
            run_git(repository, "rev-parse", "HEAD"),
            "更新后无法核对本地版本。",
        )
        if new_head != remote_head:
            print("结果：本地版本已变化，但与本次检查到的远程版本不一致。")
            print("请检查是否有其他 Agent 同时修改了仓库。")
            print("更新前版本：" + previous_head)
            print("当前本地版本：" + new_head)
            print("检查到的远程版本：" + remote_head)
            return 0

        print("结果：已安全接入远程更新。")
        print("更新前版本：" + previous_head)
        print("当前本地版本：" + new_head)
        print_change_summary(repository, previous_head, new_head)
        whitespace_check = run_git(repository, "diff", "--check", previous_head, new_head)
        if whitespace_check.returncode == 0:
            print("基础差异检查：通过")
        else:
            print("基础差异检查：发现格式问题，需要维护者检查")
        print("Agent 还需阅读本次更新内容并检查其影响，再接续当前工作。")
        return 0

    except UpdateError as error:
        print_failure(str(error))
        return 1


if __name__ == "__main__":
    sys.exit(main())
