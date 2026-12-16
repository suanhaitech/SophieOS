"""用本地 Git 远程核验开始工作时的更新检查行为。"""

import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPOSITORY_ROOT / "scripts" / "sophieos-update.py"
MODULE_SPEC = importlib.util.spec_from_file_location("sophieos_update", SCRIPT_PATH)
sophieos_update = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(sophieos_update)


class SophieOSUpdateTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory(prefix="sophieos-update-")
        self.root = Path(self.temporary_directory.name)
        self.remote = self.root / "SophieOS.git"
        self.seed = self.root / "seed"
        self.worktree = self.root / "SophieOS"
        self.canonical_remote = "git@github.com:suanhaitech/SophieOS.git"

        self.git("init", "--bare", "--initial-branch=main", str(self.remote))
        self.git("init", "--initial-branch=main", str(self.seed))
        self.git("config", "user.name", "SophieOS Test", cwd=self.seed)
        self.git("config", "user.email", "sophieos-test@example.invalid", cwd=self.seed)

        (self.seed / "README.md").write_text("起始版本\n", encoding="utf-8")
        self.git("add", "README.md", cwd=self.seed)
        self.git("commit", "-m", "Create SophieOS test repository", cwd=self.seed)
        self.git("remote", "add", "origin", str(self.remote), cwd=self.seed)
        self.git("push", "-u", "origin", "main", cwd=self.seed)
        self.git("symbolic-ref", "HEAD", "refs/heads/main", cwd=self.remote)

        self.git("clone", str(self.remote), str(self.worktree))
        self.git("config", "user.name", "SophieOS Test", cwd=self.worktree)
        self.git("config", "user.email", "sophieos-test@example.invalid", cwd=self.worktree)
        self.git("remote", "set-url", "origin", self.canonical_remote, cwd=self.worktree)
        rewrite_key = "url." + self.remote.as_uri() + ".insteadOf"
        self.git("config", "--local", rewrite_key, self.canonical_remote, cwd=self.worktree)

    def tearDown(self):
        self.temporary_directory.cleanup()

    @staticmethod
    def git(*arguments, cwd=None):
        return subprocess.run(
            ["git", *arguments],
            cwd=str(cwd) if cwd else None,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )

    def publish_remote_change(self, filename, contents, message):
        target = self.seed / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
        self.git("add", filename, cwd=self.seed)
        self.git("commit", "-m", message, cwd=self.seed)
        self.git("push", "origin", "main", cwd=self.seed)

    def run_update_check(self):
        output = io.StringIO()
        old_directory = Path.cwd()
        try:
            os.chdir(self.worktree)
            with contextlib.redirect_stdout(output):
                result = sophieos_update.main()
        finally:
            os.chdir(old_directory)
        return result, output.getvalue()

    def test_clean_worktree_fast_forwards_and_describes_update(self):
        self.publish_remote_change("workflows/new-step.md", "新增步骤\n", "Add a workflow step")

        result, output = self.run_update_check()

        self.assertEqual(result, 0)
        self.assertIn("已安全接入远程更新", output)
        self.assertIn("workflows/new-step.md", output)
        self.assertIn("Add a workflow step", output)
        self.assertTrue((self.worktree / "workflows" / "new-step.md").exists())
        self.assertEqual(
            self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip(),
            self.git("rev-parse", "origin/main", cwd=self.worktree).stdout.strip(),
        )

    def test_dirty_worktree_is_preserved_when_remote_changes(self):
        article = self.worktree / "draft.md"
        article.write_text("Sophie 的未提交文字\n", encoding="utf-8")
        self.publish_remote_change("workflows/new-step.md", "新增步骤\n", "Add a workflow step")
        original_head = self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip()

        result, output = self.run_update_check()

        self.assertEqual(result, 0)
        self.assertIn("本地存在未提交工作", output)
        self.assertIn("workflows/new-step.md", output)
        self.assertIn("draft.md", output)
        self.assertEqual(article.read_text(encoding="utf-8"), "Sophie 的未提交文字\n")
        self.assertEqual(
            self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip(),
            original_head,
        )
        self.assertFalse((self.worktree / "workflows" / "new-step.md").exists())

    def test_diverged_local_and_remote_commits_are_not_merged(self):
        (self.worktree / "local.md").write_text("本地提交\n", encoding="utf-8")
        self.git("add", "local.md", cwd=self.worktree)
        self.git("commit", "-m", "Add local change", cwd=self.worktree)
        self.publish_remote_change("remote.md", "远程提交\n", "Add remote change")
        original_head = self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip()

        result, output = self.run_update_check()

        self.assertEqual(result, 0)
        self.assertIn("本地和远程都有新提交", output)
        self.assertIn("remote.md", output)
        self.assertIn("local.md", output)
        self.assertEqual(
            self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip(),
            original_head,
        )
        self.assertFalse((self.worktree / "remote.md").exists())
        self.assertTrue((self.worktree / "local.md").exists())

    def test_non_sophieos_remote_is_rejected_before_fetch(self):
        self.git(
            "remote",
            "set-url",
            "origin",
            "https://github.com/suanhaitech/YunduoOS.git",
            cwd=self.worktree,
        )

        result, output = self.run_update_check()

        self.assertEqual(result, 1)
        self.assertIn("不是已配置的 SophieOS 主仓库", output)

    def test_remote_failure_reports_unknown_state_without_changing_worktree(self):
        missing_remote = self.root / "unavailable.git"
        self.git(
            "remote", "set-url", "origin", self.canonical_remote, cwd=self.worktree
        )
        existing_rewrite_key = "url." + self.remote.as_uri() + ".insteadOf"
        self.git("config", "--local", "--unset-all", existing_rewrite_key, cwd=self.worktree)
        rewrite_key = "url." + missing_remote.as_uri() + ".insteadOf"
        self.git("config", "--local", rewrite_key, self.canonical_remote, cwd=self.worktree)
        original_head = self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip()

        result, output = self.run_update_check()

        self.assertEqual(result, 1)
        self.assertIn("无法读取远程版本", output)
        self.assertIn("没有自动覆盖或合并本地文件", output)
        self.assertEqual(
            self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip(),
            original_head,
        )


if __name__ == "__main__":
    unittest.main()
